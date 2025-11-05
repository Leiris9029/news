"""
Check RLHF feedback statistics
"""

from database import DatabaseManager, Feedback
from sqlalchemy import func
from loguru import logger

def show_feedback_stats():
    """Display feedback statistics"""
    db = DatabaseManager()
    session = db.Session()

    try:
        # Total feedback count
        total = session.query(Feedback).count()
        print(f"\n{'='*60}")
        print(f"📊 RLHF 피드백 통계")
        print(f"{'='*60}\n")
        print(f"전체 피드백: {total}개\n")

        # Feedback by reaction type
        reaction_counts = session.query(
            Feedback.reaction,
            func.count(Feedback.id)
        ).group_by(Feedback.reaction).all()

        print("반응별 분류:")
        for reaction, count in reaction_counts:
            emoji = {
                'positive': '👍',
                'negative': '👎',
                'pending': '⏳'
            }.get(reaction, '❓')
            print(f"  {emoji} {reaction}: {count}개")

        # Recent positive feedback
        print(f"\n{'='*60}")
        print("최근 긍정 피드백 (최대 5개):")
        print(f"{'='*60}\n")

        positive = session.query(Feedback).filter(
            Feedback.reaction == "positive"
        ).order_by(Feedback.created_at.desc()).limit(5).all()

        for i, fb in enumerate(positive, 1):
            print(f"{i}. 메시지 TS: {fb.message_ts}")
            print(f"   생성일: {fb.created_at}")
            if fb.summary:
                summary_preview = fb.summary[:100] + "..." if len(fb.summary) > 100 else fb.summary
                print(f"   요약: {summary_preview}")
            print()

        # Recent negative feedback
        print(f"{'='*60}")
        print("최근 부정 피드백 (최대 5개):")
        print(f"{'='*60}\n")

        negative = session.query(Feedback).filter(
            Feedback.reaction == "negative"
        ).order_by(Feedback.created_at.desc()).limit(5).all()

        if negative:
            for i, fb in enumerate(negative, 1):
                print(f"{i}. 메시지 TS: {fb.message_ts}")
                print(f"   생성일: {fb.created_at}")
                if fb.summary:
                    summary_preview = fb.summary[:100] + "..." if len(fb.summary) > 100 else fb.summary
                    print(f"   요약: {summary_preview}")
                print()
        else:
            print("부정 피드백이 없습니다.\n")

        print(f"{'='*60}\n")

    finally:
        session.close()

if __name__ == "__main__":
    show_feedback_stats()
