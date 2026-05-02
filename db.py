# ============================================
# db.py — DATABASE CONNECTION
# Member 2 (Database) owns this file
# Everyone imports get_db_connection() from here
# NEVER create a separate DB connection anywhere else
# ============================================

import mysql.connector
from mysql.connector import Error

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "SuyashAdmin",
    "database": "surplus_db"
}

def get_db_connection():
    """
    Returns a MySQL connection object.
    Always close the connection after use.
    Usage:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        ...
        conn.close()
    """
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except Error as e:
        print(f"[DB ERROR] Could not connect: {e}")
        return None
