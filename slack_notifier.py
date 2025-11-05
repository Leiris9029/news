from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from typing import List, Dict
from loguru import logger
import config


class SlackNotifier:
    def __init__(self):
        self.client = WebClient(token=config.SLACK_BOT_TOKEN)
        self.channel_id = config.SLACK_CHANNEL_ID
        logger.info("Slack notifier initialized")

    def send_article(self, article: Dict) -> str:
        """
        Send article to Slack channel
        Returns: message timestamp for tracking feedback
        """
        try:
            # Create message with article info
            indication = article.get('indication', 'N/A')
            company = article.get('company', 'N/A')
            title = article.get('title', 'No title')
            url = article.get('url', '')
            published_date = article.get('published_date', 'N/A')

            message_text = f"*{company}* - {title}\n\n"
            message_text += f"_적응증: {indication}_\n"
            message_text += f"_출처: <{url}|원문 보기>_"

            # Create rich message with blocks
            blocks = [
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": message_text
                    }
                },
                {
                    "type": "context",
                    "elements": [
                        {
                            "type": "mrkdwn",
                            "text": f"📅 {published_date} | 🏢 {company}"
                        }
                    ]
                },
                {
                    "type": "divider"
                }
            ]

            response = self.client.chat_postMessage(
                channel=self.channel_id,
                text=message_text,  # Fallback text
                blocks=blocks,
                unfurl_links=False
            )

            message_ts = response['ts']
            logger.info(f"Sent message to Slack: {message_ts}")

            # Add reaction options for feedback
            self._add_feedback_reactions(message_ts)

            return message_ts

        except SlackApiError as e:
            logger.error(f"Error sending to Slack: {e.response['error']}")
            return None

    def send_daily_digest(self, summaries: List[Dict]):
        """Send daily digest of all news"""
        if not summaries:
            logger.info("No summaries to send")
            return

        # Group by indication
        by_indication = {}
        for item in summaries:
            indication = item['article'].get('indication', 'other')
            if indication not in by_indication:
                by_indication[indication] = []
            by_indication[indication].append(item)

        # Create digest message
        digest_text = f"📰 *제약/바이오 뉴스 데일리 다이제스트* ({len(summaries)}개 뉴스)\n\n"

        indication_emoji = {
            "epilepsy": "🧠",
            "parkinsons": "🤝",
            "alzheimers": "💭",
            "sleep_disorders": "😴",
            "psychiatric": "🧘"
        }

        for indication, items in by_indication.items():
            emoji = indication_emoji.get(indication, "📌")
            digest_text += f"\n{emoji} *{indication.upper()}* ({len(items)}개)\n"

            for item in items:
                digest_text += f"{item['summary']}\n\n"

        try:
            response = self.client.chat_postMessage(
                channel=self.channel_id,
                text=digest_text,
                mrkdwn=True
            )
            logger.info("Sent daily digest to Slack")
            return response['ts']

        except SlackApiError as e:
            logger.error(f"Error sending digest: {e.response['error']}")
            return None

    def _add_feedback_reactions(self, message_ts: str):
        """Add reaction emojis for user feedback

        📰 (newspaper) = 기사 관련성 좋음
        ❌ (x) = 기사 관련성 나쁨
        """
        reactions = ["newspaper", "x"]

        for reaction in reactions:
            try:
                self.client.reactions_add(
                    channel=self.channel_id,
                    timestamp=message_ts,
                    name=reaction
                )
            except SlackApiError as e:
                logger.debug(f"Error adding reaction {reaction}: {e.response['error']}")

    def get_message_reactions(self, message_ts: str) -> Dict:
        """Get reactions on a message for RLHF feedback
        Returns dict with reaction name as key and count as value
        """
        try:
            response = self.client.reactions_get(
                channel=self.channel_id,
                timestamp=message_ts
            )

            if 'message' in response and 'reactions' in response['message']:
                reactions = {r['name']: r['count'] for r in response['message']['reactions']}
                return reactions
            return {}

        except SlackApiError as e:
            logger.error(f"Error getting reactions: {e.response['error']}")
            return {}

    def send_test_message(self):
        """Send test message"""
        try:
            response = self.client.chat_postMessage(
                channel=self.channel_id,
                text="🤖 제약 뉴스 봇 테스트 메시지입니다."
            )
            logger.info(f"Test message sent: {response['ts']}")
            return True
        except SlackApiError as e:
            logger.error(f"Test message failed: {e.response['error']}")
            return False


if __name__ == "__main__":
    notifier = SlackNotifier()
    notifier.send_test_message()
