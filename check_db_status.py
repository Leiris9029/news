"""
Check current database status
"""

from database import DatabaseManager, Article, Feedback
from loguru import logger

def check_database():
    """Check what's in the database"""
    db = DatabaseManager()
    session = db.Session()

    print("\n" + "="*60)
    print("📊 현재 데이터베이스 상태")
    print("="*60 + "\n")

    try:
        # Check articles
        article_count = session.query(Article).count()
        print(f"저장된 기사: {article_count}개\n")

        if article_count > 0:
            print("최근 기사 5개:")
            recent_articles = session.query(Article).order_by(
                Article.scraped_date.desc()
            ).limit(5).all()

            for i, article in enumerate(recent_articles, 1):
                print(f"\n{i}. {article.title}")
                print(f"   회사: {article.company}")
                print(f"   적응증: {article.indication}")
                print(f"   수집일: {article.scraped_date}")
                print(f"   URL: {article.url[:60]}...")

        # Check feedback
        print("\n" + "-"*60)
        feedback_count = session.query(Feedback).count()
        print(f"\n저장된 피드백: {feedback_count}개\n")

        if feedback_count > 0:
            # Count by reaction
            from sqlalchemy import func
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

            print("\n최근 피드백 5개:")
            recent_feedback = session.query(Feedback).order_by(
                Feedback.created_at.desc()
            ).limit(5).all()

            for i, fb in enumerate(recent_feedback, 1):
                print(f"\n{i}. Message TS: {fb.message_ts}")
                print(f"   반응: {fb.reaction}")
                print(f"   생성일: {fb.created_at}")

        print("\n" + "="*60)
        print("\n⚠️  데이터베이스 초기화 시 영향:")
        print(f"   - {article_count}개 기사 삭제됨")
        print(f"   - {feedback_count}개 피드백 삭제됨")
        print("   - 모든 학습 데이터 손실")
        print("\n💡 백업 방법:")
        print("   cp pharma_news.db pharma_news.db.backup")
        print("\n" + "="*60 + "\n")

    finally:
        session.close()

if __name__ == "__main__":
    check_database()
