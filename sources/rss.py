"""Lectura de feeds RSS editoriales."""
import feedparser
from datetime import datetime, timedelta
from config import RSS_FEEDS, MAX_AGE_DAYS


def fetch_rss_articles() -> list[dict]:
    """Lee todos los RSS configurados y retorna artículos recientes."""
    articles = []
    cutoff = datetime.now() - timedelta(days=MAX_AGE_DAYS)

    for source, url in RSS_FEEDS.items():
        try:
            feed = feedparser.parse(url)
            count = 0
            for entry in feed.entries[:15]:
                pub = entry.get("published_parsed") or entry.get("updated_parsed")
                if pub:
                    pub_date = datetime(*pub[:6])
                    if pub_date < cutoff:
                        continue
                    pub_iso = pub_date.date().isoformat()
                else:
                    pub_iso = datetime.now().date().isoformat()

                summary = entry.get("summary", "")[:500]

                articles.append({
                    "source":    source,
                    "title":     entry.get("title", "").strip(),
                    "url":       entry.get("link", "").strip(),
                    "summary":   summary,
                    "published": pub_iso,
                    "score":     None,    # RSS no tiene score social
                })
                count += 1
            print(f"  RSS {source:20s} → {count} artículos recientes")
        except Exception as e:
            print(f"  RSS {source:20s} → ERROR: {e}")

    return articles
