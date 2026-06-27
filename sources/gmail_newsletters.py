"""Newsletters desde Gmail vía IMAP: The Rundown AI, Fintualist, Diario Financiero."""
import imaplib
import email
import os
import re
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime
from bs4 import BeautifulSoup
from config import MAX_AGE_DAYS, GMAIL_NEWSLETTERS

IMAP_HOST = "imap.gmail.com"


def fetch_newsletter_articles() -> list[dict]:
    """Lee todos los newsletters de Gmail configurados en GMAIL_NEWSLETTERS."""
    gmail_user = os.environ.get("GMAIL_EMAIL")
    gmail_pass = os.environ.get("GMAIL_APP_PASSWORD")

    if not gmail_user or not gmail_pass:
        print("  Newsletters Gmail → SKIP (faltan GMAIL_EMAIL o GMAIL_APP_PASSWORD en .env)")
        return []

    try:
        mail = imaplib.IMAP4_SSL(IMAP_HOST)
        mail.login(gmail_user, gmail_pass)
        mail.select("inbox")
    except Exception as e:
        print(f"  Newsletters Gmail → ERROR de conexión: {e}")
        return []

    since = (datetime.now() - timedelta(days=MAX_AGE_DAYS)).strftime("%d-%b-%Y")
    all_articles = []

    for cfg in GMAIL_NEWSLETTERS:
        source   = cfg["source"]
        sender   = cfg["sender"]
        parser   = cfg["parser"]
        subj_filter = cfg.get("subject_filter", "")

        try:
            _, data = mail.search(None, f'FROM "{sender}" SINCE {since}')
            nums = data[0].split() if data[0] else []
            count = 0

            for num in nums:
                _, msg_data = mail.fetch(num, "(RFC822)")
                msg = email.message_from_bytes(msg_data[0][1])

                if subj_filter and subj_filter.lower() not in (msg.get("Subject", "").lower()):
                    continue

                date_str = datetime.now().date().isoformat()
                if msg.get("Date"):
                    try:
                        date_str = parsedate_to_datetime(msg["Date"]).date().isoformat()
                    except Exception:
                        pass

                html_body, text_body = _extract_bodies(msg)

                if parser == "html_headings" and html_body:
                    articles = _parse_html_headings(html_body, date_str, source)
                elif parser == "fintualist_text" and text_body:
                    articles = _parse_fintualist(text_body, date_str)
                elif parser == "df_html" and html_body:
                    articles = _parse_df_html(html_body, date_str)
                else:
                    articles = []

                all_articles.extend(articles)
                count += len(articles)

            print(f"  {source:22s} → {count} artículos")

        except Exception as e:
            print(f"  {source:22s} → ERROR: {e}")

    try:
        mail.close()
        mail.logout()
    except Exception:
        pass

    return all_articles


# ── Utilidades ──────────────────────────────────────────────────────────────

def _extract_bodies(msg) -> tuple[str | None, str | None]:
    html_body, text_body = None, None
    for part in msg.walk():
        ct = part.get_content_type()
        if ct == "text/html" and html_body is None:
            html_body = part.get_payload(decode=True).decode("utf-8", errors="replace")
        elif ct == "text/plain" and text_body is None:
            text_body = part.get_payload(decode=True).decode("utf-8", errors="replace")
    return html_body, text_body


# ── Parser: encabezados HTML genérico (The Rundown AI) ───────────────────────

_SKIP_HEADINGS = {"quick hits", "sponsored", "advertisement", "unsubscribe", "tools & resources"}
_SKIP_DOMAINS  = {"beehiiv", "unsubscribe", "therundown.ai/p/"}


def _parse_html_headings(html: str, date_str: str, source: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    articles, seen_urls = [], set()

    for heading in soup.find_all(["h1", "h2", "h3"]):
        title = heading.get_text(strip=True)
        if not title or len(title) < 15:
            continue
        if any(kw in title.lower() for kw in _SKIP_HEADINGS):
            continue

        summary_parts, url = [], ""
        node = heading.find_next_sibling()
        while node and node.name not in ["h1", "h2", "h3"]:
            text = node.get_text(strip=True)
            if text:
                summary_parts.append(text)
            if not url:
                link = node.find("a", href=re.compile(r"^https?://"))
                if link and not any(d in link["href"] for d in _SKIP_DOMAINS):
                    url = link["href"]
            node = node.find_next_sibling()
            if len(summary_parts) >= 4:
                break

        if not url or url in seen_urls:
            continue
        seen_urls.add(url)
        articles.append({
            "source":    source,
            "title":     title,
            "url":       url,
            "summary":   " ".join(summary_parts)[:400],
            "published": date_str,
            "score":     None,
        })

    return articles


# ── Parser: Fintualist (texto plano, links numerados) ───────────────────────

_FT_ARTICLE = re.compile(
    r'\n([A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ\s,:"\'·¿?¡!%()\-\.\/\d]{15,})\s\[\d+\]\n\n_([^\n]+)_\n\n(.*?)\n\n\s*\[Seguir leyendo\] \[(\d+)\]',
    re.DOTALL,
)


def _parse_fintualist(text: str, date_str: str) -> list[dict]:
    links: dict[int, str] = {}
    links_match = re.search(r'Links:\n-+\n(.*)', text, re.DOTALL)
    if links_match:
        for m in re.finditer(r'\[(\d+)\] (https?://[^\s]+)', links_match.group(1)):
            links[int(m.group(1))] = m.group(2)

    articles = []
    for m in _FT_ARTICLE.finditer(text):
        title    = m.group(1).strip()
        author   = m.group(2).strip()
        body     = m.group(3).strip()
        link_num = int(m.group(4))
        url      = links.get(link_num, "")

        if not url:
            continue

        articles.append({
            "source":    "Fintualist",
            "title":     title.title(),
            "url":       url,
            "summary":   f"{author}. {body[:350]}",
            "published": date_str,
            "score":     None,
        })

    return articles


# ── Parser: Diario Financiero Primer Click (HTML) ───────────────────────────

_DF_LINK_TEXT = {"VER MÁS", "LEER MÁS", "VER MAS", "LEER MAS"}


def _parse_df_html(html: str, date_str: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    articles, seen_urls = [], set()

    for link in soup.find_all("a", href=re.compile(r"https?://.*df\.cl")):
        if link.get_text(strip=True) not in _DF_LINK_TEXT:
            continue
        url = link["href"]
        if url in seen_urls:
            continue

        container = link.find_parent(["td", "div", "p"])
        if not container:
            # Subir un nivel más
            container = link.parent
        if not container:
            continue

        parts = [t.strip() for t in container.stripped_strings
                 if t.strip() and t.strip() not in _DF_LINK_TEXT]
        if not parts:
            continue

        title   = parts[0]
        summary = " ".join(parts[1:])[:400] if len(parts) > 1 else ""

        if len(title) < 15:
            continue

        seen_urls.add(url)
        articles.append({
            "source":    "Diario Financiero",
            "title":     title,
            "url":       url,
            "summary":   summary,
            "published": date_str,
            "score":     None,
        })

    return articles
