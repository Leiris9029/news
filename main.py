"""
Pharmaceutical News Automation System with RLHF + RAG
Monitors news from 8 pharma companies and related biotechs,
filters by indications, and posts to Slack
"""

from loguru import logger
from apscheduler.schedulers.blocking import BlockingScheduler
from datetime import datetime, timedelta
import sys

from news_scraper import NewsScraper
from llm_processor import LLMProcessor
from rag_system import RAGSystem
from slack_notifier import SlackNotifier
from database import DatabaseManager
import config


class PharmaNewsBot:
    def __init__(self):
        logger.info("Initializing Pharma News Bot...")

        self.scraper = NewsScraper()
        self.llm = LLMProcessor()
        self.rag = RAGSystem()
        self.slack = SlackNotifier()
        self.db = DatabaseManager()

        # Load previously processed URLs from database
        self.processed_urls = self._load_processed_urls()

        logger.info("Pharma News Bot initialized successfully")

    def _load_processed_urls(self) -> set:
        """Load URLs of recently processed articles from database"""
        try:
            recent_articles = self.db.get_recent_articles(days=config.MAX_NEWS_AGE_DAYS)
            urls = {article.url for article in recent_articles}
            logger.info(f"Loaded {len(urls)} processed URLs from database")
            return urls
        except Exception as e:
            logger.warning(f"Could not load processed URLs: {e}")
            return set()

    def process_news_pipeline(self):
        """Main pipeline: Scrape -> Filter -> Summarize -> Post to Slack"""
        logger.info("=" * 80)
        logger.info(f"Starting news processing pipeline at {datetime.now()}")
        logger.info("=" * 80)

        try:
            # 1. Scrape news
            logger.info("Step 1: Scraping news from all sources...")
            articles = self.scraper.fetch_all_news()
            logger.info(f"Fetched {len(articles)} articles")

            if not articles:
                logger.warning("No articles fetched")
                return

            # Filter out already processed articles
            new_articles = [
                a for a in articles
                if a.url not in self.processed_urls
            ]
            logger.info(f"{len(new_articles)} new articles to process")

            summaries_to_post = []

            for idx, article in enumerate(new_articles, 1):
                logger.info(f"\nProcessing article {idx}/{len(new_articles)}: {article.title}")

                article_dict = article.to_dict()

                # 2. Check relevance to our indications
                logger.info("Step 2: Checking relevance to target indications...")
                relevance = self.llm.check_relevance(article_dict)

                if not relevance['is_relevant']:
                    logger.info(f"❌ Not relevant: {relevance['reason']}")
                    continue

                logger.info(f"✅ Relevant to {relevance['indication']} (score: {relevance['relevance_score']})")

                # Add relevance info to article
                article_dict['indication'] = relevance['indication']
                article_dict['relevance_score'] = relevance['relevance_score']

                # 3. Store in RAG system and database
                logger.info("Step 3: Storing article in RAG system...")
                self.rag.add_articles([article_dict])

                # Save to database
                try:
                    self.db.save_article(article_dict)
                    logger.info("Article saved to database")
                except Exception as e:
                    logger.warning(f"Could not save to database: {e}")

                # 4. Post to Slack
                summaries_to_post.append({
                    "article": article_dict
                })

                # Mark as processed
                self.processed_urls.add(article.url)

            # Post articles to Slack
            if summaries_to_post:
                logger.info(f"\nPosting {len(summaries_to_post)} articles to Slack...")
                for item in summaries_to_post:
                    message_ts = self.slack.send_article(item['article'])

                    if message_ts:
                        logger.info(f"✅ Posted to Slack: {message_ts}")
                        # Store message timestamp for feedback tracking
                        try:
                            self.db.save_feedback({
                                "article_id": None,
                                "message_ts": message_ts,
                                "reaction": "pending"
                            })
                        except Exception as e:
                            logger.debug(f"Could not save message ts: {e}")

                logger.info(f"✅ Successfully posted {len(summaries_to_post)} articles to Slack")
            else:
                logger.info("No relevant articles to post")

            logger.info("=" * 80)
            logger.info("Pipeline completed successfully")
            logger.info("=" * 80)

        except Exception as e:
            logger.error(f"Error in news processing pipeline: {e}", exc_info=True)

    def send_daily_digest(self):
        """Send daily digest of all news"""
        logger.info("Preparing daily digest...")
        # This could query the RAG system for today's articles
        # For now, we'll skip this as articles are posted in real-time

    def collect_feedback(self):
        """Collect feedback from Slack reactions (RLHF)"""
        logger.info("Collecting feedback from Slack...")

        try:
            # Get recent feedback entries that are pending
            session = self.db.Session()
            from database import Feedback

            # Get feedback from last 7 days that haven't been processed
            cutoff = datetime.now() - timedelta(days=7)
            pending_feedback = session.query(Feedback).filter(
                Feedback.created_at >= cutoff,
                Feedback.reaction == "pending"
            ).all()

            logger.info(f"Found {len(pending_feedback)} pending feedback entries")

            for fb in pending_feedback:
                # Get reactions from Slack (returns dict with reaction: count)
                reactions = self.slack.get_message_reactions(fb.message_ts)

                if reactions:
                    logger.info(f"Message {fb.message_ts} has reactions: {reactions}")

                    # Categorize feedback by type
                    # Count >= 2 means user actually clicked (1 is auto-added by bot)
                    # 1. Article relevance feedback
                    if reactions.get("newspaper", 0) >= 2:
                        fb.reaction = "positive"
                        fb.feedback_type = "relevance"
                        logger.info(f"📰 Good article relevance for {fb.message_ts}")

                    elif reactions.get("x", 0) >= 2:
                        fb.reaction = "negative"
                        fb.feedback_type = "relevance"
                        logger.info(f"❌ Bad article relevance for {fb.message_ts}")

                    # Update feedback if it has relevance type
                    if fb.feedback_type == "relevance":
                        session.commit()

            session.close()

        except Exception as e:
            logger.error(f"Error collecting feedback: {e}", exc_info=True)

    def run_once(self):
        """Run pipeline once (for testing)"""
        self.process_news_pipeline()

    def run_scheduled(self):
        """Run on schedule"""
        scheduler = BlockingScheduler()

        # Run news pipeline every N hours
        scheduler.add_job(
            self.process_news_pipeline,
            'interval',
            hours=config.SCRAPE_INTERVAL_HOURS,
            next_run_time=datetime.now()  # Run immediately on start
        )

        # Collect feedback every 2 hours
        scheduler.add_job(
            self.collect_feedback,
            'interval',
            hours=2
        )

        # Optional: Daily digest at 9 AM
        # scheduler.add_job(
        #     self.send_daily_digest,
        #     'cron',
        #     hour=9,
        #     minute=0
        # )

        logger.info(f"Scheduler started. Will run every {config.SCRAPE_INTERVAL_HOURS} hours.")
        logger.info("Press Ctrl+C to exit")

        try:
            scheduler.start()
        except (KeyboardInterrupt, SystemExit):
            logger.info("Scheduler stopped")


def main():
    """Main entry point"""
    # Configure logging
    logger.remove()
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
        level="INFO"
    )
    logger.add(
        "logs/pharma_news_{time:YYYY-MM-DD}.log",
        rotation="00:00",
        retention="30 days",
        level="DEBUG"
    )

    bot = PharmaNewsBot()

    # Check command line arguments
    if len(sys.argv) > 1 and sys.argv[1] == "--once":
        logger.info("Running in single-run mode")
        bot.run_once()
    elif len(sys.argv) > 1 and sys.argv[1] == "--test":
        logger.info("Running test mode")
        bot.slack.send_test_message()
    elif len(sys.argv) > 1 and sys.argv[1] == "--feedback":
        logger.info("Collecting feedback")
        bot.collect_feedback()
    else:
        logger.info("Running in scheduled mode")
        bot.run_scheduled()


if __name__ == "__main__":
    main()
