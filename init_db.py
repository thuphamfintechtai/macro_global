#!/usr/bin/env python3
"""
Initialize Database
===================
Tạo database và tables nếu chưa tồn tại.

Usage:
    python init_db.py
"""

import sys
from db.postgres import initialize_database


def main():
    """Initialize database"""
    print("=" * 60)
    print("Initializing Database")
    print("=" * 60)

    try:
        initialize_database()
        print("\n✓ Database initialized successfully!")
        print("\nBạn có thể chạy:")
        print("  - python test_connection.py      # Test connection")
        print("  - python providers/ecb.py        # Chạy ECB provider")
        print("  - python providers/imf.py        # Chạy IMF provider")
    except Exception as e:
        print(f"\n✗ Failed to initialize database: {e}")
        print("\nKiểm tra:")
        print("  1. PostgreSQL đã chạy chưa: pg_isready")
        print("  2. Thông tin trong file .env có đúng không")
        print("  3. User có quyền tạo database không")
        sys.exit(1)

    print("=" * 60)


if __name__ == '__main__':
    main()
