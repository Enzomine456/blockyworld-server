import sqlite3
import threading

_lock = threading.Lock()
conn = sqlite3.connect("blocks.db", check_same_thread=False)
cursor = conn.cursor()

def init_db():
    with _lock:
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS blocks (
                x INTEGER,
                y INTEGER,
                z INTEGER,
                block_type TEXT,
                PRIMARY KEY (x, y, z)
            )
        ''')
        conn.commit()

def save_block(position, block_type):
    x, y, z = map(int, position)
    with _lock:
        cursor.execute('REPLACE INTO blocks (x, y, z, block_type) VALUES (?, ?, ?, ?)', (x, y, z, block_type))
        conn.commit()

def delete_block(position):
    x, y, z = map(int, position)
    with _lock:
        cursor.execute('DELETE FROM blocks WHERE x=? AND y=? AND z=?', (x, y, z))
        conn.commit()

def load_blocks():
    with _lock:
        cursor.execute('SELECT x, y, z, block_type FROM blocks')
        return cursor.fetchall()
