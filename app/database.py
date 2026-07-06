import sqlite3
import os
import json
from datetime import datetime

DB_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database')
DB_PATH = os.path.join(DB_DIR, 'history.db')

def init_db():
    if not os.path.exists(DB_DIR):
        os.makedirs(DB_DIR)
        
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create tor_history table with all fields
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS tor_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        project_name TEXT NOT NULL,
        background TEXT,
        objectives TEXT,
        scope TEXT,
        budget REAL,
        deliverables TEXT,
        expected_outcomes TEXT,
        timeline TEXT,
        has_server BOOLEAN,
        server_details TEXT,
        status TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP,
        tor_content TEXT
    )
    ''')
    
    conn.commit()
    conn.close()
    
    # Upgrade existing DB schema if needed
    upgrade_db_schema()

def upgrade_db_schema():
    """Safely adds new columns to existing database without data loss."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Get existing columns
    cursor.execute("PRAGMA table_info(tor_history)")
    existing_cols = {row[1] for row in cursor.fetchall()}
    
    new_columns = {
        "background": "TEXT",
        "expected_outcomes": "TEXT",
        "updated_at": "TIMESTAMP",
    }
    
    for col_name, col_type in new_columns.items():
        if col_name not in existing_cols:
            cursor.execute(f"ALTER TABLE tor_history ADD COLUMN {col_name} {col_type}")
    
    conn.commit()
    conn.close()

def save_tor_request(data: dict) -> int:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    server_details = json.dumps(data.get('server_details', {}), ensure_ascii=False) if data.get('has_server') else None
    
    cursor.execute('''
    INSERT INTO tor_history (
        project_name, background, objectives, scope, budget, deliverables,
        expected_outcomes, timeline, has_server, server_details, status, updated_at
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        data['project_name'],
        data.get('background', ''),
        data.get('objectives', ''),
        data.get('scope', ''),
        data['budget'],
        data.get('deliverables', ''),
        data.get('expected_outcomes', ''),
        data.get('timeline', ''),
        data['has_server'],
        server_details,
        data['status'],
        datetime.now().isoformat()
    ))
    
    tor_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return tor_id

def get_all_tor_history():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM tor_history ORDER BY created_at DESC')
    rows = cursor.fetchall()
    
    conn.close()
    return [dict(row) for row in rows]

def get_tor_by_id(tor_id: int) -> dict | None:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM tor_history WHERE id = ?', (tor_id,))
    row = cursor.fetchone()
    
    conn.close()
    return dict(row) if row else None

def update_tor_status(tor_id: int, status: str, tor_content: str = None):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    now = datetime.now().isoformat()
    if tor_content:
        cursor.execute(
            'UPDATE tor_history SET status = ?, tor_content = ?, updated_at = ? WHERE id = ?',
            (status, tor_content, now, tor_id)
        )
    else:
        cursor.execute(
            'UPDATE tor_history SET status = ?, updated_at = ? WHERE id = ?',
            (status, now, tor_id)
        )
        
    conn.commit()
    conn.close()

def update_tor_request(tor_id: int, data: dict):
    """Update all editable fields of a TOR record."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    server_details = json.dumps(data.get('server_details', {}), ensure_ascii=False) if data.get('has_server') else None
    now = datetime.now().isoformat()
    
    cursor.execute('''
    UPDATE tor_history SET
        project_name = ?,
        background = ?,
        objectives = ?,
        scope = ?,
        budget = ?,
        deliverables = ?,
        expected_outcomes = ?,
        timeline = ?,
        has_server = ?,
        server_details = ?,
        status = ?,
        updated_at = ?,
        tor_content = NULL
    WHERE id = ?
    ''', (
        data['project_name'],
        data.get('background', ''),
        data.get('objectives', ''),
        data.get('scope', ''),
        data['budget'],
        data.get('deliverables', ''),
        data.get('expected_outcomes', ''),
        data.get('timeline', ''),
        data['has_server'],
        server_details,
        data['status'],
        now,
        tor_id
    ))
    
    conn.commit()
    conn.close()

def delete_tor(tor_id: int):
    """Permanently delete a TOR record from the database."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM tor_history WHERE id = ?', (tor_id,))
    conn.commit()
    conn.close()
