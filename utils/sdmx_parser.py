"""
SDMX Parser - Parse series_code → dimensions
"""
import re
from typing import Dict, Optional, Tuple


# Target countries/regions
TARGET_COUNTRIES = {
    'US': ['US', 'USA', 'UNITED STATES', 'UNITED STATES OF AMERICA', 'U.S.'],
    'CN': ['CN', 'CHN', 'CHINA', "PEOPLE'S REPUBLIC OF CHINA", 'PRC'],
    'EU': ['EU', 'EU27', 'EU28', 'EA', 'EA19', 'EA20', 'EURO AREA', 'EUROPEAN UNION', 'EUROZONE'],
    'EUROPE': [
        'AT', 'BE', 'BG', 'HR', 'CY', 'CZ', 'DK', 'EE', 'FI', 'FR', 'DE', 'GR',
        'HU', 'IE', 'IT', 'LV', 'LT', 'LU', 'MT', 'NL', 'PL', 'PT', 'RO', 'SK',
        'SI', 'ES', 'SE', 'GB', 'UK', 'NO', 'CH', 'IS', 'LI', 'MC', 'AD', 'SM',
        'VA', 'ME', 'MK', 'AL', 'RS', 'BA', 'XK', 'MD', 'UA', 'BY', 'RU', 'AUSTRIA',
        'BELGIUM', 'BULGARIA', 'CROATIA', 'CYPRUS', 'CZECH REPUBLIC', 'DENMARK',
        'ESTONIA', 'FINLAND', 'FRANCE', 'GERMANY', 'GREECE', 'HUNGARY', 'IRELAND',
        'ITALY', 'LATVIA', 'LITHUANIA', 'LUXEMBOURG', 'MALTA', 'NETHERLANDS',
        'POLAND', 'PORTUGAL', 'ROMANIA', 'SLOVAKIA', 'SLOVENIA', 'SPAIN', 'SWEDEN',
        'UNITED KINGDOM', 'NORWAY', 'SWITZERLAND', 'ICELAND'
    ]
}


def parse_sdmx_series_code(series_code: str, separator: str = '.') -> Dict[str, str]:
    """
    Parse SDMX series code thành dimensions.
    Example: EXR.D.USD.EUR.SP00.A → {freq: 'D', currency1: 'USD', currency2: 'EUR', ...}
    """
    if not series_code:
        return {}

    parts = series_code.split(separator)
    dimensions = {}

    for i, part in enumerate(parts):
        dimensions[f'dim_{i}'] = part

    return dimensions


def extract_country_from_dimensions(dimensions: Dict[str, str]) -> Tuple[Optional[str], Optional[str]]:
    """
    Extract country code và country name từ dimensions.
    Returns: (country_code, country_name) hoặc (None, None)
    """
    # Common dimension names for geography
    geo_keys = ['country', 'geo', 'area', 'region', 'location', 'ref_area', 'reference_area']

    for key, value in dimensions.items():
        key_lower = key.lower()

        # Check if this is a geo dimension
        if any(geo_key in key_lower for geo_key in geo_keys):
            value_upper = str(value).upper().strip()

            # Check US
            if value_upper in TARGET_COUNTRIES['US']:
                return 'US', 'United States'

            # Check China
            if value_upper in TARGET_COUNTRIES['CN']:
                return 'CN', 'China'

            # Check EU aggregates (priority)
            if value_upper in ['EU', 'EU27', 'EU28']:
                return 'EU', 'European Union'
            if value_upper in ['EA', 'EA19', 'EA20', 'EURO AREA', 'EUROZONE']:
                return 'EA', 'Euro Area'

            # Check individual European countries
            europe_map = {
                'AT': 'Austria', 'BE': 'Belgium', 'BG': 'Bulgaria', 'HR': 'Croatia',
                'CY': 'Cyprus', 'CZ': 'Czech Republic', 'DK': 'Denmark', 'EE': 'Estonia',
                'FI': 'Finland', 'FR': 'France', 'DE': 'Germany', 'GR': 'Greece',
                'HU': 'Hungary', 'IE': 'Ireland', 'IT': 'Italy', 'LV': 'Latvia',
                'LT': 'Lithuania', 'LU': 'Luxembourg', 'MT': 'Malta', 'NL': 'Netherlands',
                'PL': 'Poland', 'PT': 'Portugal', 'RO': 'Romania', 'SK': 'Slovakia',
                'SI': 'Slovenia', 'ES': 'Spain', 'SE': 'Sweden', 'GB': 'United Kingdom',
                'UK': 'United Kingdom', 'NO': 'Norway', 'CH': 'Switzerland', 'IS': 'Iceland'
            }

            if value_upper in europe_map:
                return value_upper, europe_map[value_upper]

            # Check by full name
            for code, name in europe_map.items():
                if value_upper == name.upper():
                    return code, name

    return None, None


def is_target_geography(dimensions: Dict[str, str], series_name: str = '') -> bool:
    """
    Kiểm tra dimensions có match với target geography (US, CN, Europe) không.
    """
    country_code, _ = extract_country_from_dimensions(dimensions)

    if country_code:
        return True

    # Fallback: check series name
    if series_name:
        series_upper = series_name.upper()
        for aliases in TARGET_COUNTRIES.values():
            for alias in aliases:
                if alias in series_upper:
                    return True

    return False


def get_region(country_code: str) -> str:
    """Get region from country code"""
    if not country_code:
        return 'Unknown'

    code_upper = country_code.upper()

    if code_upper in ['US', 'USA']:
        return 'North America'

    if code_upper in ['CN', 'CHN']:
        return 'Asia'

    # EU or European countries
    if code_upper in TARGET_COUNTRIES['EU'] or code_upper in TARGET_COUNTRIES['EUROPE']:
        return 'Europe'

    return 'Other'


def extract_category(indicator_name: str) -> str:
    """
    Extract category từ indicator name.
    Returns standardized category code.
    """
    if not indicator_name:
        return 'OTHER'

    name_upper = indicator_name.upper()

    # GDP related
    if any(x in name_upper for x in ['GDP', 'GROSS DOMESTIC']):
        return 'GDP'

    # Wage/Compensation
    if any(x in name_upper for x in ['WAGE', 'COMPENSATION', 'LABOUR COST', 'LABOR COST']):
        return 'WAGE'

    # Labor market
    if any(x in name_upper for x in ['UNEMPLOYMENT', 'EMPLOYMENT', 'LABOUR', 'LABOR']):
        return 'LABOR'

    # Price/Inflation
    if any(x in name_upper for x in ['PRICE', 'CPI', 'INFLATION', 'DEFLATOR', 'HICP']):
        return 'CPI'

    # Trade
    if any(x in name_upper for x in ['EXPORT', 'IMPORT', 'TRADE']):
        return 'TRADE'

    # Investment
    if any(x in name_upper for x in ['INVESTMENT', 'CAPITAL FORMATION', 'GFCF']):
        return 'INVESTMENT'

    # Consumption
    if any(x in name_upper for x in ['CONSUMPTION', 'CONSUMER']):
        return 'CONSUMPTION'

    # Debt
    if any(x in name_upper for x in ['DEBT', 'DEFICIT']):
        return 'DEBT'

    # Interest rate
    if any(x in name_upper for x in ['INTEREST', 'RATE']):
        return 'INTEREST_RATE'

    # Balance of payments
    if any(x in name_upper for x in ['BALANCE', 'CURRENT ACCOUNT']):
        return 'BALANCE_OF_PAYMENTS'

    # Population
    if 'POPULATION' in name_upper:
        return 'POPULATION'

    # Productivity
    if any(x in name_upper for x in ['PRODUCTIVITY', 'EFFICIENCY']):
        return 'PRODUCTIVITY'

    # Fiscal
    if any(x in name_upper for x in ['GOVERNMENT', 'FISCAL', 'BUDGET', 'PUBLIC']):
        return 'FISCAL'

    # Exchange rate
    if any(x in name_upper for x in ['EXCHANGE RATE', 'FX', 'CURRENCY']):
        return 'EXCHANGE_RATE'

    # Money supply
    if any(x in name_upper for x in ['MONEY', 'M1', 'M2', 'M3']):
        return 'MONEY_SUPPLY'

    return 'OTHER'
