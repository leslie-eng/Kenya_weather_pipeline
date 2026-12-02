
"""Test connectivity to the Aiven PostgreSQL database."""

import sys
from contextlib import closing

from load import get_connection
from config import DB_CONFIG

def main():
    try:
        with closing(get_connection()) as connection:
            with connection.cursor() as cursor:
                cursor.execute("""
                    SELECT
                        current_database(),
                        current_user,
                        version()
                """)

                database, user, version = cursor.fetchone()

        print("Database connection successful!")
        print(f"Database: {database}")
        print(f"User: {user}")
        print(f"PostgreSQL version: {version.splitlines()[0]}")

    except Exception as error:
        print("Database connection failed!")
        print(f"Error: {type(error).__name__}: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
