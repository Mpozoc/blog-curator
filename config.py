"""Configuración de fuentes y parámetros del pipeline."""

# RSS editorial ─────────────────────────────────────────────
RSS_FEEDS = {
    "MIT Tech Review":   "https://www.technologyreview.com/feed/",
    "Noahpinion":        "https://www.noahpinion.blog/feed",
    "Import AI":         "https://jack-clark.net/feed/",
    "The Verge":         "https://www.theverge.com/tech/rss/index.xml",
    "Ars Technica":      "https://feeds.arstechnica.com/arstechnica/technology-lab",
    "IEEE Spectrum":     "https://spectrum.ieee.org/feeds/feed.rss",
    "Our World in Data": "https://ourworldindata.org/atom.xml",
    "arXiv":             "http://export.arxiv.org/rss/cs.AI",
    "The Economist":               "https://www.economist.com/science-and-technology/rss.xml",
    "Economist Graphic Detail":    "https://www.economist.com/graphic-detail/rss.xml",
    "Economist Finance":           "https://www.economist.com/finance-and-economics/rss.xml",
    "Economist Business":          "https://www.economist.com/business/rss.xml",
    "Economist International":     "https://www.economist.com/international/rss.xml",
    "Financial Times":   "https://www.ft.com/technology?format=rss",
    "The Atlantic":      "https://www.theatlantic.com/feed/all/",
    "Wired":             "https://www.wired.com/feed/rss",
    "New Yorker":        "https://www.newyorker.com/feed/everything",
}

# Hacker News ───────────────────────────────────────────────
# API pública sin autenticación: https://github.com/HackerNews/API
HN_TOP_STORIES_URL = "https://hacker-news.firebaseio.com/v0/topstories.json"
HN_ITEM_URL        = "https://hacker-news.firebaseio.com/v0/item/{id}.json"
HN_MIN_SCORE       = 200   # solo posts con 200+ upvotes
HN_MAX_ITEMS       = 40    # revisa top 40

# Reddit ────────────────────────────────────────────────────
# Endpoints JSON públicos sin auth (requieren User-Agent)
REDDIT_SUBREDDITS = {
    "Reddit ML":   "https://www.reddit.com/r/MachineLearning/top.json?t=week&limit=25",
    "Reddit Tech": "https://www.reddit.com/r/technology/top.json?t=week&limit=25",
}
REDDIT_USER_AGENT = "BlogCurator/1.0 (personal use)"
REDDIT_MIN_SCORE  = 100

# Ventana temporal ──────────────────────────────────────────
MAX_AGE_DAYS = 7    # solo artículos de los últimos 7 días

# Curación con Claude ───────────────────────────────────────
CLAUDE_MODEL = "claude-sonnet-4-5-20250929"
TOP_N_FOR_NOTION = 20   # máximo artículos que llegan a Notion por corrida

# Notion ────────────────────────────────────────────────────
# IDs asignados al crear la database
NOTION_DATA_SOURCE_ID = "d0c0de4d-ad70-4019-8454-60ce94dddbbd"

# Mapeo de nombres a valores válidos en Notion
# Newsletters Gmail ─────────────────────────────────────────
# parser: "html_headings" | "fintualist_text" | "df_html"
GMAIL_NEWSLETTERS = [
    {"source": "The Rundown AI",    "sender": "news@daily.therundown.ai",  "parser": "html_headings"},
    {"source": "Fintualist",        "sender": "newsletter@fintualist.com", "parser": "fintualist_text"},
    {"source": "Diario Financiero", "sender": "titulares@df.cl",           "parser": "df_html",
     "subject_filter": "Primer Click"},
]

VALID_SOURCES = [
    "MIT Tech Review", "Noahpinion", "Import AI", "The Verge", "Ars Technica",
    "IEEE Spectrum", "Our World in Data", "arXiv",
    "The Economist", "Economist Graphic Detail", "Economist Finance",
    "Economist Business", "Economist International",
    "Financial Times", "The Atlantic", "Wired", "New Yorker",
    "The Rundown AI", "Fintualist", "Diario Financiero",
    "Hacker News", "Reddit ML", "Reddit Tech", "Otro",
]
VALID_TOPICS = [
    "IA / ML", "Economía", "Sociedad", "Tech LATAM",
    "Tendencias", "Políticas y regulación", "Otro",
]
VALID_TAGS = [
    "IA", "Datos", "Startups", "Big Tech", "Chile", "Latinoamérica",
    "Geopolítica", "Empleo", "Educación", "Salud",
]
