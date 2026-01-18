"""
Time Utilities - Parse period, filter >= 2025
"""
import re
from datetime import datetime, date
from typing import Optional, Tuple


MIN_YEAR = 2025


def parse_period(period: str) -> Optional[date]:
    """
    Parse period string thành date object.
    Support formats:
    - 2025-01-15
    - 2025-01
    - 2025-Q1
    - 2025
    - 2025-W01
    """
    if not period:
        return None

    period = str(period).strip()

    # ISO date: 2025-01-15
    try:
        return datetime.strptime(period, '%Y-%m-%d').date()
    except ValueError:
        pass

    # Year-month: 2025-01
    try:
        return datetime.strptime(period, '%Y-%m').date()
    except ValueError:
        pass

    # Quarter: 2025-Q1
    match = re.match(r'^(\d{4})-Q([1-4])$', period)
    if match:
        year = int(match.group(1))
        quarter = int(match.group(2))
        month = (quarter - 1) * 3 + 1
        return date(year, month, 1)

    # Year only: 2025
    match = re.match(r'^(\d{4})$', period)
    if match:
        year = int(match.group(1))
        return date(year, 1, 1)

    # Week: 2025-W01
    match = re.match(r'^(\d{4})-W(\d{2})$', period)
    if match:
        year = int(match.group(1))
        return date(year, 1, 1)

    return None


def is_period_valid(period: str) -> bool:
    """
    Kiểm tra period có >= 2025 không.
    """
    period_date = parse_period(period)
    if not period_date:
        return False
    return period_date.year >= MIN_YEAR


def extract_year_from_period(period: str) -> Optional[int]:
    """Extract year từ period string"""
    if not period:
        return None

    period = str(period).strip()

    # Try to extract year from format YYYY-...
    match = re.match(r'^(\d{4})', period)
    if match:
        return int(match.group(1))

    return None


def filter_observations_by_date(observations: list, period_key: str = 'period') -> list:
    """
    Lọc observations để chỉ giữ period >= 2025.
    observations: list of dict with 'period' key
    """
    filtered = []
    for obs in observations:
        period = obs.get(period_key)
        if period and is_period_valid(period):
            filtered.append(obs)
    return filtered
