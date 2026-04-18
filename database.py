import sqlite3
import os
from datetime import datetime

DB_DIR = "database"
DB_PATH = os.path.join(DB_DIR, "usage.sqlite3")

class Database:
    def __init__(self):
        if not os.path.exists(DB_DIR):
            os.makedirs(DB_DIR)
        
        self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self._init_tables()

    def _init_tables(self):
        # Create usage_log table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS usage_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                download_bytes INTEGER,
                upload_bytes INTEGER,
                total_bytes INTEGER
            )
        ''')
        
        # Create daily_usage table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_usage (
                date DATE PRIMARY KEY,
                download INTEGER DEFAULT 0,
                upload INTEGER DEFAULT 0,
                total INTEGER DEFAULT 0
            )
        ''')
        
        # Create monthly_usage table
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS monthly_usage (
                month TEXT PRIMARY KEY, /* YYYY-MM format */
                download INTEGER DEFAULT 0,
                upload INTEGER DEFAULT 0,
                total INTEGER DEFAULT 0
            )
        ''')

        # Optional advanced per-application usage log (Phase 11)
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS app_usage_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                pid INTEGER,
                process_name TEXT,
                download_bytes INTEGER,
                upload_bytes INTEGER,
                total_bytes INTEGER
            )
        ''')
        
        self.conn.commit()

    def log_app_usage(self, app_rows):
        if not app_rows:
            return

        now = datetime.now().isoformat()
        values = []
        for row in app_rows:
            total_bytes = int(row.get("total_bytes", 0))
            if total_bytes <= 0:
                continue
            values.append((
                now,
                int(row.get("pid", -1)),
                row.get("process_name", "Unknown"),
                int(row.get("download_bytes", 0)),
                int(row.get("upload_bytes", 0)),
                total_bytes
            ))

        if not values:
            return

        self.cursor.executemany('''
            INSERT INTO app_usage_log (
                timestamp, pid, process_name, download_bytes, upload_bytes, total_bytes
            )
            VALUES (?, ?, ?, ?, ?, ?)
        ''', values)
        self.conn.commit()

    def log_usage(self, download_bytes, upload_bytes):
        total_bytes = download_bytes + upload_bytes
        now = datetime.now()
        current_date = now.date().isoformat()
        current_month = now.strftime("%Y-%m")
        
        # 1. Log precise event
        self.cursor.execute('''
            INSERT INTO usage_log (timestamp, download_bytes, upload_bytes, total_bytes)
            VALUES (?, ?, ?, ?)
        ''', (now.isoformat(), download_bytes, upload_bytes, total_bytes))
        
        # 2. Update daily total
        self.cursor.execute('''
            INSERT INTO daily_usage (date, download, upload, total)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(date) DO UPDATE SET 
                download = download + excluded.download,
                upload = upload + excluded.upload,
                total = total + excluded.total
        ''', (current_date, download_bytes, upload_bytes, total_bytes))
        
        # 3. Update monthly total
        self.cursor.execute('''
            INSERT INTO monthly_usage (month, download, upload, total)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(month) DO UPDATE SET 
                download = download + excluded.download,
                upload = upload + excluded.upload,
                total = total + excluded.total
        ''', (current_month, download_bytes, upload_bytes, total_bytes))
        
        self.conn.commit()

    def get_today_usage(self):
        current_date = datetime.now().date().isoformat()
        self.cursor.execute("SELECT download, upload, total FROM daily_usage WHERE date = ?", (current_date,))
        row = self.cursor.fetchone()
        if row:
            return {"download": row[0], "upload": row[1], "total": row[2]}
        return {"download": 0, "upload": 0, "total": 0}

    def get_current_month_usage(self):
        current_month = datetime.now().strftime("%Y-%m")
        self.cursor.execute("SELECT download, upload, total FROM monthly_usage WHERE month = ?", (current_month,))
        row = self.cursor.fetchone()
        if row:
            return {"download": row[0], "upload": row[1], "total": row[2]}
        return {"download": 0, "upload": 0, "total": 0}

    def get_top_apps(self, limit=5):
        self.cursor.execute('''
            SELECT
                process_name,
                pid,
                SUM(download_bytes) AS download_bytes,
                SUM(upload_bytes) AS upload_bytes,
                SUM(total_bytes) AS total_bytes
            FROM app_usage_log
            GROUP BY process_name, pid
            ORDER BY total_bytes DESC
            LIMIT ?
        ''', (max(0, int(limit)),))

        rows = self.cursor.fetchall()
        return [
            {
                "process_name": row[0],
                "pid": row[1],
                "download_bytes": row[2],
                "upload_bytes": row[3],
                "total_bytes": row[4],
            }
            for row in rows
        ]

    def close(self):
        self.conn.close()

if __name__ == "__main__":
    db = Database()
    db.log_usage(100, 50)
    print("Today's usage:", db.get_today_usage())
    print("This month's usage:", db.get_current_month_usage())
