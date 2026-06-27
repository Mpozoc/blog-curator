"""Top posts de subreddits vía endpoints JSON públicos (sin auth)."""
import requests
from datetime import datetime
from config import REDDIT_SUBREDDITS, REDDIT_USER_AGENT, REDDIT_MIN_SCORE


def fetch_reddit_articles() -> list[dict]:
    """Obtiene top posts semanales de subreddits configurados."""
    articles = []
    headers  = {"User-Agent": REDDIT_USER_AGENT}

    for source, url in REDDIT_SUBREDDITS.items():
        try:
            resp = requests.get(url, headers=headers, timeout=10)
            if resp.status_code != 200:
                print(f"  {source:20s} → ERROR HTTP {resp.status_code}")
                continue

            data = resp.json()
            count = 0

            for post in data.get("data", {}).get("children", []):
                p     = post.get("data", {})
                score = p.get("score", 0)

                if score < REDDIT_MIN_SCORE:
                    continue

                post_url    = p.get("url", "")
                reddit_link = f"https://reddit.com{p.get('permalink', '')}"

                if post_url == reddit_link or p.get("is_self"):
                    final_url = reddit_link
                else:
                    final_url = post_url or reddit_link

                articles.append({
                    "source":    source,
                    "title":     p.get("title", "").strip(),
                    "url":       final_url,
                    "summary":   (p.get("selftext", "")[:400]
                                  or f"{score} upvotes · r/{p.get('subreddit', '')}"),
                    "published": datetime.fromtimestamp(
                                    p.get("created_utc", 0)
                                 ).date().isoformat(),
                    "score":     score,
                })
                count += 1

            print(f"  {source:20s} → {count} artículos (score ≥ {REDDIT_MIN_SCORE})")
        except Exception as e:
            print(f"  {source:20s} → ERROR: {e}")

    return articles
