"""
=============================================================
  News Pipeline — Duplicate Detection & Transfer
  File : pipeline.py

  Flow:
    1. Connect to MySQL (news_pipeline_db)
    2. Read all rows from `news`
    3. For each row, check if the same news text already
       exists in `kf_docmnt`
    4. Insert only unique rows; skip duplicates with a message
    5. Print a summary at the end
=============================================================
"""

import mysql.connector
from mysql.connector import Error

# ── Database configuration ────────────────────────────────────────────────────
DB_CONFIG = {
    "host":     "localhost",
    "user":     "root",       # change if you use a different MySQL user
    "password": "",           # change to your MySQL password if set
    "database": "news_pipeline_db",
}


# ── Helpers ───────────────────────────────────────────────────────────────────

def get_connection():
    """Create and return a MySQL connection."""
    return mysql.connector.connect(**DB_CONFIG)


def fetch_all_news(cursor):
    """Return every row from the news table."""
    cursor.execute("SELECT newsid, portalid, town, news, date FROM news")
    return cursor.fetchall()


def news_exists_in_kf(cursor, news_text: str) -> bool:
    """Return True if news_text is already present in kf_docmnt."""
    cursor.execute(
        "SELECT COUNT(*) FROM kf_docmnt WHERE news = %s",
        (news_text,)
    )
    (count,) = cursor.fetchone()
    return count > 0


def insert_into_kf(cursor, row: tuple):
    """Insert a single row (portalid, town, news, date) into kf_docmnt."""
    _, portalid, town, news, date = row          # skip newsid
    cursor.execute(
        "INSERT INTO kf_docmnt (portalid, town, news, date) "
        "VALUES (%s, %s, %s, %s)",
        (portalid, town, news, date),
    )


# ── Main pipeline ─────────────────────────────────────────────────────────────

def run_pipeline():
    connection = None
    cursor     = None

    inserted_count  = 0
    duplicate_count = 0

    print("=" * 65)
    print("  NEWS DEDUPLICATION PIPELINE")
    print("=" * 65)

    try:
        # ── Connect ───────────────────────────────────────────────────────────
        connection = get_connection()
        cursor     = connection.cursor()
        print(f"\n[OK] Connected to MySQL database: {DB_CONFIG['database']}\n")

        # ── Read source rows ──────────────────────────────────────────────────
        news_rows = fetch_all_news(cursor)
        print(f"[INFO] Total rows fetched from 'news' table: {len(news_rows)}\n")
        print("-" * 65)

        # ── Process each row ──────────────────────────────────────────────────
        for row in news_rows:
            newsid, portalid, town, news_text, date = row

            if news_exists_in_kf(cursor, news_text):
                duplicate_count += 1
                print(f"[SKIP]  Duplicate — newsid={newsid} | town={town}")
                print(f"        \"{news_text[:70]}...\"" if len(news_text) > 70
                      else f"        \"{news_text}\"")
            else:
                insert_into_kf(cursor, row)
                inserted_count += 1
                print(f"[INSERT] newsid={newsid} | portalid={portalid} | town={town}")
                print(f"         \"{news_text[:70]}...\"" if len(news_text) > 70
                      else f"         \"{news_text}\"")

            print()

        # ── Commit ────────────────────────────────────────────────────────────
        connection.commit()

        # ── Summary ───────────────────────────────────────────────────────────
        print("=" * 65)
        print("  PIPELINE SUMMARY")
        print("=" * 65)
        print(f"  Total rows in 'news'    : {len(news_rows)}")
        print(f"  Inserted into kf_docmnt : {inserted_count}")
        print(f"  Duplicates skipped      : {duplicate_count}")
        print("=" * 65)

        # ── Print final kf_docmnt contents ───────────────────────────────────
        cursor.execute("SELECT kfid, portalid, town, news, date FROM kf_docmnt")
        kf_rows = cursor.fetchall()
        print(f"\n[kf_docmnt] {len(kf_rows)} unique records:\n")
        for r in kf_rows:
            kfid, portalid, town, news, date = r
            print(f"  kfid={kfid} | {portalid} | {town} | {date}")
            print(f"    {news[:80]}")
            print()

    except Error as e:
        print(f"\n[ERROR] MySQL error: {e}")
        if connection and connection.is_connected():
            connection.rollback()
            print("[ROLLBACK] Transaction rolled back.")

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()
            print("[OK] Database connection closed.")


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    run_pipeline()
