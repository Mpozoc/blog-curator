"""Lee The Rundown AI newsletter desde Gmail vía IMAP."""
import imaplib
import email
import os
import re
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from bs4 import BeautifulSoup
from config import MAX_AGE_DAYS

IMAP_HOST = "imap.gmail.com"
RUNDOWN_SENDER = "news@daily.therundown.ai"

SKIP_TITLES = {"quick hits", "sponsored", "advertisement", "unsubscribe", "tools & resources"}


def fetch_rundown_articles() -> list[dict]:
    """Lee emails de The Rundown AI del inbox y extrae artículos."""
    gmail_user = os.environ.get("GMAIL_EMAIL")
    gmail_pass = os.environ.get("GMAIL_APP_PASSWORD")

    if not gmail_user or not gmail_pass:
        print("  The Rundown AI    → SKIP (faltan GMAIL_EMAIL o GMAIL_APP_PASSWORD en .env)")
        return []

    try:
        mail = imaplib.IMAP4_SSL(IMAP_HOST)
        mail.login(gmail_user, gmail_pass)
        mail.select("inbox")

        since = (datetime.now() - timedelta(days=MAX_AGE_DAYS)).strftime("%d-%b-%Y")
        _, data = mail.search(None, f'FROM "{RUNDOWN_SENDER}" SINCE {since}')

        articles = []
        for num in (data[0].split() if data[0] else []):
            _, msg_data = mail.fetch(num, "(RFC822)")
            msg = email.message_from_bytes(msg_data[0][1])

            date_str = datetime.now().date().isoformat()
            if msg["Date"]:
                try:
                    date_str = parsedate_to_datetime(msg["Date"]).date().isoformat()
                except Exception:
                    pass

            html_body = None
            for part in msg.walk():
                if part.get_content_type() == "text/html":
                    payload = part.get_payload(decode=True)
                    html_body = payload.decode("utf-8", errors="replace")
                    break

            if html_body:
                articles.extend(_parse_html(html_body, date_str))

        mail.close()
        mail.logout()

        print(f"  The Rundown AI    → {len(articles)} artículos")
        return articles

    except Exception as e:
        print(f"  The Rundown AI    → ERROR: {e}")
        return []


def _parse_html(html: str, date_str: str) -> list[dict]:
    """Extrae artículos del HTML del newsletter buscando encabezados con links."""
    soup = BeautifulSoup(html, "html.parser")
    articles = []
    seen_urls = set()

    for heading in soup.find_all(["h1", "h2", "h3"]):
        title = heading.get_text(strip=True)
        if not title or len(title) < 15:
            continue
        if any(kw in title.lower() for kw in SKIP_TITLES):
            continue

        # Recopilar párrafos y primer link hasta el próximo encabezado
        summary_parts = []
        url = ""
        node = heading.find_next_sibling()
        while node and node.name not in ["h1", "h2", "h3"]:
            text = node.get_text(strip=True)
            if text:
                summary_parts.append(text)
            if not url:
                link = node.find("a", href=re.compile(r"^https?://"))
                if link:
                    href = link["href"]
                    if not any(skip in href for skip in ["beehiiv", "unsubscribe", "therundown.ai/p/"]):
                        url = href
            node = node.find_next_sibling()
            if len(summary_parts) >= 4:
                break

        if not url or url in seen_urls:
            continue

        seen_urls.add(url)
        articles.append({
            "source":    "The Rundown AI",
            "title":     title,
            "url":       url,
            "summary":   " ".join(summary_parts)[:400],
            "published": date_str,
            "score":     None,
        })

    return articles
