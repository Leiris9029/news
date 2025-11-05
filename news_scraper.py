import feedparser
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from typing import List, Dict
from loguru import logger
import config
import time
from urllib.parse import urljoin, urlparse


class NewsArticle:
    def __init__(self, title: str, url: str, content: str,
                 published_date: datetime, source: str, company: str = None):
        self.title = title
        self.url = url
        self.content = content
        self.published_date = published_date
        self.source = source
        self.company = company

    def to_dict(self) -> Dict:
        return {
            "title": self.title,
            "url": self.url,
            "content": self.content,
            "published_date": self.published_date.isoformat(),
            "source": self.source,
            "company": self.company
        }


class NewsScraper:
    def __init__(self):
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        self.cutoff_date = datetime.now() - timedelta(days=config.MAX_NEWS_AGE_DAYS)

    def fetch_rss_feeds(self) -> List[NewsArticle]:
        """Fetch news from RSS feeds"""
        articles = []

        for feed_url in config.NEWS_SOURCES["rss_feeds"]:
            try:
                logger.info(f"Fetching RSS feed: {feed_url}")
                feed = feedparser.parse(feed_url)

                for entry in feed.entries:
                    # Parse published date
                    pub_date = datetime(*entry.published_parsed[:6]) if hasattr(entry, 'published_parsed') else datetime.now()

                    if pub_date < self.cutoff_date:
                        continue

                    # Check if related to our companies
                    if self._is_relevant_to_companies(entry.title + " " + entry.get('summary', '')):
                        article = NewsArticle(
                            title=entry.title,
                            url=entry.link,
                            content=entry.get('summary', ''),
                            published_date=pub_date,
                            source=feed_url
                        )
                        articles.append(article)
                        logger.info(f"Found relevant article: {entry.title}")

            except Exception as e:
                logger.error(f"Error fetching RSS feed {feed_url}: {e}")

        return articles

    def fetch_company_news(self, company: str, url: str) -> List[NewsArticle]:
        """Fetch news from company-specific pages"""
        articles = []

        try:
            logger.info(f"Fetching news for {company} from {url}")
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # Generic news extraction (needs customization per company)
            news_items = soup.find_all(['article', 'div'], class_=lambda x: x and ('news' in x.lower() or 'press' in x.lower()))

            for item in news_items[:10]:  # Limit to recent 10
                try:
                    title_elem = item.find(['h2', 'h3', 'a'])
                    if not title_elem:
                        continue

                    title = title_elem.get_text(strip=True)
                    link = title_elem.get('href', '') if title_elem.name == 'a' else item.find('a')['href']

                    # Make absolute URL
                    if link and not link.startswith('http'):
                        from urllib.parse import urljoin
                        link = urljoin(url, link)

                    article = NewsArticle(
                        title=title,
                        url=link,
                        content="",  # Will be filled by detail scraper
                        published_date=datetime.now(),  # Will be updated
                        source=url,
                        company=company
                    )
                    articles.append(article)
                    logger.info(f"Found article for {company}: {title}")

                except Exception as e:
                    logger.debug(f"Error parsing news item: {e}")
                    continue

        except Exception as e:
            logger.error(f"Error fetching company news for {company}: {e}")

        return articles

    def fetch_fiercepharma_archive(self, max_pages: int = 10) -> List[NewsArticle]:
        """Crawl FiercePharma archive pages"""
        articles = []
        base_url = "https://www.fiercepharma.com"

        for page in range(0, max_pages):
            try:
                # FiercePharma uses /pharma/latest format
                if page == 0:
                    url = f"{base_url}/pharma/latest"
                else:
                    url = f"{base_url}/pharma/latest?page={page}"
                logger.info(f"Crawling FiercePharma page {page + 1}")

                response = requests.get(url, headers=self.headers, timeout=15)
                response.raise_for_status()
                soup = BeautifulSoup(response.content, 'html.parser')

                # Find article links
                article_items = soup.find_all('article', class_='node--article')
                if not article_items:
                    article_items = soup.find_all('div', class_='article-item')

                page_has_relevant = False
                for item in article_items:
                    try:
                        title_elem = item.find(['h2', 'h3'])
                        if not title_elem:
                            continue

                        link_elem = title_elem.find('a')
                        if not link_elem:
                            continue

                        title = title_elem.get_text(strip=True)
                        link = urljoin(base_url, link_elem['href'])

                        # Check date
                        date_elem = item.find('time')
                        if date_elem and date_elem.get('datetime'):
                            pub_date = datetime.fromisoformat(date_elem['datetime'].replace('Z', '+00:00'))
                            pub_date = pub_date.replace(tzinfo=None)
                        else:
                            pub_date = datetime.now()

                        if pub_date < self.cutoff_date:
                            continue

                        # Check relevance
                        summary_elem = item.find('div', class_='summary')
                        summary = summary_elem.get_text(strip=True) if summary_elem else ""

                        if self._is_relevant_to_companies(title + " " + summary):
                            article = NewsArticle(
                                title=title,
                                url=link,
                                content=summary,
                                published_date=pub_date,
                                source="FiercePharma"
                            )
                            articles.append(article)
                            page_has_relevant = True
                            logger.info(f"Found FiercePharma article: {title}")

                    except Exception as e:
                        logger.debug(f"Error parsing FiercePharma item: {e}")
                        continue

                # Stop if no relevant articles on this page
                if not page_has_relevant and page > 2:
                    logger.info(f"No relevant articles on page {page}, stopping FiercePharma crawl")
                    break

                time.sleep(1)  # Be polite

            except Exception as e:
                logger.error(f"Error crawling FiercePharma page {page}: {e}")
                break

        return articles

    def fetch_biopharmadive_archive(self, max_pages: int = 10) -> List[NewsArticle]:
        """Crawl BioPharma Dive archive pages"""
        articles = []
        base_url = "https://www.biopharmadive.com"

        for page in range(1, max_pages + 1):
            try:
                url = f"{base_url}/news/?page={page}"
                logger.info(f"Crawling BioPharma Dive page {page}")

                response = requests.get(url, headers=self.headers, timeout=15)
                response.raise_for_status()
                soup = BeautifulSoup(response.content, 'html.parser')

                # Find article feed items
                article_items = soup.find_all('div', class_='feed')
                if not article_items:
                    article_items = soup.find_all('div', class_='row--article')

                page_has_relevant = False
                for item in article_items:
                    try:
                        title_elem = item.find('h3')
                        if not title_elem:
                            continue

                        link_elem = title_elem.find('a')
                        if not link_elem:
                            continue

                        title = title_elem.get_text(strip=True)
                        link = urljoin(base_url, link_elem['href'])

                        # Check date
                        date_elem = item.find('span', class_='feed__date')
                        if date_elem:
                            date_str = date_elem.get_text(strip=True)
                            try:
                                pub_date = datetime.strptime(date_str, "%B %d, %Y")
                            except:
                                pub_date = datetime.now()
                        else:
                            pub_date = datetime.now()

                        if pub_date < self.cutoff_date:
                            continue

                        # Check relevance
                        summary_elem = item.find('p', class_='feed__description')
                        summary = summary_elem.get_text(strip=True) if summary_elem else ""

                        if self._is_relevant_to_companies(title + " " + summary):
                            article = NewsArticle(
                                title=title,
                                url=link,
                                content=summary,
                                published_date=pub_date,
                                source="BioPharma Dive"
                            )
                            articles.append(article)
                            page_has_relevant = True
                            logger.info(f"Found BioPharma Dive article: {title}")

                    except Exception as e:
                        logger.debug(f"Error parsing BioPharma Dive item: {e}")
                        continue

                # Stop if no relevant articles on this page
                if not page_has_relevant and page > 2:
                    logger.info(f"No relevant articles on page {page}, stopping BioPharma Dive crawl")
                    break

                time.sleep(1)  # Be polite

            except Exception as e:
                logger.error(f"Error crawling BioPharma Dive page {page}: {e}")
                break

        return articles

    def fetch_gen_archive(self, max_pages: int = 10) -> List[NewsArticle]:
        """Crawl GEN (Genetic Engineering News) archive pages"""
        articles = []
        base_url = "https://www.genengnews.com"

        for page in range(1, max_pages + 1):
            try:
                url = f"{base_url}/topics/drug-discovery/page/{page}/"
                logger.info(f"Crawling GEN page {page}")

                response = requests.get(url, headers=self.headers, timeout=15)
                response.raise_for_status()
                soup = BeautifulSoup(response.content, 'html.parser')

                # Find article items
                article_items = soup.find_all('article')

                page_has_relevant = False
                for item in article_items:
                    try:
                        title_elem = item.find(['h2', 'h3'])
                        if not title_elem:
                            continue

                        link_elem = title_elem.find('a')
                        if not link_elem:
                            continue

                        title = title_elem.get_text(strip=True)
                        link = urljoin(base_url, link_elem['href'])

                        # Check date
                        date_elem = item.find('time')
                        if date_elem and date_elem.get('datetime'):
                            pub_date = datetime.fromisoformat(date_elem['datetime'].replace('Z', '+00:00'))
                            pub_date = pub_date.replace(tzinfo=None)
                        else:
                            pub_date = datetime.now()

                        if pub_date < self.cutoff_date:
                            continue

                        # Check relevance
                        summary_elem = item.find('div', class_='entry-content')
                        if not summary_elem:
                            summary_elem = item.find('p')
                        summary = summary_elem.get_text(strip=True) if summary_elem else ""

                        if self._is_relevant_to_companies(title + " " + summary):
                            article = NewsArticle(
                                title=title,
                                url=link,
                                content=summary,
                                published_date=pub_date,
                                source="GEN"
                            )
                            articles.append(article)
                            page_has_relevant = True
                            logger.info(f"Found GEN article: {title}")

                    except Exception as e:
                        logger.debug(f"Error parsing GEN item: {e}")
                        continue

                # Stop if no relevant articles on this page
                if not page_has_relevant and page > 2:
                    logger.info(f"No relevant articles on page {page}, stopping GEN crawl")
                    break

                time.sleep(1)  # Be polite

            except Exception as e:
                logger.error(f"Error crawling GEN page {page}: {e}")
                break

        return articles

    def fetch_all_news(self) -> List[NewsArticle]:
        """Fetch news from all sources"""
        all_articles = []
        seen_urls = set()

        # Fetch RSS feeds
        all_articles.extend(self.fetch_rss_feeds())

        # Fetch archive crawling (for historical data)
        all_articles.extend(self.fetch_fiercepharma_archive())
        all_articles.extend(self.fetch_biopharmadive_archive())
        all_articles.extend(self.fetch_gen_archive())

        # Fetch company-specific news
        for company, url in config.NEWS_SOURCES["company_urls"].items():
            all_articles.extend(self.fetch_company_news(company, url))

        # Remove duplicates based on URL
        unique_articles = []
        for article in all_articles:
            if article.url not in seen_urls:
                seen_urls.add(article.url)
                unique_articles.append(article)

        logger.info(f"Total articles fetched: {len(all_articles)}, unique: {len(unique_articles)}")
        return unique_articles

    def _is_relevant_to_companies(self, text: str) -> bool:
        """Check if text mentions any of our target companies OR target indications"""
        text_lower = text.lower()

        # Check company names
        for company in config.PHARMA_COMPANIES:
            if company.lower() in text_lower:
                return True

        # Check indication keywords (OR condition)
        for indication, keywords in config.INDICATIONS.items():
            for keyword in keywords:
                if keyword.lower() in text_lower:
                    return True

        return False


if __name__ == "__main__":
    scraper = NewsScraper()
    articles = scraper.fetch_all_news()
    print(f"Fetched {len(articles)} articles")
    for article in articles[:5]:
        print(f"- {article.title}")
