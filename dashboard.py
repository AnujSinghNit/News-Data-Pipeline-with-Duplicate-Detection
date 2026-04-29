import os
import sqlite3
import pandas as pd
from flask import Flask, render_template_string, jsonify, request
import subprocess
import threading
from datetime import datetime

# ── Configuration ────────────────────────────────────────────────────────────
# We use SQLite as a portable alternative to MySQL for the dashboard demo
DB_NAME = "news_pipeline.db"

app = Flask(__name__)

# ── Database Initialization (SQLite) ─────────────────────────────────────────
def init_sqlite():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Create tables matching the MySQL schema
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS news (
        newsid INTEGER PRIMARY KEY AUTOINCREMENT,
        portalid TEXT NOT NULL,
        town TEXT NOT NULL,
        news TEXT NOT NULL,
        date TEXT NOT NULL
    )
    """)
    
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS kf_docmnt (
        kfid INTEGER PRIMARY KEY AUTOINCREMENT,
        portalid TEXT NOT NULL,
        town TEXT NOT NULL,
        news TEXT NOT NULL,
        date TEXT NOT NULL
    )
    """)
    
    # Insert sample data if news is empty
    cursor.execute("SELECT COUNT(*) FROM news")
    if cursor.fetchone()[0] == 0:
        samples = [
            ('PORTAL_01', 'Mumbai', 'Mumbai local train services disrupted due to heavy rainfall.', '2024-06-01'),
            ('PORTAL_02', 'Delhi', 'Delhi government announces new electric bus fleet.', '2024-06-02'),
            ('PORTAL_03', 'Kolkata', 'Kolkata hosts international film festival.', '2024-06-03'),
            ('PORTAL_01', 'Mumbai', 'Mumbai local train services disrupted due to heavy rainfall.', '2024-06-01'), # Duplicate
            ('PORTAL_04', 'Chennai', 'Chennai tech park expansion creates 10000 new jobs.', '2024-06-04'),
        ]
        cursor.executemany("INSERT INTO news (portalid, town, news, date) VALUES (?, ?, ?, ?)", samples)
        conn.commit()
    conn.close()

init_sqlite()

# ── Routes ───────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route("/api/data")
def get_data():
    conn = sqlite3.connect(DB_NAME)
    news_df = pd.read_sql_query("SELECT * FROM news ORDER BY newsid DESC", conn)
    kf_df = pd.read_sql_query("SELECT * FROM kf_docmnt ORDER BY kfid DESC", conn)
    conn.close()
    
    return jsonify({
        "news": news_df.to_dict(orient="records"),
        "kf_docmnt": kf_df.to_dict(orient="records")
    })

@app.route("/api/run_pipeline", methods=["POST"])
def run_pipeline():
    # Simulate pipeline logic using SQLite
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    cursor.execute("SELECT portalid, town, news, date FROM news")
    rows = cursor.fetchall()
    
    inserted = 0
    skipped = 0
    
    for portalid, town, news_text, date in rows:
        cursor.execute("SELECT COUNT(*) FROM kf_docmnt WHERE news = ?", (news_text,))
        if cursor.fetchone()[0] == 0:
            cursor.execute("INSERT INTO kf_docmnt (portalid, town, news, date) VALUES (?, ?, ?, ?)",
                           (portalid, town, news_text, date))
            inserted += 1
        else:
            skipped += 1
            
    conn.commit()
    conn.close()
    
    return jsonify({
        "status": "success",
        "inserted": inserted,
        "skipped": skipped
    })

@app.route("/api/run_scraper", methods=["POST"])
def run_scraper():
    # Simulate scraper logic (fetching from the scraper.py's SIMULATED_NEWS logic)
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # We'll add 3 new simulated articles
    new_articles = [
        ('TOI_RSS', 'Bengaluru', f'New tech hub launched in Bengaluru at {datetime.now().strftime("%H:%M")}', '2024-06-08'),
        ('TOI_RSS', 'Hyderabad', 'Hyderabad startup ecosystem reaches new milestone.', '2024-06-09'),
        ('TOI_RSS', 'Mumbai', 'Mumbai local train services disrupted due to heavy rainfall.', '2024-06-01'), # Intentional Duplicate
    ]
    
    cursor.executemany("INSERT INTO news (portalid, town, news, date) VALUES (?, ?, ?, ?)", new_articles)
    conn.commit()
    conn.close()
    
    return jsonify({
        "status": "success",
        "count": len(new_articles)
    })

@app.route("/api/clear", methods=["POST"])
def clear_data():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM kf_docmnt")
    cursor.execute("DELETE FROM news WHERE newsid > 9") # Keep some samples
    conn.commit()
    conn.close()
    return jsonify({"status": "success"})

# ── HTML Template ────────────────────────────────────────────────────────────

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>News Data Pipeline Dashboard</title>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;600;800&family=JetBrains+Mono:wght@500&family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg: #f0f4f8; /* Very Light Blue/Gray */
            --panel: #ffffff; /* White Panels */
            --panel-border: #d1d5db;
            --accent: #2563eb; /* Strong Blue */
            --accent-hover: #1d4ed8;
            --text: #1e293b; /* Dark Navy Text */
            --text-dim: #64748b;
            --success: #059669;
            --warning: #d97706;
            --font-main: 'Outfit', 'Inter', sans-serif;
        }

        body {
            font-family: var(--font-main);
            background: var(--bg);
            color: var(--text);
            margin: 0;
            padding: 1.5rem;
            display: flex;
            flex-direction: column;
            align-items: center;
            min-height: 100vh;
            overflow-x: hidden;
        }

        .container {
            width: 100%;
            max-width: 1400px;
            animation: fadeIn 0.6s ease-out;
        }

        @keyframes fadeIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }

        header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 2rem;
            padding-bottom: 1.5rem;
            border-bottom: 2px solid #e2e8f0;
        }

        h1 { 
            margin: 0; 
            font-size: 32px; 
            font-weight: 800;
            letter-spacing: -0.025em;
            color: var(--accent);
        }
        
        .subtitle { color: var(--text-dim); font-size: 14px; margin-top: 4px; font-weight: 500; }

        .controls {
            display: flex;
            gap: 12px;
        }

        .btn {
            background: #ffffff;
            color: var(--text);
            border: 1px solid #cbd5e1;
            padding: 10px 24px;
            border-radius: 12px;
            cursor: pointer;
            font-weight: 700;
            font-size: 14px;
            transition: all 0.2s cubic-bezier(0.4, 0, 0.2, 1);
            display: flex;
            align-items: center;
            gap: 8px;
            box-shadow: 0 1px 2px rgba(0,0,0,0.05);
        }

        .btn:hover { 
            background: #f8fafc; 
            border-color: var(--accent);
            color: var(--accent);
            transform: translateY(-1px); 
            box-shadow: 0 4px 12px rgba(37, 99, 235, 0.1);
        }

        .btn.primary { 
            background: var(--accent); 
            color: white; 
            border: none;
        }

        .btn.primary:hover { 
            background: var(--accent-hover); 
            box-shadow: 0 10px 15px -3px rgba(37, 99, 235, 0.3);
            color: white;
        }

        .dashboard-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 24px;
        }

        .panel {
            background: var(--panel);
            border: 1px solid #e2e8f0;
            border-radius: 20px;
            padding: 24px;
            box-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.05);
            display: flex;
            flex-direction: column;
            height: calc(100vh - 200px);
            min-height: 500px;
        }

        .panel-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 20px;
        }

        .panel-title { 
            font-size: 20px; 
            font-weight: 800; 
            color: var(--text);
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .badge {
            background: #eff6ff;
            color: var(--accent);
            padding: 6px 14px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 800;
            border: 1px solid #dbeafe;
        }

        .table-container {
            flex: 1;
            overflow-y: auto;
            border-radius: 14px;
            background: #fcfdfe;
            border: 1px solid #f1f5f9;
        }

        table {
            width: 100%;
            border-collapse: separate;
            border-spacing: 0;
            font-size: 14px;
        }

        th {
            text-align: left;
            padding: 16px;
            background: #f8fafc;
            position: sticky;
            top: 0;
            z-index: 10;
            color: var(--text-dim);
            font-weight: 700;
            text-transform: uppercase;
            font-size: 12px;
            letter-spacing: 0.05em;
            border-bottom: 1px solid #e2e8f0;
        }

        td {
            padding: 18px 16px;
            border-bottom: 1px solid #f1f5f9;
            vertical-align: top;
            transition: background 0.2s;
        }

        tr:hover td { background: #f1f5f9; }

        .news-text {
            color: var(--text);
            line-height: 1.6;
            display: -webkit-box;
            -webkit-line-clamp: 3;
            -webkit-box-orient: vertical;
            overflow: hidden;
            font-weight: 500;
        }

        .town-tag {
            background: #eff6ff;
            padding: 4px 10px;
            border-radius: 6px;
            font-size: 11px;
            font-weight: 800;
            color: var(--accent);
            border: 1px solid #dbeafe;
            white-space: nowrap;
        }

        .portal-code {
            font-family: 'JetBrains Mono', monospace;
            color: #64748b;
            font-weight: 600;
            font-size: 12px;
            background: #f1f5f9;
            padding: 2px 6px;
            border-radius: 4px;
        }

        /* Scrollbar styling */
        ::-webkit-scrollbar { width: 6px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 10px; }
        ::-webkit-scrollbar-thumb:hover { background: #94a3b8; }

        .empty {
            display: flex;
            flex-direction: column;
            align-items: center;
            justify-content: center;
            height: 100%;
            color: var(--text-dim);
            gap: 12px;
        }

        .loading-overlay {
            position: fixed;
            top: 0; left: 0; right: 0; bottom: 0;
            background: rgba(255, 255, 255, 0.8);
            display: none;
            justify-content: center;
            align-items: center;
            z-index: 1000;
            backdrop-filter: blur(8px);
        }

        .spinner {
            width: 50px;
            height: 50px;
            border: 5px solid #eff6ff;
            border-top: 5px solid var(--accent);
            border-radius: 50%;
            animation: spin 0.8s cubic-bezier(0.4, 0, 0.2, 1) infinite;
        }

        @keyframes spin { to { transform: rotate(360deg); } }

        .toast {
            position: fixed;
            bottom: 40px;
            left: 50%;
            transform: translateX(-50%);
            background: var(--text);
            color: white;
            padding: 16px 32px;
            border-radius: 14px;
            display: none;
            box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.15);
            z-index: 2000;
            font-weight: 700;
            animation: slideUp 0.3s ease-out;
        }
    </style>
</head>
<body>
    <div class="loading-overlay" id="loader">
        <div class="spinner"></div>
    </div>
    <div class="toast" id="toast">Pipeline completed successfully!</div>

    <div class="container">
        <header>
            <div>
                <h1>News Data Pipeline Dashboard</h1>
                <div class="subtitle">Python + SQLite (MySQL Fallback) • Duplicate Detection System</div>
            </div>
            <div class="controls">
                <button class="btn" onclick="clearData()">Clear Data</button>
                <button class="btn primary" onclick="runScraper()">Scrape News</button>
                <button class="btn primary" onclick="runPipeline()">Run Pipeline</button>
            </div>
        </header>

        <div class="dashboard-grid">
            <div class="panel">
                <div class="panel-header">
                    <span class="panel-title">Source News (Staging)</span>
                    <span class="badge" id="news-count">0 articles</span>
                </div>
                <div class="table-container">
                    <table id="news-table">
                        <thead>
                            <tr>
                                <th style="width: 100px;">Portal</th>
                                <th style="width: 100px;">Town</th>
                                <th>News Content</th>
                            </tr>
                        </thead>
                        <tbody></tbody>
                    </table>
                </div>
            </div>

            <div class="panel">
                <div class="panel-header">
                    <span class="panel-title">Processed News (Unique)</span>
                    <span class="badge" id="kf-count">0 articles</span>
                </div>
                <div class="table-container">
                    <table id="kf-table">
                        <thead>
                            <tr>
                                <th style="width: 100px;">ID</th>
                                <th style="width: 100px;">Town</th>
                                <th>News Content</th>
                            </tr>
                        </thead>
                        <tbody></tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>

    <script>
        async function loadData() {
            const res = await fetch('/api/data');
            const data = await res.json();
            
            updateTable('news-table', data.news, 'newsid');
            updateTable('kf-table', data.kf_docmnt, 'kfid');
            
            document.getElementById('news-count').innerText = `${data.news.length} articles`;
            document.getElementById('kf-count').innerText = `${data.kf_docmnt.length} articles`;
        }

        function updateTable(id, rows, idKey) {
            const tbody = document.querySelector(`#${id} tbody`);
            tbody.innerHTML = rows.length ? '' : '<tr><td colspan="3"><div class="empty">No data available</div></td></tr>';
            
            rows.forEach(row => {
                const tr = document.createElement('tr');
                tr.innerHTML = `
                    <td><span class="portal-code">${row.portalid}</span></td>
                    <td><span class="town-tag">${row.town}</span></td>
                    <td><div class="news-text">${row.news}</div></td>
                `;
                tbody.appendChild(tr);
            });
        }

        async function runScraper() {
            document.getElementById('loader').style.display = 'flex';
            try {
                const res = await fetch('/api/run_scraper', { method: 'POST' });
                const result = await res.json();
                showToast(`Scraper: ${result.count} new articles added.`);
                await loadData();
            } catch (e) {
                alert('Error running scraper');
            } finally {
                document.getElementById('loader').style.display = 'none';
            }
        }

        async function runPipeline() {
            document.getElementById('loader').style.display = 'flex';
            try {
                const res = await fetch('/api/run_pipeline', { method: 'POST' });
                const result = await res.json();
                showToast(`Pipeline: ${result.inserted} inserted, ${result.skipped} skipped.`);
                await loadData();
            } catch (e) {
                alert('Error running pipeline');
            } finally {
                document.getElementById('loader').style.display = 'none';
            }
        }

        async function clearData() {
            if(!confirm('Clear processed news?')) return;
            await fetch('/api/clear', { method: 'POST' });
            await loadData();
        }

        function showToast(msg) {
            const t = document.getElementById('toast');
            t.innerText = msg;
            t.style.display = 'block';
            setTimeout(() => t.style.display = 'none', 3000);
        }

        loadData();
        // Auto refresh
        setInterval(loadData, 5000);
    </script>
</body>
</html>
"""

if __name__ == "__main__":
    app.run(port=3000, debug=True)
