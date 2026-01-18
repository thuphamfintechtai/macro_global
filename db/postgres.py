"""
PostgreSQL Connection Pool and Database Operations
"""
import os
import logging
from typing import Optional, Dict, Any, List, Tuple
from contextlib import contextmanager
import psycopg2
from psycopg2.pool import ThreadedConnectionPool
from psycopg2.extras import execute_values, Json
from pathlib import Path

logger = logging.getLogger(__name__)


class DatabasePool:
    """Singleton connection pool for PostgreSQL"""

    _instance = None
    _pool: Optional[ThreadedConnectionPool] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize connection pool if not already initialized"""
        if self._pool is None:
            self._initialize_pool()

    def _initialize_pool(self):
        """Create connection pool"""
        db_host = os.getenv('DB_HOST', 'localhost')
        db_port = int(os.getenv('DB_PORT', '5432'))
        db_name = os.getenv('DB_NAME', 'macro_data')
        db_user = os.getenv('DB_USER', 'postgres')
        db_password = os.getenv('DB_PASSWORD', '')

        logger.info(f"Initializing DB pool: {db_user}@{db_host}:{db_port}/{db_name}")

        try:
            self._pool = ThreadedConnectionPool(
                minconn=2,
                maxconn=10,
                host=db_host,
                port=db_port,
                database=db_name,
                user=db_user,
                password=db_password
            )
            logger.info("✓ Database pool created")
        except Exception as e:
            logger.error(f"✗ Failed to create connection pool: {e}")
            raise

    def get_connection(self):
        """Get connection from pool"""
        if self._pool is None:
            raise RuntimeError("Pool not initialized")
        return self._pool.getconn()

    def return_connection(self, conn):
        """Return connection to pool"""
        if self._pool:
            self._pool.putconn(conn)

    def close_all(self):
        """Close all connections"""
        if self._pool:
            self._pool.closeall()
            self._pool = None
            logger.info("✓ All connections closed")


@contextmanager
def get_db_connection():
    """Context manager for database connections"""
    pool = DatabasePool()
    conn = pool.get_connection()
    try:
        yield conn
    finally:
        pool.return_connection(conn)


def initialize_database():
    """Create database and tables if not exist"""
    db_host = os.getenv('DB_HOST', 'localhost')
    db_port = int(os.getenv('DB_PORT', '5432'))
    db_name = os.getenv('DB_NAME', 'macro_data')
    db_user = os.getenv('DB_USER', 'postgres')
    db_password = os.getenv('DB_PASSWORD', '')

    # Create database if not exists
    try:
        temp_conn = psycopg2.connect(
            host=db_host,
            port=db_port,
            database='postgres',
            user=db_user,
            password=db_password
        )
        temp_conn.autocommit = True
        with temp_conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
            if not cur.fetchone():
                logger.info(f"Creating database: {db_name}")
                cur.execute(f'CREATE DATABASE {db_name}')
                logger.info(f"✓ Database '{db_name}' created")
            else:
                logger.info(f"✓ Database '{db_name}' exists")
        temp_conn.close()
    except Exception as e:
        logger.warning(f"Could not create database: {e}")

    # Create tables
    schema_file = Path(__file__).parent / 'schema.sql'
    if not schema_file.exists():
        logger.error(f"Schema file not found: {schema_file}")
        return

    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                with open(schema_file, 'r') as f:
                    schema_sql = f.read()
                cur.execute(schema_sql)
                conn.commit()
                logger.info("✓ Tables created/verified")
    except Exception as e:
        logger.error(f"✗ Failed to create tables: {e}")
        raise


# ============================================
# CRUD Operations
# ============================================

def upsert_provider(conn, code: str, name: str, **kwargs) -> int:
    """Insert or update provider. Returns provider_id"""
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO providers (code, name, website, description, region)
            VALUES (%s, %s, %s, %s, %s)
            ON CONFLICT (code) DO UPDATE SET
                name = EXCLUDED.name,
                website = EXCLUDED.website,
                description = EXCLUDED.description,
                region = EXCLUDED.region,
                updated_at = CURRENT_TIMESTAMP
            RETURNING id
        """, (
            code,
            name,
            kwargs.get('website'),
            kwargs.get('description'),
            kwargs.get('region')
        ))
        provider_id = cur.fetchone()[0]
        conn.commit()
        return provider_id


def upsert_dataset(conn, provider_id: int, code: str, name: str, **kwargs) -> int:
    """Insert or update dataset. Returns dataset_id"""
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO datasets (provider_id, code, name, description, category, frequency)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (provider_id, code) DO UPDATE SET
                name = EXCLUDED.name,
                description = EXCLUDED.description,
                category = EXCLUDED.category,
                frequency = EXCLUDED.frequency,
                updated_at = CURRENT_TIMESTAMP
            RETURNING id
        """, (
            provider_id,
            code,
            name,
            kwargs.get('description'),
            kwargs.get('category'),
            kwargs.get('frequency')
        ))
        dataset_id = cur.fetchone()[0]
        conn.commit()
        return dataset_id


def upsert_series(conn, dataset_id: int, series_code: str, **kwargs) -> int:
    """Insert or update series. Returns series_id"""
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO series (
                dataset_id, series_code, series_name, country_code, country_name,
                region, indicator_code, indicator_name, category, unit, frequency,
                start_period, end_period, metadata
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (series_code) DO UPDATE SET
                series_name = EXCLUDED.series_name,
                country_code = EXCLUDED.country_code,
                country_name = EXCLUDED.country_name,
                region = EXCLUDED.region,
                indicator_code = EXCLUDED.indicator_code,
                indicator_name = EXCLUDED.indicator_name,
                category = EXCLUDED.category,
                unit = EXCLUDED.unit,
                frequency = EXCLUDED.frequency,
                start_period = EXCLUDED.start_period,
                end_period = EXCLUDED.end_period,
                metadata = EXCLUDED.metadata,
                updated_at = CURRENT_TIMESTAMP
            RETURNING id
        """, (
            dataset_id,
            series_code,
            kwargs.get('series_name'),
            kwargs.get('country_code'),
            kwargs.get('country_name'),
            kwargs.get('region'),
            kwargs.get('indicator_code'),
            kwargs.get('indicator_name'),
            kwargs.get('category'),
            kwargs.get('unit'),
            kwargs.get('frequency'),
            kwargs.get('start_period'),
            kwargs.get('end_period'),
            Json(kwargs.get('metadata', {}))
        ))
        series_id = cur.fetchone()[0]
        conn.commit()
        return series_id


def insert_series_dimensions(conn, series_id: int, dimensions: Dict[str, str]):
    """Insert series dimensions (SDMX)"""
    if not dimensions:
        return

    rows = []
    for dim_name, dim_value in dimensions.items():
        if dim_value:
            rows.append((series_id, dim_name, str(dim_value)))

    if rows:
        with conn.cursor() as cur:
            execute_values(cur, """
                INSERT INTO series_dimensions (series_id, dimension_name, dimension_value)
                VALUES %s
                ON CONFLICT (series_id, dimension_name, dimension_value) DO NOTHING
            """, rows)
            conn.commit()


def batch_insert_observations(conn, series_id: int, observations: List[Tuple[str, float, Optional[str]]]):
    """Batch insert observations. observations = [(period, value, period_date), ...]"""
    if not observations:
        return 0

    rows = [(series_id, period, value, period_date) for period, value, period_date in observations]

    with conn.cursor() as cur:
        execute_values(cur, """
            INSERT INTO observations (series_id, period, value, period_date)
            VALUES %s
            ON CONFLICT (series_id, period) DO UPDATE SET
                value = EXCLUDED.value,
                period_date = EXCLUDED.period_date
        """, rows)
        inserted = cur.rowcount
        conn.commit()
        return inserted


def log_update(
    conn,
    entity_type: str,
    action: str,
    records_affected: int = 0,
    execution_time_ms: Optional[int] = None,
    provider_code: Optional[str] = None,
    dataset_code: Optional[str] = None,
    series_code: Optional[str] = None,
    error_message: Optional[str] = None,
    metadata: Optional[Dict] = None
):
    """Log update operation"""
    with conn.cursor() as cur:
        cur.execute("""
            INSERT INTO update_logs (
                provider_code, dataset_code, series_code, entity_type, action,
                records_affected, execution_time_ms, error_message, metadata
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            provider_code,
            dataset_code,
            series_code,
            entity_type,
            action,
            records_affected,
            execution_time_ms,
            error_message,
            Json(metadata) if metadata else None
        ))
        conn.commit()


def check_series_exists(conn, series_code: str) -> bool:
    """Check if series already exists"""
    with conn.cursor() as cur:
        cur.execute("SELECT 1 FROM series WHERE series_code = %s LIMIT 1", (series_code,))
        return cur.fetchone() is not None


def get_provider_id(conn, provider_code: str) -> Optional[int]:
    """Get provider ID by code"""
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM providers WHERE code = %s", (provider_code,))
        result = cur.fetchone()
        return result[0] if result else None
