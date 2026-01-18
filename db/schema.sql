-- ============================================
-- PostgreSQL Schema for Macro Data Pipeline
-- ============================================

-- Drop existing tables (careful in production!)
DROP TABLE IF EXISTS update_logs CASCADE;
DROP TABLE IF EXISTS observations CASCADE;
DROP TABLE IF EXISTS series_dimensions CASCADE;
DROP TABLE IF EXISTS series CASCADE;
DROP TABLE IF EXISTS datasets CASCADE;
DROP TABLE IF EXISTS providers CASCADE;

-- ============================================
-- 1. Providers
-- ============================================
CREATE TABLE providers (
    id SERIAL PRIMARY KEY,
    code VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    website VARCHAR(500),
    description TEXT,
    region VARCHAR(100),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_providers_code ON providers(code);

-- ============================================
-- 2. Datasets
-- ============================================
CREATE TABLE datasets (
    id SERIAL PRIMARY KEY,
    provider_id INTEGER NOT NULL REFERENCES providers(id) ON DELETE CASCADE,
    code VARCHAR(100) NOT NULL,
    name VARCHAR(500),
    description TEXT,
    category VARCHAR(100),
    frequency VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(provider_id, code)
);

CREATE INDEX idx_datasets_provider ON datasets(provider_id);
CREATE INDEX idx_datasets_code ON datasets(code);
CREATE INDEX idx_datasets_category ON datasets(category);

-- ============================================
-- 3. Series
-- ============================================
CREATE TABLE series (
    id SERIAL PRIMARY KEY,
    dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    series_code VARCHAR(255) UNIQUE NOT NULL,
    series_name TEXT,
    country_code VARCHAR(10),
    country_name VARCHAR(100),
    region VARCHAR(50),
    indicator_code VARCHAR(100),
    indicator_name TEXT,
    category VARCHAR(50),
    unit VARCHAR(100),
    frequency VARCHAR(20),
    start_period VARCHAR(50),
    end_period VARCHAR(50),
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_series_dataset ON series(dataset_id);
CREATE INDEX idx_series_code ON series(series_code);
CREATE INDEX idx_series_country ON series(country_code);
CREATE INDEX idx_series_category ON series(category);
CREATE INDEX idx_series_region ON series(region);
CREATE INDEX idx_series_metadata ON series USING GIN(metadata);

-- ============================================
-- 4. Series Dimensions (SDMX dimensions)
-- ============================================
CREATE TABLE series_dimensions (
    id SERIAL PRIMARY KEY,
    series_id INTEGER NOT NULL REFERENCES series(id) ON DELETE CASCADE,
    dimension_name VARCHAR(100) NOT NULL,
    dimension_value VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_dimensions_series ON series_dimensions(series_id);
CREATE INDEX idx_dimensions_name ON series_dimensions(dimension_name);
CREATE INDEX idx_dimensions_value ON series_dimensions(dimension_value);
CREATE UNIQUE INDEX idx_dimensions_unique ON series_dimensions(series_id, dimension_name, dimension_value);

-- ============================================
-- 5. Observations (Time series data)
-- ============================================
CREATE TABLE observations (
    id BIGSERIAL PRIMARY KEY,
    series_id INTEGER NOT NULL REFERENCES series(id) ON DELETE CASCADE,
    period VARCHAR(50) NOT NULL,
    value DOUBLE PRECISION NOT NULL,
    period_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(series_id, period)
);

CREATE INDEX idx_observations_series ON observations(series_id);
CREATE INDEX idx_observations_period ON observations(period);
CREATE INDEX idx_observations_period_date ON observations(period_date);
CREATE INDEX idx_observations_value ON observations(value);

-- ============================================
-- 6. Update Logs
-- ============================================
CREATE TABLE update_logs (
    id BIGSERIAL PRIMARY KEY,
    provider_code VARCHAR(50),
    dataset_code VARCHAR(100),
    series_code VARCHAR(255),
    entity_type VARCHAR(50) NOT NULL, -- provider, dataset, series, observation
    action VARCHAR(50) NOT NULL, -- created, updated, skipped, error
    records_affected INTEGER DEFAULT 0,
    execution_time_ms INTEGER,
    error_message TEXT,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_logs_provider ON update_logs(provider_code);
CREATE INDEX idx_logs_dataset ON update_logs(dataset_code);
CREATE INDEX idx_logs_series ON update_logs(series_code);
CREATE INDEX idx_logs_entity ON update_logs(entity_type);
CREATE INDEX idx_logs_action ON update_logs(action);
CREATE INDEX idx_logs_created ON update_logs(created_at);

-- ============================================
-- Views
-- ============================================

-- View: Series with full metadata
CREATE OR REPLACE VIEW v_series_full AS
SELECT
    s.id,
    s.series_code,
    s.series_name,
    s.country_code,
    s.country_name,
    s.region,
    s.indicator_code,
    s.indicator_name,
    s.category,
    s.unit,
    s.frequency,
    s.start_period,
    s.end_period,
    d.code as dataset_code,
    d.name as dataset_name,
    p.code as provider_code,
    p.name as provider_name,
    s.metadata,
    s.created_at,
    s.updated_at
FROM series s
JOIN datasets d ON s.dataset_id = d.id
JOIN providers p ON d.provider_id = p.id;

-- View: Latest observations per series
CREATE OR REPLACE VIEW v_latest_observations AS
SELECT DISTINCT ON (series_id)
    series_id,
    period,
    value,
    period_date,
    created_at
FROM observations
ORDER BY series_id, period_date DESC NULLS LAST, period DESC;

-- View: Series statistics
CREATE OR REPLACE VIEW v_series_stats AS
SELECT
    s.id as series_id,
    s.series_code,
    s.series_name,
    s.country_code,
    s.category,
    COUNT(o.id) as observation_count,
    MIN(o.value) as min_value,
    MAX(o.value) as max_value,
    AVG(o.value) as avg_value,
    MIN(o.period_date) as earliest_date,
    MAX(o.period_date) as latest_date
FROM series s
LEFT JOIN observations o ON s.id = o.series_id
GROUP BY s.id, s.series_code, s.series_name, s.country_code, s.category;

-- View: Update logs summary
CREATE OR REPLACE VIEW v_update_summary AS
SELECT
    provider_code,
    entity_type,
    action,
    COUNT(*) as count,
    SUM(records_affected) as total_records,
    AVG(execution_time_ms) as avg_execution_time_ms,
    MAX(created_at) as last_update
FROM update_logs
GROUP BY provider_code, entity_type, action
ORDER BY provider_code, entity_type, action;

-- View: Data coverage by country
CREATE OR REPLACE VIEW v_country_coverage AS
SELECT
    s.country_code,
    s.country_name,
    s.region,
    COUNT(DISTINCT s.id) as series_count,
    COUNT(DISTINCT s.category) as categories_count,
    COUNT(o.id) as observations_count,
    MIN(o.period_date) as earliest_data,
    MAX(o.period_date) as latest_data
FROM series s
LEFT JOIN observations o ON s.id = o.series_id
WHERE s.country_code IS NOT NULL
GROUP BY s.country_code, s.country_name, s.region
ORDER BY observations_count DESC;

-- View: Data coverage by category
CREATE OR REPLACE VIEW v_category_coverage AS
SELECT
    s.category,
    s.country_code,
    COUNT(DISTINCT s.id) as series_count,
    COUNT(o.id) as observations_count,
    MIN(o.period_date) as earliest_data,
    MAX(o.period_date) as latest_data
FROM series s
LEFT JOIN observations o ON s.id = o.series_id
WHERE s.category IS NOT NULL
GROUP BY s.category, s.country_code
ORDER BY s.category, observations_count DESC;

COMMENT ON TABLE providers IS 'Data providers (ECB, IMF, World Bank, etc.)';
COMMENT ON TABLE datasets IS 'Datasets from each provider';
COMMENT ON TABLE series IS 'Time series metadata';
COMMENT ON TABLE series_dimensions IS 'SDMX dimensions for each series';
COMMENT ON TABLE observations IS 'Time series observations (>= 2025 only)';
COMMENT ON TABLE update_logs IS 'Audit log for all data operations';
