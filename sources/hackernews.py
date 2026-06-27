"""Top stories de Hacker News vía API pública (sin auth)."""
import requests
from datetime import datetime, timedelta
from config import HN_TOP_STORIES_URL, HN_ITEM_URL, HN_MIN_SCORE, HN_MAX_ITEMS, MAX_AGE_DAYS


def fetch_hn_articles() -> list[dict]:
    """Obtiene top stories de HN con score mínimo."""
    articles = []
    cutoff_ts = (datetime.now() - timedelta(days=MAX_AGE_DAYS)).timestamp()

    try:
        top_ids = requests.get(HN_TOP_STORIES_URL, timeout=10).json()
        top_ids = top_ids[:HN_MAX_ITEMS]
    except Exception as e:
        print(f"  HN ERROR leyendo top stories: {e}")
        return []

    for item_id in top_ids:
        try:
            item = requests.get(
                HN_ITEM_URL.format(id=item_id),
                timeout=5
            ).json()

            if not item:
                continue

            score = item.get("score", 0)
            url   = item.get("url")

            if score < HN_MIN_SCORE or not url:
                continue

            if item.get("time", 0) < cutoff_ts:
                continue

            articles.append({
                "source":    "Hacker News",
                "title":     item.get("title", "").strip(),
                "url":       url,
                "summary":   f"{score} puntos · {item.get('descendants', 0)} comentarios",
                "published": datetime.fromtimestamp(item["time"]).date().isoformat(),
                "score":     score,
            })
        except Exception:
            continue

    print(f"  HN Hacker News          → {len(articles)} artículos (score ≥ {HN_MIN_SCORE})")
    return articles
