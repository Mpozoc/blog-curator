"""Escritura de artículos curados a la database de Notion."""
import os
from notion_client import Client
from tenacity import retry, stop_after_attempt, wait_exponential


def _get_existing_urls(notion: Client, database_id: str) -> set[str]:
    """Obtiene todas las URLs ya en la database (para deduplicar)."""
    existing = set()
    cursor = None

    while True:
        kwargs = {"database_id": database_id, "page_size": 100}
        if cursor:
            kwargs["start_cursor"] = cursor

        resp = notion.databases.query(**kwargs)
        for page in resp.get("results", []):
            props = page.get("properties", {})
            url_prop = props.get("userDefined:URL", {})
            url = url_prop.get("url")
            if url:
                existing.add(url)

        if not resp.get("has_more"):
            break
        cursor = resp.get("next_cursor")

    return existing


def _truncate(text: str, max_chars: int = 2000) -> str:
    """Notion rich_text tiene límite de 2000 chars por bloque."""
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[:max_chars - 3] + "..."


def _build_page_properties(article: dict) -> dict:
    """Convierte el dict enriquecido al formato properties de Notion."""
    return {
        "Título": {
            "title": [{"text": {"content": article["title"][:200]}}]
        },
        "Título ES": {
            "rich_text": [{"text": {"content": _truncate(article["titulo_es"], 200)}}]
        },
        "Fuente": {
            "select": {"name": article["source"]}
        },
        "userDefined:URL": {
            "url": article["url"]
        },
        "Fecha publicación": {
            "date": {"start": article["published"]}
        },
        "Resumen ES": {
            "rich_text": [{"text": {"content": _truncate(article["resumen_es"])}}]
        },
        "Topic cluster": {
            "select": {"name": article["topic_cluster"]}
        },
        "Score": {
            "number": article["score"]
        },
        "Cross-source count": {
            "number": article["cross_source_count"]
        },
        "Estado": {
            "status": {"name": "Not started"}
        },
        "Tags": {
            "multi_select": [{"name": t} for t in article["tags"]]
        },
        "Tiene datos": {
            "checkbox": article["tiene_datos"]
        },
    }


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10))
def _create_page(notion: Client, database_id: str, article: dict):
    notion.pages.create(
        parent={"database_id": database_id},
        properties=_build_page_properties(article),
    )


def write_to_notion(articles: list[dict]) -> dict:
    """Escribe artículos a Notion, saltando duplicados por URL."""
    token = os.environ.get("NOTION_TOKEN")
    db_id = os.environ.get("NOTION_DATABASE_ID")

    if not token or not db_id:
        raise RuntimeError("Faltan NOTION_TOKEN o NOTION_DATABASE_ID en .env")

    notion = Client(auth=token)

    print("\n  Leyendo artículos existentes en Notion...")
    existing_urls = _get_existing_urls(notion, db_id)
    print(f"  Ya hay {len(existing_urls)} artículos en la database")

    created = 0
    skipped = 0
    errors  = 0

    for article in articles:
        if article["url"] in existing_urls:
            skipped += 1
            continue

        try:
            _create_page(notion, db_id, article)
            created += 1
            print(f"  ✓ [{article['source']:16s}] {article['titulo_es'][:60]}")
        except Exception as e:
            errors += 1
            print(f"  ✗ ERROR: {article['title'][:60]} — {e}")

    return {"created": created, "skipped": skipped, "errors": errors}
