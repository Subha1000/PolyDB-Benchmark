
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from project root
PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")

# PostgreSQL configuration
POSTGRES_CONFIG = {
    "host": "127.0.0.1",
    "port": 5432,
    "database": os.getenv("POSTGRES_DB"),
    "user": os.getenv("POSTGRES_USER"),
    "password": os.getenv("POSTGRES_PASSWORD"),
}

# MongoDB configuration
MONGO_CONFIG = {
    "host": "127.0.0.1",
    "port": 27017,
    "username": os.getenv("MONGO_ROOT_USERNAME"),
    "password": os.getenv("MONGO_ROOT_PASSWORD"),
    "authSource": "admin",
}

# CockroachDB configuration
COCKROACH_CONFIG = {
    "host": "127.0.0.1",
    "port": 26257,
    "database": "defaultdb",
    "user": "root",
    "sslmode": "disable",
}

# Validate required environment variables
required_variables = [
    "POSTGRES_USER",
    "POSTGRES_PASSWORD",
    "POSTGRES_DB",
    "MONGO_ROOT_USERNAME",
    "MONGO_ROOT_PASSWORD",
]

missing = [name for name in required_variables if not os.getenv(name)]

if missing:
    raise RuntimeError(
        f"Missing required environment variables: {', '.join(missing)}"
    )
