from datetime import datetime, timedelta
from database import DatabaseManager, Feedback
from slack_notifier import SlackNotifier
from llm_processor import FeedbackCollector
import traceback

db = DatabaseManager()
slack = SlackNotifier()
feedback_collector = FeedbackCollector()

session = db.Session()
cutoff = datetime.now() - timedelta(days=7)
pending = session.query(Feedback).filter(
    Feedback.created_at >= cutoff,
    Feedback.reaction == 'pending'
).all()

print(f'Found {len(pending)} pending')

for i, fb in enumerate(pending):
    try:
        print(f'\nProcessing {i+1}/{len(pending)}: {fb.message_ts}')

        reactions = slack.get_message_reactions(fb.message_ts)
        print(f'  Reactions: {reactions}')

        # Relevance feedback
        if reactions.get('newspaper', 0) >= 2:
            fb.reaction = 'positive'
            fb.feedback_type = 'relevance'
            print('  -> Good relevance')
        elif reactions.get('x', 0) >= 2:
            fb.reaction = 'negative'
            fb.feedback_type = 'relevance'
            print('  -> Bad relevance')

        # Quality feedback
        thumbsup_count = max(reactions.get('thumbsup', 0), reactions.get('+1', 0))
        thumbsdown_count = max(reactions.get('thumbsdown', 0), reactions.get('-1', 0))

        if thumbsup_count >= 2:
            feedback_collector.add_feedback(fb.message_ts, 'positive', fb.summary, {})
            print(f'  -> Good quality (count: {thumbsup_count})')
        elif thumbsdown_count >= 2:
            feedback_collector.add_feedback(fb.message_ts, 'negative', fb.summary, {})
            print(f'  -> Bad quality (count: {thumbsdown_count})')

        session.commit()
        print('  Committed!')

    except Exception as e:
        print(f'  ERROR: {e}')
        traceback.print_exc()
        break

session.close()

print(f'\n\nFeedback Collector Stats:')
print(f'Positive: {len(feedback_collector.get_positive_examples())}')
print(f'Negative: {len(feedback_collector.get_negative_examples())}')
