import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
from typing import List, Dict
from loguru import logger
import config


class RAGSystem:
    def __init__(self):
        self.client = chromadb.PersistentClient(
            path=config.CHROMA_PERSIST_DIR,
            settings=Settings(anonymized_telemetry=False)
        )

        self.collection = self.client.get_or_create_collection(
            name="pharma_news",
            metadata={"hnsw:space": "cosine"}
        )

        self.embedding_model = SentenceTransformer(config.EMBEDDING_MODEL)
        logger.info("RAG system initialized")

    def add_articles(self, articles: List[Dict]):
        """Add articles to vector database"""
        if not articles:
            return

        documents = []
        metadatas = []
        ids = []

        for idx, article in enumerate(articles):
            # Create searchable text
            doc_text = f"{article['title']}\n\n{article['content']}"
            documents.append(doc_text)

            metadatas.append({
                "title": str(article.get('title', '')),
                "url": str(article.get('url', '')),
                "published_date": str(article.get('published_date', '')),
                "source": str(article.get('source', '')),
                "company": str(article.get('company', '')),
                "indication": str(article.get('indication', '')),
                "relevance_score": float(article.get('relevance_score', 0.0))
            })

            # Use URL as ID or generate unique ID
            article_id = article.get('id', f"{article['url']}_{idx}")
            ids.append(article_id)

        # Add to ChromaDB
        try:
            self.collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            logger.info(f"Added {len(articles)} articles to vector DB")
        except Exception as e:
            logger.error(f"Error adding articles to vector DB: {e}")

    def search_similar_articles(self, query: str, n_results: int = 5) -> List[Dict]:
        """Search for similar articles"""
        try:
            results = self.collection.query(
                query_texts=[query],
                n_results=n_results
            )

            if not results['documents'][0]:
                return []

            articles = []
            for i in range(len(results['documents'][0])):
                article = {
                    "content": results['documents'][0][i],
                    "metadata": results['metadatas'][0][i],
                    "distance": results['distances'][0][i] if 'distances' in results else None
                }
                articles.append(article)

            return articles

        except Exception as e:
            logger.error(f"Error searching articles: {e}")
            return []

    def get_context_for_summary(self, article: Dict) -> str:
        """Get relevant context from previous articles for better summarization"""
        # Search for similar articles
        query = f"{article['title']} {article.get('company', '')}"
        similar_articles = self.search_similar_articles(query, n_results=3)

        context = "Previous related news:\n"
        for art in similar_articles:
            context += f"- {art['metadata']['title']}\n"

        return context

    def get_articles_by_company(self, company: str, limit: int = 10) -> List[Dict]:
        """Get recent articles for a specific company"""
        try:
            results = self.collection.query(
                query_texts=[company],
                n_results=limit,
                where={"company": company}
            )

            articles = []
            for i in range(len(results['documents'][0])):
                articles.append({
                    "content": results['documents'][0][i],
                    "metadata": results['metadatas'][0][i]
                })

            return articles
        except Exception as e:
            logger.error(f"Error getting articles by company: {e}")
            return []


if __name__ == "__main__":
    rag = RAGSystem()

    # Test
    test_article = {
        "title": "Biogen announces new Alzheimer's trial results",
        "url": "https://example.com/article",
        "content": "Biogen today announced positive results from their Phase 3 trial...",
        "published_date": "2025-01-01T00:00:00",
        "source": "BioPharma Dive",
        "company": "Biogen",
        "indication": "alzheimers"
    }

    rag.add_articles([test_article])
    results = rag.search_similar_articles("Alzheimer's disease treatment")
    print(f"Found {len(results)} similar articles")
