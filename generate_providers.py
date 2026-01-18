#!/usr/bin/env python3
"""
Script để generate tất cả provider files
Tạo 94+ providers cho macro data
"""

import os

# Danh sách tất cả providers
PROVIDERS = [
    # ========== CENTRAL BANKS ==========
    ("FED", "Federal Reserve", "https://www.federalreserve.gov/", "North America"),
    ("ECB", "European Central Bank", "https://www.ecb.europa.eu/", "Europe"),  # Đã có
    ("BOE", "Bank of England", "https://www.bankofengland.co.uk/", "Europe"),
    ("BOJ", "Bank of Japan", "https://www.boj.or.jp/", "Asia"),
    ("PBOC", "People's Bank of China", "http://www.pbc.gov.cn/", "Asia"),
    ("SNB", "Swiss National Bank", "https://www.snb.ch/", "Europe"),
    ("RBA", "Reserve Bank of Australia", "https://www.rba.gov.au/", "Oceania"),
    ("BOC", "Bank of Canada", "https://www.bankofcanada.ca/", "North America"),
    ("RBNZ", "Reserve Bank of New Zealand", "https://www.rbnz.govt.nz/", "Oceania"),
    ("RIKSBANK", "Sveriges Riksbank", "https://www.riksbank.se/", "Europe"),
    ("NORGESBANK", "Norges Bank", "https://www.norges-bank.no/", "Europe"),
    ("DNB", "Danmarks Nationalbank", "https://www.nationalbanken.dk/", "Europe"),
    ("RBI", "Reserve Bank of India", "https://www.rbi.org.in/", "Asia"),
    ("BCB", "Central Bank of Brazil", "https://www.bcb.gov.br/", "South America"),
    ("BANXICO", "Bank of Mexico", "https://www.banxico.org.mx/", "North America"),
    ("SARB", "South African Reserve Bank", "https://www.resbank.co.za/", "Africa"),
    ("CBR", "Central Bank of Russia", "https://www.cbr.ru/", "Europe"),
    ("BOK", "Bank of Korea", "https://www.bok.or.kr/", "Asia"),
    ("MAS", "Monetary Authority of Singapore", "https://www.mas.gov.sg/", "Asia"),
    ("HKMA", "Hong Kong Monetary Authority", "https://www.hkma.gov.hk/", "Asia"),
    ("BSP", "Bangko Sentral ng Pilipinas", "https://www.bsp.gov.ph/", "Asia"),
    ("BOT", "Bank of Thailand", "https://www.bot.or.th/", "Asia"),
    ("BNM", "Bank Negara Malaysia", "https://www.bnm.gov.my/", "Asia"),
    ("BI", "Bank Indonesia", "https://www.bi.go.id/", "Asia"),
    ("CBT", "Central Bank of Turkey", "https://www.tcmb.gov.tr/", "Asia"),

    # ========== INTERNATIONAL ORGANIZATIONS ==========
    ("IMF", "International Monetary Fund", "https://www.imf.org/", "International"),  # Đã có
    ("WORLDBANK", "World Bank", "https://www.worldbank.org/", "International"),  # Đã có
    ("BIS", "Bank for International Settlements", "https://www.bis.org/", "International"),  # Đã có
    ("OECD", "OECD", "https://www.oecd.org/", "International"),  # Đã có
    ("WTO", "World Trade Organization", "https://www.wto.org/", "International"),
    ("UNCTAD", "UN Conference on Trade and Development", "https://unctad.org/", "International"),
    ("FAO", "Food and Agriculture Organization", "https://www.fao.org/", "International"),
    ("ILO", "International Labour Organization", "https://www.ilo.org/", "International"),
    ("UNESCO", "UNESCO Institute for Statistics", "http://uis.unesco.org/", "International"),
    ("WHO", "World Health Organization", "https://www.who.int/", "International"),
    ("UNICEF", "UNICEF Data", "https://data.unicef.org/", "International"),
    ("ADB", "Asian Development Bank", "https://www.adb.org/", "Asia"),
    ("AFDB", "African Development Bank", "https://www.afdb.org/", "Africa"),
    ("EBRD", "European Bank for Reconstruction", "https://www.ebrd.com/", "Europe"),
    ("IDB", "Inter-American Development Bank", "https://www.iadb.org/", "South America"),

    # ========== STATISTICAL OFFICES - EUROPE ==========
    ("EUROSTAT", "Eurostat", "https://ec.europa.eu/eurostat", "Europe"),  # Đã có
    ("DESTATIS", "Statistisches Bundesamt", "https://www.destatis.de/", "Europe"),
    ("INSEE", "Institut national de la statistique", "https://www.insee.fr/", "Europe"),
    ("ISTAT", "Istituto Nazionale di Statistica", "https://www.istat.it/", "Europe"),
    ("INE_ES", "Instituto Nacional de Estadística", "https://www.ine.es/", "Europe"),
    ("ONS", "Office for National Statistics", "https://www.ons.gov.uk/", "Europe"),
    ("CBS_NL", "Statistics Netherlands", "https://www.cbs.nl/", "Europe"),
    ("SCB", "Statistics Sweden", "https://www.scb.se/", "Europe"),
    ("SSB", "Statistics Norway", "https://www.ssb.no/", "Europe"),
    ("DST", "Statistics Denmark", "https://www.dst.dk/", "Europe"),
    ("STAT_FI", "Statistics Finland", "https://www.stat.fi/", "Europe"),
    ("CSO_IE", "Central Statistics Office Ireland", "https://www.cso.ie/", "Europe"),
    ("STAT_AT", "Statistics Austria", "https://www.statistik.at/", "Europe"),
    ("SFSO", "Swiss Federal Statistical Office", "https://www.bfs.admin.ch/", "Europe"),
    ("GUS", "Statistics Poland", "https://stat.gov.pl/", "Europe"),

    # ========== STATISTICAL OFFICES - AMERICAS ==========
    ("BLS", "Bureau of Labor Statistics", "https://www.bls.gov/", "North America"),  # Đã có
    ("BEA", "Bureau of Economic Analysis", "https://www.bea.gov/", "North America"),  # Đã có
    ("CENSUS", "US Census Bureau", "https://www.census.gov/", "North America"),
    ("STATCAN", "Statistics Canada", "https://www.statcan.gc.ca/", "North America"),
    ("INEGI", "Instituto Nacional de Estadística", "https://www.inegi.org.mx/", "North America"),
    ("IBGE", "Instituto Brasileiro de Geografia", "https://www.ibge.gov.br/", "South America"),
    ("INDEC", "Instituto Nacional de Estadística", "https://www.indec.gob.ar/", "South America"),
    ("DANE", "Departamento Nacional de Estadística", "https://www.dane.gov.co/", "South America"),
    ("INE_CL", "Instituto Nacional de Estadísticas", "https://www.ine.gob.cl/", "South America"),

    # ========== STATISTICAL OFFICES - ASIA ==========
    ("STATS_JP", "Statistics Bureau of Japan", "https://www.stat.go.jp/", "Asia"),
    ("NBS_CN", "National Bureau of Statistics China", "http://www.stats.gov.cn/", "Asia"),
    ("MOSPI", "Ministry of Statistics India", "https://www.mospi.gov.in/", "Asia"),
    ("KOSTAT", "Statistics Korea", "https://kostat.go.kr/", "Asia"),
    ("DOS_SG", "Department of Statistics Singapore", "https://www.singstat.gov.sg/", "Asia"),
    ("CENSUS_HK", "Census and Statistics Dept HK", "https://www.censtatd.gov.hk/", "Asia"),
    ("PSA_PH", "Philippine Statistics Authority", "https://psa.gov.ph/", "Asia"),
    ("BPS_ID", "Statistics Indonesia", "https://www.bps.go.id/", "Asia"),
    ("DOSM_MY", "Department of Statistics Malaysia", "https://www.dosm.gov.my/", "Asia"),
    ("NSO_TH", "National Statistical Office Thailand", "http://www.nso.go.th/", "Asia"),
    ("GSO_VN", "General Statistics Office Vietnam", "https://www.gso.gov.vn/", "Asia"),
    ("TURKSTAT", "Turkish Statistical Institute", "https://www.turkstat.gov.tr/", "Asia"),

    # ========== STATISTICAL OFFICES - OCEANIA & AFRICA ==========
    ("ABS", "Australian Bureau of Statistics", "https://www.abs.gov.au/", "Oceania"),
    ("STATSNZ", "Stats NZ", "https://www.stats.govt.nz/", "Oceania"),
    ("STATSSA", "Statistics South Africa", "http://www.statssa.gov.za/", "Africa"),
    ("CAPMAS", "Egypt Central Agency", "https://www.capmas.gov.eg/", "Africa"),
    ("NBS_NG", "National Bureau of Statistics Nigeria", "https://www.nigerianstat.gov.ng/", "Africa"),
    ("STATSKEN", "Kenya National Bureau", "https://www.knbs.or.ke/", "Africa"),

    # ========== DATA PROVIDERS & SPECIALIZED ==========
    ("FRED", "Federal Reserve Economic Data", "https://fred.stlouisfed.org/", "North America"),  # Đã có
    ("TRADINGECONOMICS", "Trading Economics", "https://tradingeconomics.com/", "International"),
    ("QUANDL", "Quandl / Nasdaq Data Link", "https://data.nasdaq.com/", "International"),
    ("DBRESEARCH", "Deutsche Bank Research", "https://www.dbresearch.com/", "Europe"),
    ("CEICDATA", "CEIC Data", "https://www.ceicdata.com/", "International"),
    ("HAVER", "Haver Analytics", "https://www.haver.com/", "International"),
    ("BLOOMBERG", "Bloomberg Economics", "https://www.bloomberg.com/", "International"),
    ("REFINITIV", "Refinitiv Datastream", "https://www.refinitiv.com/", "International"),

    # ========== COMMODITY & ENERGY ==========
    ("EIA", "US Energy Information Administration", "https://www.eia.gov/", "North America"),
    ("IEA", "International Energy Agency", "https://www.iea.org/", "International"),
    ("OPEC", "OPEC", "https://www.opec.org/", "International"),
    ("USDA", "US Department of Agriculture", "https://www.usda.gov/", "North America"),
    ("LBMA", "London Bullion Market Association", "https://www.lbma.org.uk/", "Europe"),
    ("LME", "London Metal Exchange", "https://www.lme.com/", "Europe"),

    # ========== RESEARCH & POLICY INSTITUTIONS ==========
    ("NBER", "National Bureau of Economic Research", "https://www.nber.org/", "North America"),
    ("CEPR", "Centre for Economic Policy Research", "https://cepr.org/", "Europe"),
    ("BRUEGEL", "Bruegel Think Tank", "https://www.bruegel.org/", "Europe"),
    ("IIF", "Institute of International Finance", "https://www.iif.com/", "International"),
    ("CBO", "Congressional Budget Office", "https://www.cbo.gov/", "North America"),
    ("PIIE", "Peterson Institute", "https://www.piie.com/", "North America"),
]

def create_template(code, name, website, region, filename, log_file):
    """Generate template content"""
    separator = "=" * len(f"{name} Data Provider")

    return f'''#!/usr/bin/env python3
"""
{name} Data Provider
{separator}
Chạy độc lập: python {filename}

Crawl dữ liệu macro từ {name}.
"""

import sys
import os
import logging
import time
from typing import List, Dict, Any

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.postgres import (
    get_db_connection,
    initialize_database,
    upsert_provider,
    upsert_dataset,
    upsert_series,
    insert_series_dimensions,
    batch_insert_observations,
    log_update
)
from utils.validators import is_valid_value, clean_value
from utils.time_utils import is_period_valid, parse_period
from utils.sdmx_parser import (
    extract_country_from_dimensions,
    is_target_geography,
    get_region,
    extract_category
)

# Configuration
PROVIDER_CODE = '{code}'
PROVIDER_NAME = '{name}'
PROVIDER_WEBSITE = '{website}'
PROVIDER_REGION = '{region}'

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [{code}] - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('{log_file}'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


def main():
    """Main entry point"""
    logger.info("=" * 80)
    logger.info(f"{{{{PROVIDER_NAME}}}} Data Pipeline - Starting")
    logger.info("=" * 80)

    # Initialize database
    initialize_database()

    with get_db_connection() as conn:
        start_time = time.time()

        # Upsert provider
        provider_id = upsert_provider(
            conn,
            code=PROVIDER_CODE,
            name=PROVIDER_NAME,
            website=PROVIDER_WEBSITE,
            description=f'{{{{PROVIDER_NAME}}}} - Data Services',
            region=PROVIDER_REGION
        )

        execution_time = int((time.time() - start_time) * 1000)

        log_update(
            conn,
            entity_type='provider',
            action='created',
            records_affected=1,
            execution_time_ms=execution_time,
            provider_code=PROVIDER_CODE
        )

        logger.info(f"✓ Provider registered: {{{{PROVIDER_NAME}}}} (ID: {{{{provider_id}}}})")

        # TODO: Implement API calls
        logger.warning(f"{{{{PROVIDER_NAME}}}} provider chưa được implement đầy đủ.")
        logger.info("Cần implement: fetch datasets, series, observations từ API")

    logger.info("=" * 80)
    logger.info(f"{{{{PROVIDER_NAME}}}} Pipeline completed!")
    logger.info("=" * 80)


if __name__ == '__main__':
    main()
'''


def generate_provider_file(code, name, website, region):
    """Generate một provider file"""
    filename = f"{code.lower()}.py"
    filepath = os.path.join('providers', filename)
    log_file = f"{code.lower()}_pipeline.log"

    # Skip nếu file đã tồn tại
    if os.path.exists(filepath):
        print(f"⏭️  Skip {code}: file đã tồn tại")
        return False

    content = create_template(code, name, website, region, filename, log_file)

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)

    # Make executable
    os.chmod(filepath, 0o755)

    print(f"✓ Created {code}: {filename}")
    return True


def main():
    """Generate tất cả provider files"""
    print("=" * 80)
    print("Generating Provider Files")
    print("=" * 80)

    created = 0
    skipped = 0

    for code, name, website, region in PROVIDERS:
        if generate_provider_file(code, name, website, region):
            created += 1
        else:
            skipped += 1

    print("=" * 80)
    print(f"✓ Completed!")
    print(f"  Created: {created} providers")
    print(f"  Skipped: {skipped} providers (already exist)")
    print(f"  Total: {len(PROVIDERS)} providers")
    print("=" * 80)


if __name__ == '__main__':
    main()
