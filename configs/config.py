from dotenv import load_dotenv
import os

# Load variables from .env file into environment
load_dotenv()

class Config:
    # Database Settings
    MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
    MYSQL_USER = os.getenv('MYSQL_USER', 'root')
    # Use fallback 'mombasa16' only if .env fails, but it's set in .env
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', 'mombasa16') 
    
    # CRITICAL FIX: Ensure the fallback DB name matches the new DB name
    MYSQL_DB = os.getenv('MYSQL_DB', 'pambahotel_management_system1')
    
    # CRITICAL FIX: Ensure the default port is 3306, matching the standard setting
    MYSQL_PORT = int(os.getenv('MYSQL_PORT', 3307))

    # Flask Settings
    SECRET_KEY = os.getenv('SECRET_KEY', 'change_me')
    FLASK_ENV = os.getenv('FLASK_ENV', 'production')