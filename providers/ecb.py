#!/usr/bin/env python3
"""
ECB (European Central Bank) Data Provider
==========================================
Chạy độc lập: python ecb.py

Crawl toàn bộ dữ liệu macro từ ECB qua API SDMX.
Chỉ lưu:
- Khu vực: US, CN, Europe (EU/EA/individual countries)
- Period: >= 2025-01-01
- Value: hợp lệ (không null/0/NaN)
"""

import sys
import os
import logging
import time
import traceback
from typing import List, Dict, Any, Optional
from datetime import datetime
import requests

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.postgres import (
    get_db_connection,
    initialize_database,
    upsert_provider,
    upsert_dataset,
    upsert_series,
    insert_series_dimensions,
    batch_insert_observations,
    log_update,
    check_series_exists
)
from utils.validators import is_valid_value, clean_value
from utils.time_utils import is_period_valid, parse_period
from utils.sdmx_parser import (
    parse_sdmx_series_code,
    extract_country_from_dimensions,
    is_target_geography,
    get_region,
    extract_category
)

# ============================================
# Configuration
# ============================================

PROVIDER_CODE = 'ECB'
PROVIDER_NAME = 'European Central Bank'
PROVIDER_WEBSITE = 'https://www.ecb.europa.eu/'
PROVIDER_REGION = 'Europe'

ECB_API_BASE = 'https://data-api.ecb.europa.eu/service'
BATCH_SIZE = 200  # Insert observations in batches

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [ECB] - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ecb_pipeline.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Session for requests
SESSION = requests.Session()
SESSION.headers.update({
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36',
    'Accept': 'application/json'
})


# ============================================
# ECB API Functions
# ============================================

def get_dataflows() -> List[Dict[str, Any]]:
    """
    Lấy danh sách tất cả dataflows (datasets) từ ECB.
    API: GET /dataflow
    """
    url = f"{ECB_API_BASE}/dataflow/ECB"
    logger.info(f"Fetching dataflows from: {url}")

    try:
        response = SESSION.get(url, params={'format': 'json'}, timeout=60)
        response.raise_for_status()
        data = response.json()

        dataflows = []
        # Parse structure
        structure = data.get('data', {}).get('dataflows', [])
        if not structure:
            # Try alternative path
            structure = data.get('dataflow', [])

        for df in structure:
            dataflow = {
                'code': df.get('id', df.get('code', '')),
                'name': df.get('name', df.get('description', '')),
                'description': df.get('description', '')
            }
            if dataflow['code']:
                dataflows.append(dataflow)

        logger.info(f"✓ Found {len(dataflows)} dataflows")
        return dataflows

    except Exception as e:
        logger.error(f"✗ Failed to fetch dataflows: {e}")
        return []


def get_series_list(dataflow_code: str, limit: int = 10000) -> List[Dict[str, Any]]:
    """
    Lấy danh sách series keys cho một dataflow.
    API: GET /data/{dataflow}
    """
    url = f"{ECB_API_BASE}/data/{dataflow_code}"
    logger.info(f"Fetching series list: {dataflow_code}")

    try:
        # Request chỉ lấy metadata, không lấy observations
        params = {
            'format': 'json',
            'detail': 'serieskeysonly',
            'includeHistory': 'false'
        }

        response = SESSION.get(url, params=params, timeout=120)

        # Nếu 404 hoặc 400, dataset không có dữ liệu
        if response.status_code in [400, 404]:
            logger.warning(f"Dataflow {dataflow_code} has no data (status {response.status_code})")
            return []

        response.raise_for_status()
        data = response.json()

        series_list = []
        # Parse series keys from structure
        structure = data.get('structure', {})
        dimensions = structure.get('dimensions', {}).get('series', [])

        # Get series from data
        dataset = data.get('data', {}).get('dataSets', [{}])[0]
        series_data = dataset.get('series', {})

        for series_key in series_data.keys():
            series_list.append({
                'series_key': series_key,
                'dataflow': dataflow_code
            })

            if len(series_list) >= limit:
                break

        logger.info(f"✓ Found {len(series_list)} series in {dataflow_code}")
        return series_list

    except Exception as e:
        logger.error(f"✗ Failed to fetch series list for {dataflow_code}: {e}")
        return []


def get_series_data(dataflow_code: str, series_key: str) -> Optional[Dict[str, Any]]:
    """
    Lấy metadata và observations cho một series.
    API: GET /data/{dataflow}/{series_key}
    """
    url = f"{ECB_API_BASE}/data/{dataflow_code}/{series_key}"

    try:
        params = {
            'format': 'json',
            'startPeriod': '2025-01',  # Chỉ lấy từ 2025
            'includeHistory': 'false'
        }

        response = SESSION.get(url, params=params, timeout=120)

        if response.status_code in [400, 404]:
            return None

        response.raise_for_status()
        data = response.json()

        # Parse dimensions
        structure = data.get('structure', {})
        dimension_defs = structure.get('dimensions', {}).get('series', [])
        dimension_values = {}

        # Parse series key to get dimension values
        key_parts = series_key.split('.')
        for i, dim_def in enumerate(dimension_defs):
            if i < len(key_parts):
                dim_id = dim_def.get('id', f'dim_{i}')
                dim_value = key_parts[i]

                # Try to get dimension name from values
                values = dim_def.get('values', [])
                for val in values:
                    if val.get('id') == dim_value:
                        dim_value = val.get('name', dim_value)
                        break

                dimension_values[dim_id] = dim_value

        # Parse observations
        dataset = data.get('data', {}).get('dataSets', [{}])[0]
        series_data = dataset.get('series', {}).get(series_key, {})
        observations_data = series_data.get('observations', {})

        # Parse time periods
        dimension_obs = structure.get('dimensions', {}).get('observation', [])
        time_periods = []
        for dim in dimension_obs:
            if dim.get('id') == 'TIME_PERIOD':
                time_periods = [v.get('id', v.get('name', '')) for v in dim.get('values', [])]
                break

        observations = []
        for obs_idx, obs_value in observations_data.items():
            idx = int(obs_idx)
            if idx < len(time_periods):
                period = time_periods[idx]
                value = obs_value[0] if isinstance(obs_value, list) else obs_value

                observations.append({
                    'period': period,
                    'value': value
                })

        return {
            'series_key': series_key,
            'dimensions': dimension_values,
            'observations': observations,
            'metadata': series_data.get('attributes', {})
        }

    except Exception as e:
        logger.debug(f"Failed to fetch series {dataflow_code}/{series_key}: {e}")
        return None


# ============================================
# Data Processing
# ============================================

def process_observations(series_id: int, observations: List[Dict]) -> int:
    """
    Process và insert observations cho một series.
    Trả về số observations đã insert.
    """
    if not observations:
        return 0

    # Filter và clean
    valid_obs = []
    for obs in observations:
        period = obs.get('period', '')
        value = obs.get('value')

        # Filter period >= 2025
        if not is_period_valid(period):
            continue

        # Filter valid value
        cleaned_value = clean_value(value)
        if cleaned_value is None:
            continue

        # Parse period to date
        period_date = parse_period(period)
        period_date_str = period_date.isoformat() if period_date else None

        valid_obs.append((period, cleaned_value, period_date_str))

    if not valid_obs:
        return 0

    # Insert in batches
    total_inserted = 0
    with get_db_connection() as conn:
        for i in range(0, len(valid_obs), BATCH_SIZE):
            batch = valid_obs[i:i + BATCH_SIZE]
            inserted = batch_insert_observations(conn, series_id, batch)
            total_inserted += inserted

    return total_inserted


def process_series(
    conn,
    provider_id: int,
    dataset_id: int,
    dataflow_code: str,
    series_key: str
) -> bool:
    """
    Process một series: insert metadata, dimensions, observations.
    Trả về True nếu thành công.
    """
    start_time = time.time()
    series_code = f"{PROVIDER_CODE}/{dataflow_code}/{series_key}"

    try:
        # Check if series already exists
        if check_series_exists(conn, series_code):
            log_update(
                conn,
                entity_type='series',
                action='skipped',
                provider_code=PROVIDER_CODE,
                dataset_code=dataflow_code,
                series_code=series_code,
                metadata={'reason': 'already_exists'}
            )
            return True

        # Fetch series data
        series_data = get_series_data(dataflow_code, series_key)
        if not series_data:
            log_update(
                conn,
                entity_type='series',
                action='skipped',
                provider_code=PROVIDER_CODE,
                dataset_code=dataflow_code,
                series_code=series_code,
                metadata={'reason': 'no_data'}
            )
            return False

        dimensions = series_data.get('dimensions', {})
        observations = series_data.get('observations', [])

        # Filter geography
        if not is_target_geography(dimensions):
            log_update(
                conn,
                entity_type='series',
                action='skipped',
                provider_code=PROVIDER_CODE,
                dataset_code=dataflow_code,
                series_code=series_code,
                metadata={'reason': 'not_target_geography'}
            )
            return False

        # Extract country info
        country_code, country_name = extract_country_from_dimensions(dimensions)
        if not country_code:
            # Try to extract from series_key
            country_code = 'EU'
            country_name = 'European Union'

        region = get_region(country_code)

        # Extract category from dimensions or dataflow name
        indicator_name = dimensions.get('INDICATOR', dataflow_code)
        category = extract_category(indicator_name)

        # Insert series
        series_id = upsert_series(
            conn,
            dataset_id=dataset_id,
            series_code=series_code,
            series_name=f"{dataflow_code} - {series_key}",
            country_code=country_code,
            country_name=country_name,
            region=region,
            indicator_code=dataflow_code,
            indicator_name=indicator_name,
            category=category,
            unit=dimensions.get('UNIT', ''),
            frequency=dimensions.get('FREQ', ''),
            metadata=series_data.get('metadata', {})
        )

        # Insert dimensions
        insert_series_dimensions(conn, series_id, dimensions)

        # Process observations
        obs_inserted = process_observations(series_id, observations)

        execution_time = int((time.time() - start_time) * 1000)

        log_update(
            conn,
            entity_type='series',
            action='created',
            records_affected=1,
            execution_time_ms=execution_time,
            provider_code=PROVIDER_CODE,
            dataset_code=dataflow_code,
            series_code=series_code,
            metadata={'observations_inserted': obs_inserted}
        )

        logger.info(f"✓ Inserted series: {series_code} ({country_code}, {obs_inserted} obs)")
        return True

    except Exception as e:
        execution_time = int((time.time() - start_time) * 1000)
        error_msg = str(e)

        log_update(
            conn,
            entity_type='series',
            action='error',
            execution_time_ms=execution_time,
            provider_code=PROVIDER_CODE,
            dataset_code=dataflow_code,
            series_code=series_code,
            error_message=error_msg
        )

        logger.error(f"✗ Error processing series {series_code}: {error_msg}")
        return False


def process_dataset(conn, provider_id: int, dataflow: Dict[str, Any]) -> bool:
    """
    Process một dataset: insert metadata, crawl tất cả series.
    """
    start_time = time.time()
    dataflow_code = dataflow['code']
    dataflow_name = dataflow.get('name', dataflow_code)

    logger.info(f"Processing dataset: {dataflow_code}")

    try:
        # Insert dataset
        dataset_id = upsert_dataset(
            conn,
            provider_id=provider_id,
            code=dataflow_code,
            name=dataflow_name,
            description=dataflow.get('description', ''),
            category=extract_category(dataflow_name)
        )

        # Get series list
        series_list = get_series_list(dataflow_code)

        if not series_list:
            execution_time = int((time.time() - start_time) * 1000)
            log_update(
                conn,
                entity_type='dataset',
                action='skipped',
                execution_time_ms=execution_time,
                provider_code=PROVIDER_CODE,
                dataset_code=dataflow_code,
                metadata={'reason': 'no_series'}
            )
            return False

        # Process each series
        series_processed = 0
        series_inserted = 0

        for series_info in series_list:
            series_key = series_info['series_key']

            if process_series(conn, provider_id, dataset_id, dataflow_code, series_key):
                series_inserted += 1

            series_processed += 1

            # Rate limiting
            time.sleep(0.1)

        execution_time = int((time.time() - start_time) * 1000)

        log_update(
            conn,
            entity_type='dataset',
            action='created',
            records_affected=1,
            execution_time_ms=execution_time,
            provider_code=PROVIDER_CODE,
            dataset_code=dataflow_code,
            metadata={
                'series_processed': series_processed,
                'series_inserted': series_inserted
            }
        )

        logger.info(f"✓ Dataset {dataflow_code} completed: {series_inserted}/{series_processed} series")
        return True

    except Exception as e:
        execution_time = int((time.time() - start_time) * 1000)
        error_msg = str(e)

        log_update(
            conn,
            entity_type='dataset',
            action='error',
            execution_time_ms=execution_time,
            provider_code=PROVIDER_CODE,
            dataset_code=dataflow_code,
            error_message=error_msg
        )

        logger.error(f"✗ Error processing dataset {dataflow_code}: {error_msg}")
        return False


# ============================================
# Main Pipeline
# ============================================

def main():
    """Main entry point"""
    logger.info("=" * 80)
    logger.info("ECB Data Pipeline - Starting")
    logger.info("=" * 80)

    # Initialize database
    logger.info("Initializing database...")
    try:
        initialize_database()
    except Exception as e:
        logger.error(f"✗ Failed to initialize database: {e}")
        sys.exit(1)

    # Upsert provider
    with get_db_connection() as conn:
        start_time = time.time()

        try:
            provider_id = upsert_provider(
                conn,
                code=PROVIDER_CODE,
                name=PROVIDER_NAME,
                website=PROVIDER_WEBSITE,
                description='European Central Bank - Statistical Data Warehouse',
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

            logger.info(f"✓ Provider registered: {PROVIDER_NAME} (ID: {provider_id})")

        except Exception as e:
            logger.error(f"✗ Failed to register provider: {e}")
            sys.exit(1)

    # Get dataflows
    dataflows = get_dataflows()

    if not dataflows:
        logger.error("✗ No dataflows found. Exiting.")
        sys.exit(1)

    # Process each dataflow
    datasets_processed = 0
    datasets_success = 0

    with get_db_connection() as conn:
        for idx, dataflow in enumerate(dataflows, 1):
            logger.info(f"[{idx}/{len(dataflows)}] Processing: {dataflow['code']}")

            try:
                if process_dataset(conn, provider_id, dataflow):
                    datasets_success += 1

                datasets_processed += 1

                # Rate limiting between datasets
                time.sleep(0.5)

            except Exception as e:
                logger.error(f"Error processing dataflow {dataflow['code']}: {e}")
                continue

    logger.info("=" * 80)
    logger.info("ECB Pipeline completed!")
    logger.info(f"Datasets processed: {datasets_success}/{datasets_processed}")
    logger.info("=" * 80)


if __name__ == '__main__':
    main()
