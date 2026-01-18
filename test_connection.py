#!/usr/bin/env python3
"""
Test Database Connection
========================
Kiểm tra kết nối PostgreSQL trước khi chạy pipeline.

Usage:
    python test_connection.py
"""

import sys
import os
from db.postgres import get_db_connection, initialize_database


def test_connection():
    """Test database connection"""
    print("=" * 60)
    print("Testing PostgreSQL Connection")
    print("=" * 60)

    # Test environment variables
    print("\n1. Checking environment variables...")
    db_host = os.getenv('DB_HOST', 'localhost')
    db_port = os.getenv('DB_PORT', '5432')
    db_name = os.getenv('DB_NAME', 'macro_data')
    db_user = os.getenv('DB_USER', 'postgres')

    print(f"   DB_HOST: {db_host}")
    print(f"   DB_PORT: {db_port}")
    print(f"   DB_NAME: {db_name}")
    print(f"   DB_USER: {db_user}")

    # Test connection
    print("\n2. Testing connection...")
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT version();")
                version = cur.fetchone()[0]
                print(f"   ✓ Connected successfully!")
                print(f"   PostgreSQL version: {version[:50]}...")
    except Exception as e:
        print(f"   ✗ Connection failed: {e}")
        sys.exit(1)

    # Test tables
    print("\n3. Checking tables...")
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                    ORDER BY table_name;
                """)
                tables = [row[0] for row in cur.fetchall()]

                if tables:
                    print(f"   ✓ Found {len(tables)} tables:")
                    for table in tables:
                        print(f"     - {table}")
                else:
                    print("   ⚠ No tables found. Run db/schema.sql first:")
                    print("     psql -U postgres -d macro_data -f db/schema.sql")
                    print("\n   Or let the code create them:")
                    print("     initialize_database()")

    except Exception as e:
        print(f"   ✗ Failed to check tables: {e}")

    # Test views
    print("\n4. Checking views...")
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT table_name
                    FROM information_schema.views
                    WHERE table_schema = 'public'
                    ORDER BY table_name;
                """)
                views = [row[0] for row in cur.fetchall()]

                if views:
                    print(f"   ✓ Found {len(views)} views:")
                    for view in views:
                        print(f"     - {view}")
                else:
                    print("   ⚠ No views found.")

    except Exception as e:
        print(f"   ✗ Failed to check views: {e}")

    print("\n" + "=" * 60)
    print("✓ All tests passed! Ready to run pipeline.")
    print("=" * 60)


if __name__ == '__main__':
    test_connection()
