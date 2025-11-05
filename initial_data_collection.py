"""
Initial data collection - Collect articles from 2025 (all year)
"""

from news_scraper import NewsScraper
from llm_processor import LLMProcessor
from rag_system import RAGSystem
from slack_notifier import SlackNotifier
from database import DatabaseManager
from loguru import logger
import config
from datetime import datetime, timedelta
import sys

def collect_initial_data(days: int = 365):
    """
    Collect articles from the past N days for initial feedback
    Default: 365 days (all of 2025)
    """
    logger.info(f"Starting initial data collection for past {days} days")

    # Temporarily override the cutoff date
    scraper = NewsScraper()
    scraper.cutoff_date = datetime.now() - timedelta(days=days)

    llm = LLMProcessor()
    slack = SlackNotifier()
    db = DatabaseManager()
    rag = RAGSystem()

    logger.info(f"Cutoff date set to: {scraper.cutoff_date}")

    # 1. Scrape articles
    logger.info("Step 1: Scraping articles from all sources...")
    articles = scraper.fetch_all_news()
    logger.info(f"Fetched {len(articles)} articles")

    if not articles:
        logger.warning("No articles found")
        return

    # 2. Filter by relevance
    relevant_articles = []

    for idx, article in enumerate(articles, 1):
        logger.info(f"\nProcessing article {idx}/{len(articles)}: {article.title}")

        article_dict = article.to_dict()

        # Check relevance
        relevance = llm.check_relevance(article_dict)

        if not relevance['is_relevant']:
            logger.info(f"❌ Not relevant: {relevance['reason']}")
            continue

        logger.info(f"✅ Relevant to {relevance['indication']} (score: {relevance['relevance_score']})")

        # Add relevance info
        article_dict['indication'] = relevance['indication']
        article_dict['relevance_score'] = relevance['relevance_score']

        relevant_articles.append(article_dict)

    logger.info(f"\nFound {len(relevant_articles)} relevant articles out of {len(articles)}")

    if not relevant_articles:
        logger.warning("No relevant articles found")
        return

    # 3. Generate summaries and post to Slack
    logger.info("\nStep 3: Generating summaries and posting to Slack...")

    posted_count = 0
    for idx, article_dict in enumerate(relevant_articles, 1):
        try:
            logger.info(f"\nPosting article {idx}/{len(relevant_articles)}: {article_dict['title']}")

            # Get context from RAG
            context = rag.get_context_for_summary(article_dict)

            # Generate summary
            summary = llm.generate_summary(article_dict, context)

            # Post to Slack
            message_ts = slack.send_news_summary(summary, article_dict)

            if message_ts:
                logger.info(f"✅ Posted to Slack: {message_ts}")
                posted_count += 1

                # Save to database
                try:
                    article_dict['summary'] = summary

                    # Convert date strings to datetime objects
                    if 'published_date' in article_dict and isinstance(article_dict['published_date'], str):
                        article_dict['published_date'] = datetime.fromisoformat(article_dict['published_date'])
                    if 'scraped_date' not in article_dict:
                        article_dict['scraped_date'] = datetime.now()

                    db.save_article(article_dict)

                    # Save feedback entry for tracking
                    db.save_feedback({
                        "article_id": None,
                        "message_ts": message_ts,
                        "reaction": "pending",
                        "feedback_type": None,
                        "summary": summary
                    })
                except Exception as e:
                    logger.warning(f"Could not save to database: {e}")

                # Store in RAG
                rag.add_articles([article_dict])

                # Small delay to avoid rate limits
                import time
                time.sleep(1)

        except Exception as e:
            logger.error(f"Error processing article: {e}", exc_info=True)
            continue

    logger.info(f"\n{'='*80}")
    logger.info(f"Initial data collection completed!")
    logger.info(f"Posted {posted_count} articles to Slack")
    logger.info(f"{'='*80}\n")
    logger.info("이제 Slack에서 각 기사에 피드백을 주세요:")
    logger.info("  📰 = 이 기사는 유용함 (관련성 좋음)")
    logger.info("  ❌ = 이 기사는 불필요 (관련성 나쁨)")
    logger.info("  👍 = 요약 잘 됨")
    logger.info("  👎 = 요약 개선 필요")
    logger.info("\n피드백 후 실행: python main.py --feedback")

if __name__ == "__main__":
    # Configure logging
    logger.remove()
    logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
        level="INFO"
    )

    # Check for days argument (default: all of 2025)
    days = 365
    if len(sys.argv) > 1:
        try:
            days = int(sys.argv[1])
        except ValueError:
            logger.error("Usage: python initial_data_collection.py [days]")
            logger.error("Example: python initial_data_collection.py 365  # All of 2025")
            sys.exit(1)

    logger.info(f"Will collect articles from past {days} days")
    collect_initial_data(days)
