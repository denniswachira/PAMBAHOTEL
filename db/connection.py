import pymysql 
from configs.config import Config
from pymysql.cursors import DictCursor # Required to get results as dictionaries
from pymysql import Error as PyMySQLError
import sys

cfg = Config()

def get_conn():
    """
    Creates a new database connection using PyMySQL.
    Raises an exception if the connection fails.
    """
    cfg = Config()
    try:
        # PyMySQL connect method
        conn = pymysql.connect(
            host=cfg.MYSQL_HOST,
            port=cfg.MYSQL_PORT,
            user=cfg.MYSQL_USER,
            password=cfg.MYSQL_PASSWORD,
            database=cfg.MYSQL_DB,
            # CRITICAL: Ensures results are returned as dictionaries, making them easy to use in Python
            cursorclass=DictCursor, 
            autocommit=True
        )
        return conn
    except PyMySQLError as err:
        # CRITICAL: Print the error to the console and raise an exception.
        print(f"✗ CRITICAL ERROR: PyMySQL connection failed.")
        print(f"   Specific error: {err}")
        # Use sys.exit(1) to stop the process immediately if the connection fails on launch
        sys.exit(1)
    except Exception as e:
        print(f"✗ CRITICAL ERROR: Unknown connection error: {e}")
        # Use sys.exit(1) to stop the process immediately
        sys.exit(1)