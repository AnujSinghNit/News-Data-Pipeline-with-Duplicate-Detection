"""
=============================================================
  News Pipeline — Web Scraper
  File : scraper.py

  Primary  : Scrapes Times of India RSS feed for live headlines
  Fallback : Uses realistic simulated news data when network
             is unavailable (e.g., in sandboxed environments)

  Run this BEFORE pipeline.py to add extra news rows.
=============================================================
"""

import mysql.connector
from mysql.connector import Error
from datetime import date, timedelta
import requests
from bs4 import BeautifulSoup

# ── Database configuration ────────────────────────────────────────────────────
DB_CONFIG = {
    "host":     "localhost",
    "user":     "root",
    "password": "",
    "database": "news_pipeline_db",
}

# ── Scraping target ───────────────────────────────────────────────────────────
RSS_URL   = "https://timesofindia.indiatimes.com/rssfeeds/296589292.cms"
PORTAL_ID = "TOI_RSS"

CITY_KEYWORDS = [
    "Mumbai", "Delhi", "Kolkata", "Chennai", "Bangalore", "Bengaluru",
    "Hyderabad", "Pune", "Jaipur", "Ahmedabad", "Surat", "Lucknow",
]

# ── Simulated fallback data ───────────────────────────────────────────────────
SIMULATED_NEWS = [
    {
        "portalid": "TOI_RSS",
        "town":     "Bengaluru",
        "news":     "Bengaluru Metro Rail Corporation inaugurates three new stations on the Green Line corridor.",
        "date":     date.today() - timedelta(days=1),
    },
    {
        "portalid": "TOI_RSS",
        "town":     "Ahmedabad",
        "news":     "Ahmedabad hosts G20 tourism working group meeting with delegates from thirty-five nations.",
        "date":     date.today() - timedelta(days=2),
    },
    {
        "portalid": "TOI_RSS",
        "town":     "Mumbai",  # intentional duplicate town (different news)
        "news":     "Mumbai sees record property registrations in May 2024 driven by festive season demand.",
        "date":     date.today() - timedelta(days=3),
    },
    {
        "portalid": "TOI_RSS",
        "town":     "Lucknow",
        "news":     "Lucknow expressway expansion project to cut travel time to Agra by forty five minutes.",
        "date":     date.today() - timedelta(days=4),
    },
    # This next entry has the same news text as the Mumbai pipeline sample — intentional duplicate
    {
        "portalid": "TOI_RSS",
        "town":     "Mumbai",
        "news":     "Mumbai local train services disrupted due to heavy rainfall causing major delays across all lines.",
        "date":     date.today(),
    },
]


def detect_town(text: str) -> str:
    for city in CITY_KEYWORDS:
        if city.lower() in text.lower():
            return city
    return "National"


def scrape_live(max_items: int = 10) -> list[dict]:
    """Try to fetch real headlines from the RSS feed."""
    headers = {"User-Agent": "Mozilla/5.0 (compatible; NewsPipeline/1.0)"}
    try:
        response = requests.get(RSS_URL, headers=headers, timeout=10)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"[WARN] Could not reach RSS feed ({e}). Switching to simulated data.")
        return []

    soup  = BeautifulSoup(response.content, "xml")
    items = soup.find_all("item")[:max_items]

    results = []
    for item in items:
        title = item.find("title")
        desc  = item.find("description")
        pub   = item.find("pubDate")

        headline  = title.get_text(strip=True) if title else ""
        body      = desc.get_text(strip=True)  if desc  else ""
        full_text = f"{headline}. {body}".strip(". ").strip()

        news_date = date.today()
        if pub:
            try:
                from email.utils import parsedate
                parsed = parsedate(pub.get_text(strip=True))
                if parsed:
                    news_date = date(*parsed[:3])
            except Exception:
                pass

        results.append({
            "portalid": PORTAL_ID,
            "town":     detect_town(full_text),
            "news":     full_text[:1000],
            "date":     news_date,
        })

    return results


def insert_scraped_news(rows: list[dict]):
    """Insert scraped/simulated rows into the news table."""
    if not rows:
        print("[INFO] No rows to insert.")
        return

    connection = None
    cursor     = None
    inserted   = 0

    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        cursor     = connection.cursor()

        sql = ("INSERT INTO news (portalid, town, news, date) "
               "VALUES (%(portalid)s, %(town)s, %(news)s, %(date)s)")

        for row in rows:
            try:
                cursor.execute(sql, row)
                inserted += 1
                snippet = row["news"][:80]
                print(f"[INSERT] town={row['town']} | date={row['date']}")
                print(f"         {snippet}{'...' if len(row['news']) > 80 else ''}")
            except Error as e:
                print(f"[WARN] Row skipped due to error: {e}")

        connection.commit()
        print(f"\n[OK] Inserted {inserted}/{len(rows)} articles into 'news'.")

    except Error as e:
        print(f"[ERROR] Database error: {e}")
        if connection and connection.is_connected():
            connection.rollback()
            print("[ROLLBACK] Transaction rolled back.")

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


if __name__ == "__main__":
    print("=" * 65)
    print("  NEWS SCRAPER  —  Times of India RSS  (with fallback)")
    print("=" * 65)

    print(f"\n[INFO] Attempting live scrape from:\n  {RSS_URL}\n")
    rows = scrape_live(max_items=10)

    if not rows:
        print("[INFO] Using simulated news data for demonstration.\n")
        rows = SIMULATED_NEWS

    print(f"[INFO] {len(rows)} articles ready for insertion.\n")
    insert_scraped_news(rows)
    print("\n[DONE] Scraping complete. Now run pipeline.py to deduplicate.")
