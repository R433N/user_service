#!/usr/bin/env python3
"""
Local debugging script for the user service.
Run this instead of the Docker container for local debugging.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add the src directory to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

# Load environment variables from debug.env...


load_dotenv("debug.env")

# Set up database connection for local debugging
os.environ["DATABASE_HOST"] = "localhost"  # Connect to Docker database
os.environ["DATABASE_USER"] = os.getenv("POSTGRES_USER", "postgres")
os.environ["DATABASE_PASSWORD"] = os.getenv("POSTGRES_PASSWORD", "password")
os.environ["DATABASE_NAME"] = "postgres"

# Set environment variables for Alembic migrations
os.environ["POSTGRES_HOST"] = "localhost"
os.environ["POSTGRES_USER"] = os.getenv("POSTGRES_USER", "postgres")
os.environ["POSTGRES_PASSWORD"] = os.getenv("POSTGRES_PASSWORD", "password")

if __name__ == "__main__":
    import uvicorn
    import subprocess

    print("Starting user service in debug mode...")
    print("Database: localhost:5432 (Docker container)")
    print("Admin UI: http://localhost:8000/admin")
    print("API: http://localhost:8000")

    # Run database migrations
    print("\nRunning database migrations...")
    try:
        result = subprocess.run(
            ["alembic", "upgrade", "head"], capture_output=True, text=True, check=True
        )
        print("Database migrations completed successfully")
    except subprocess.CalledProcessError as e:
        print(f"Migration failed: {e}")
        print(f"Error output: {e.stderr}")
        print("Make sure the database is running: docker-compose up db")
        exit(1)
    except FileNotFoundError:
        print(
            "Alembic not found. Make sure you're in the project directory and have installed dependencies."
        )
        exit(1)

    print("\n Starting FastAPI server...")
    uvicorn.run(
        "user_service.api:app",  # Import string instead of app object
        host="127.0.0.1",
        port=8000,
        reload=True,  # Auto-reload on code changes
        log_level="debug",
    )
