import mysql.connector
from config.settings import DB_CONFIG


def get_connection():
    """Ket noi MySQL."""
    return mysql.connector.connect(**DB_CONFIG)


def fetch_all(query, params=None):
    """Lay nhieu ban ghi."""
    connection = get_connection()

    try:
        cursor = connection.cursor(dictionary=True)

        try:
            cursor.execute(query, params or ())
            return cursor.fetchall()
        finally:
            cursor.close()

    finally:
        connection.close()


def fetch_one(query, params=None):
    """Lay mot ban ghi."""
    connection = get_connection()

    try:
        cursor = connection.cursor(dictionary=True)

        try:
            cursor.execute(query, params or ())
            return cursor.fetchone()
        finally:
            cursor.close()

    finally:
        connection.close()


def execute_query(query, params=None):
    """Them, sua, xoa du lieu."""
    connection = get_connection()

    try:
        cursor = connection.cursor()

        try:
            cursor.execute(query, params or ())
            affected_rows = cursor.rowcount
            connection.commit()

            return affected_rows

        except Exception:
            connection.rollback()
            raise

        finally:
            cursor.close()

    finally:
        connection.close()