# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Activate virtual environment (required before running anything)
source venv/bin/activate

# Run the full pipeline once
python pipeline1.py

# View logs
tail -f logs/pipeline.log
tail -f logs/pipeline_error.log

# Manage the launchd scheduler (runs Mondays at 7:00 AM)
launchctl load ~/Library/LaunchAgents/com.manuel.blog-curator.plist
launchctl unload ~/Library/LaunchAgents/com.manuel.blog-curator.plist
```

## Architecture

This is a weekly automated article curation pipeline for a Spanish-speaking LATAM tech audience. One run costs ~$0.05–0.15 and takes under 5 minutes.

**Pipeline flow (pipeline1.py orchestrates all steps):**

1. **Fetch** (`sources/`) — Pulls ~150 articles from four source types:
   - `rss.py` — 17 editorial RSS feeds (MIT Tech Review, Import AI, arXiv, FT, Wired, multiple Economist sections including Graphic Detail, etc.)
   - `hackernews.py` — HN top stories with score ≥ 200
   - `reddit.py` — Weekly top posts from r/MachineLearning and r/technology
   - `gmail_newsletters.py` — IMAP-fetched newsletters (The Rundown AI, Fintualist, DF Primer Click), each with a dedicated HTML/text parser. Skips silently if Gmail credentials are missing.

2. **Deduplicate** — URL-based deduplication in `pipeline1.py`, keeps first occurrence.

3. **Curate** (`curator.py`) — Single Claude API call with all ~120–130 articles. Claude selects and returns the top 20 enriched with: Spanish title/summary, topic cluster, tags, relevance score (1–10), `tiene_datos` flag, and cross-source count. Wrapped in `tenacity` retries; topic/tags/source are validated against the enum lists in `config.py` before returning (invalid → `"Otro"` or dropped).

4. **Write** (`notion_writer.py`) — Idempotent write to a Notion database. Paginates the full database first to collect existing URLs, then creates new pages with `tenacity` retries. Returns created/skipped/error counts.

## Configuration

All tunable parameters live in `config.py`:
- `CLAUDE_MODEL` — Claude model for curation (default: `claude-sonnet-4-5-20250929`)
- `TOP_N_FOR_NOTION` — Max articles written per run (default: 20)
- `MAX_AGE_DAYS` — Article freshness cutoff (default: 7); also bounds the Gmail IMAP `SINCE` window
- `HN_MIN_SCORE` / `REDDIT_MIN_SCORE` — Quality thresholds
- `RSS_FEEDS`, `REDDIT_SUBREDDITS`, `GMAIL_NEWSLETTERS` — Per-source feed lists. Adding a Gmail newsletter requires picking a `parser` from `{html_headings, fintualist_text, df_html}` in `gmail_newsletters.py` (or writing a new one).
- `VALID_SOURCES`, `VALID_TOPICS`, `VALID_TAGS` — Enum lists that must match Notion select/multi-select property options exactly. New source names added to `RSS_FEEDS` / `GMAIL_NEWSLETTERS` must also be added to `VALID_SOURCES`, or the curator will rewrite the source to `"Otro"`.

## Environment Variables

Required in `.env` (see `.env.example`):
- `ANTHROPIC_API_KEY`
- `NOTION_TOKEN`
- `NOTION_DATABASE_ID`

Optional (Gmail newsletter source skips silently if missing):
- `GMAIL_EMAIL`
- `GMAIL_APP_PASSWORD` — Google app password, not the account password. IMAP must be enabled.

## Notion Database Schema

Key properties: Título (EN title), Título ES, Fuente (source select), URL, Fecha publicación, Resumen ES, Topic cluster (select), Score (1–10), Cross-source count, Estado (status), Tags (multi-select), Tiene datos (checkbox).

The URL property is addressed in the Notion API as `userDefined:URL` (not `URL`) in `notion_writer.py` — this is intentional and matches how the database was created; do not "fix" it.

When adding new Notion properties, the corresponding values in `VALID_SOURCES`, `VALID_TOPICS`, or `VALID_TAGS` in `config.py` must match the Notion select option names exactly.
