import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime
import time

# ── Page Configuration ───────────────────────────────────────────────────────
st.set_page_config(
    page_title="News Data Pipeline",
    page_icon="📰",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ── Custom CSS for Professional Blue & White Theme ────────────────────────────
st.markdown("""
    <style>
    /* Main Background */
    .stApp {
        background-color: #f0f4f8;
    }
    
    /* Header Styling */
    .main-header {
        font-family: 'Outfit', sans-serif;
        color: #2563eb;
        font-size: 2.5rem;
        font-weight: 800;
        margin-bottom: 0.5rem;
    }
    
    .sub-header {
        color: #64748b;
        font-size: 1rem;
        margin-bottom: 2rem;
        font-weight: 500;
    }
    
    /* Panel/Card Styling */
    .css-1r6slb0, .stVerticalBlock {
        background-color: white;
        padding: 1.5rem;
        border-radius: 1.25rem;
        border: 1px solid #e2e8f0;
        box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.05);
    }
    
    /* Table Styling */
    .stDataFrame {
        border-radius: 0.75rem;
        overflow: hidden;
    }
    
    /* Button Styling */
    .stButton>button {
        border-radius: 0.75rem;
        padding: 0.5rem 2rem;
        font-weight: 700;
        transition: all 0.2s;
    }
    
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(37, 99, 235, 0.2);
    }
    
    /* Metric Styling */
    [data-testid="stMetricValue"] {
        color: #2563eb;
        font-weight: 800;
    }
    </style>
    """, unsafe_allow_html=True)

# ── Database Logic (SQLite) ──────────────────────────────────────────────────
DB_NAME = "news_pipeline.db"

def get_connection():
    return sqlite3.connect(DB_NAME)

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS news (
        newsid INTEGER PRIMARY KEY AUTOINCREMENT,
        portalid TEXT, town TEXT, news TEXT, date TEXT
    )
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS kf_docmnt (
        kfid INTEGER PRIMARY KEY AUTOINCREMENT,
        portalid TEXT, town TEXT, news TEXT, date TEXT
    )
    """)
    # Add initial samples if empty
    cursor.execute("SELECT COUNT(*) FROM news")
    if cursor.fetchone()[0] == 0:
        samples = [
            ('PORTAL_01', 'Mumbai', 'Mumbai local train services disrupted due to heavy rainfall.', '2024-06-01'),
            ('PORTAL_02', 'Delhi', 'Delhi government announces new electric bus fleet.', '2024-06-02'),
            ('PORTAL_03', 'Kolkata', 'Kolkata hosts international film festival.', '2024-06-03'),
            ('PORTAL_01', 'Mumbai', 'Mumbai local train services disrupted due to heavy rainfall.', '2024-06-01'),
            ('PORTAL_04', 'Chennai', 'Chennai tech park expansion creates 10000 new jobs.', '2024-06-04'),
        ]
        cursor.executemany("INSERT INTO news (portalid, town, news, date) VALUES (?, ?, ?, ?)", samples)
    conn.commit()
    conn.close()

init_db()

# ── Sidebar / Controls ───────────────────────────────────────────────────────
with st.sidebar:
    st.title("Settings")
    if st.button("Reset Database", type="secondary"):
        conn = get_connection()
        conn.execute("DELETE FROM news WHERE newsid > 5")
        conn.execute("DELETE FROM kf_docmnt")
        conn.commit()
        conn.close()
        st.success("Database Reset!")

# ── Main UI ──────────────────────────────────────────────────────────────────
st.markdown('<div class="main-header">News Data Pipeline</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Python + MySQL (SQLite Fallback) • Automated Duplicate Detection System</div>', unsafe_allow_html=True)

col_ctrl1, col_ctrl2, col_ctrl3 = st.columns([1, 1, 4])

with col_ctrl1:
    if st.button("🚀 Scrape News", use_container_width=True, type="primary"):
        with st.spinner("Scraping..."):
            conn = get_connection()
            new_articles = [
                ('TOI_RSS', 'Bengaluru', f'New tech hub launched in Bengaluru at {datetime.now().strftime("%H:%M")}', '2024-06-08'),
                ('TOI_RSS', 'Hyderabad', 'Hyderabad startup ecosystem reaches new milestone.', '2024-06-09'),
                ('TOI_RSS', 'Mumbai', 'Mumbai local train services disrupted due to heavy rainfall.', '2024-06-01'),
            ]
            conn.executemany("INSERT INTO news (portalid, town, news, date) VALUES (?, ?, ?, ?)", new_articles)
            conn.commit()
            conn.close()
            st.toast("3 New articles scraped!")

with col_ctrl2:
    if st.button("⚙️ Run Pipeline", use_container_width=True, type="primary"):
        with st.spinner("Processing..."):
            conn = get_connection()
            news_df = pd.read_sql("SELECT * FROM news", conn)
            
            inserted = 0
            skipped = 0
            
            for _, row in news_df.iterrows():
                # Check for duplicates in kf_docmnt
                check = pd.read_sql(f"SELECT COUNT(*) as count FROM kf_docmnt WHERE news = ?", conn, params=(row['news'],))
                if check['count'][0] == 0:
                    conn.execute("INSERT INTO kf_docmnt (portalid, town, news, date) VALUES (?, ?, ?, ?)", 
                                (row['portalid'], row['town'], row['news'], row['date']))
                    inserted += 1
                else:
                    skipped += 1
            
            conn.commit()
            conn.close()
            st.toast(f"Pipeline Finished: {inserted} Inserted, {skipped} Skipped")

st.divider()

# ── Data Display ─────────────────────────────────────────────────────────────
conn = get_connection()
news_data = pd.read_sql("SELECT portalid as Portal, town as Town, news as Content, date as Date FROM news ORDER BY newsid DESC", conn)
kf_data = pd.read_sql("SELECT portalid as Portal, town as Town, news as Content, date as Date FROM kf_docmnt ORDER BY kfid DESC", conn)
conn.close()

col1, col2 = st.columns(2)

with col1:
    st.subheader("📥 Source News (Staging)")
    st.metric("Total Staged", len(news_data))
    st.dataframe(news_data, use_container_width=True, hide_index=True)

with col2:
    st.subheader("✅ Processed News (Unique)")
    st.metric("Total Unique", len(kf_data))
    st.dataframe(kf_data, use_container_width=True, hide_index=True)

# ── Footer ───────────────────────────────────────────────────────────────────
st.caption(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
