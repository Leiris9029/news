"""
Database models for storing articles and feedback
Optional - for more persistent storage beyond ChromaDB
"""

from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import config

Base = declarative_base()


class Article(Base):
    __tablename__ = 'articles'

    id = Column(Integer, primary_key=True)
    title = Column(String(500), nullable=False)
    url = Column(String(1000), unique=True, nullable=False)
    content = Column(Text)
    summary = Column(Text)
    company = Column(String(100))
    indication = Column(String(100))
    relevance_score = Column(Float)
    published_date = Column(DateTime)
    scraped_date = Column(DateTime, default=datetime.now)
    source = Column(String(500))


class Feedback(Base):
    __tablename__ = 'feedback'

    id = Column(Integer, primary_key=True)
    article_id = Column(Integer)
    message_ts = Column(String(100))
    reaction = Column(String(50))  # pending, positive, negative
    feedback_type = Column(String(50))  # relevance (기사 관련성)
    summary = Column(Text)
    created_at = Column(DateTime, default=datetime.now)


class DatabaseManager:
    def __init__(self, db_url: str = None):
        self.db_url = db_url or config.DATABASE_URL
        self.engine = create_engine(self.db_url)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def save_article(self, article_data: dict):
        """Save article to database"""
        session = self.Session()
        try:
            article = Article(**article_data)
            session.add(article)
            session.commit()
            return article.id
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def save_feedback(self, feedback_data: dict):
        """Save feedback to database"""
        session = self.Session()
        try:
            feedback = Feedback(**feedback_data)
            session.add(feedback)
            session.commit()
            return feedback.id
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def get_recent_articles(self, days: int = 7):
        """Get recent articles"""
        session = self.Session()
        try:
            from datetime import timedelta
            cutoff = datetime.now() - timedelta(days=days)
            articles = session.query(Article).filter(
                Article.scraped_date >= cutoff
            ).all()
            return articles
        finally:
            session.close()

    def get_relevance_feedback_examples(self, feedback_type: str = "positive", limit: int = 5):
        """Get relevance feedback examples for learning"""
        session = self.Session()
        try:
            feedback = session.query(Feedback).filter(
                Feedback.feedback_type == "relevance",
                Feedback.reaction == feedback_type
            ).order_by(Feedback.created_at.desc()).limit(limit).all()
            return feedback
        finally:
            session.close()


if __name__ == "__main__":
    db = DatabaseManager()
    print("Database initialized successfully")
