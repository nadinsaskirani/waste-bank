import os
import mysql.connector
from flask import g


def get_db():
    if 'db' not in g:
        g.db = mysql.connector.connect(
            host=os.getenv('DB_HOST', '127.0.0.1'),
            port=int(os.getenv('DB_PORT', '3306')),
            user=os.getenv('DB_USER'),
            password=os.getenv('DB_PASSWORD'),
            database=os.getenv('DB_NAME'),
            charset='utf8mb4',
            autocommit=False,
            connection_timeout=5,
        )
    return g.db


def close_db(exc=None):
    conn = g.pop('db', None)
    if conn is not None:
        conn.close()   # closed without commit = automatic rollback


def query(sql, params=None, one=False):
    cur = get_db().cursor(dictionary=True)
    try:
        cur.execute(sql, params or ())
        rows = cur.fetchall()
    finally:
        cur.close()
    if one:
        return rows[0] if rows else None
    return rows


def execute(sql, params=None):
    """INSERT/UPDATE/DELETE. Returns (lastrowid, rowcount). Remember to call commit()."""
    cur = get_db().cursor()
    try:
        cur.execute(sql, params or ())
        return cur.lastrowid, cur.rowcount
    finally:
        cur.close()


def commit():
    get_db().commit()