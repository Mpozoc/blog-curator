"""
Pipeline 1 — Curación automática semanal
Flujo: RSS + HN + Reddit → dedup → Claude cura + traduce → Notion
"""
import sys
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

from sources import fetch_rss_articles, fetch_hn_articles, fetch_reddit_articles, fetch_newsletter_articles
from curator import curate_articles
from notion_writer import write_to_notion


def dedupe_by_url(articles: list[dict]) -> list[dict]:
    """Elimina artículos con URL duplicada (preserva el primero)."""
    seen = set()
    unique = []
    for a in articles:
        url = a["url"]
        if url and url not in seen:
            seen.add(url)
            unique.append(a)
    return unique


def main():
    start = datetime.now()
    print(f"\n{'═'*60}")
    print(f" Pipeline 1 — Curación de artículos")
    print(f" {start.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'═'*60}")

    print("\n[1/4] Leyendo fuentes...")
    all_articles = []
    all_articles += fetch_rss_articles()
    all_articles += fetch_hn_articles()
    all_articles += fetch_reddit_articles()
    all_articles += fetch_newsletter_articles()

    print(f"\n  Total bruto: {len(all_articles)} artículos")

    print("\n[2/4] Deduplicando por URL...")
    unique = dedupe_by_url(all_articles)
    print(f"  Únicos: {len(unique)}")

    if not unique:
        print("\n⚠ No hay artículos para procesar. Saliendo.")
        sys.exit(0)

    print("\n[3/4] Curando con Claude...")
    try:
        enriched = curate_articles(unique)
    except Exception as e:
        print(f"\n✗ ERROR en curación: {e}")
        sys.exit(1)

    if not enriched:
        print("\n⚠ Claude no seleccionó artículos. Saliendo.")
        sys.exit(0)

    print("\n[4/4] Escribiendo a Notion...")
    try:
        stats = write_to_notion(enriched)
    except Exception as e:
        print(f"\n✗ ERROR en Notion: {e}")
        sys.exit(1)

    elapsed = (datetime.now() - start).total_seconds()
    print(f"\n{'═'*60}")
    print(f" Completado en {elapsed:.1f}s")
    print(f" Nuevos: {stats['created']} · Duplicados: {stats['skipped']} · Errores: {stats['errors']}")
    print(f"{'═'*60}\n")


if __name__ == "__main__":
    main()
