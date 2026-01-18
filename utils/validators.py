"""
Data Validators - Lọc null, 0, NaN, empty values
"""
import math
from typing import Any, Optional


def is_valid_value(value: Any) -> bool:
    """
    Kiểm tra value có hợp lệ không.
    Trả về False nếu:
    - None
    - NaN
    - 0
    - Empty string
    - 'NaN' string
    """
    if value is None:
        return False

    if isinstance(value, str):
        value = value.strip()
        if not value or value.upper() == 'NAN':
            return False
        try:
            value = float(value)
        except (ValueError, TypeError):
            return False

    if isinstance(value, (int, float)):
        if math.isnan(value) or math.isinf(value):
            return False
        if value == 0 or value == 0.0:
            return False

    return True


def clean_value(value: Any) -> Optional[float]:
    """
    Clean và convert value thành float.
    Trả về None nếu không hợp lệ.
    """
    if not is_valid_value(value):
        return None

    try:
        if isinstance(value, str):
            value = value.strip()
        return float(value)
    except (ValueError, TypeError):
        return None


def is_valid_country_code(code: str) -> bool:
    """Kiểm tra country code có hợp lệ không (không rỗng, không quá dài)"""
    if not code:
        return False
    code = str(code).strip()
    return 1 <= len(code) <= 10


def normalize_country_code(code: str) -> str:
    """Normalize country code về uppercase"""
    if not code:
        return ''
    return str(code).upper().strip()
