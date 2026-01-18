# Macro Data Pipeline - PostgreSQL

Pipeline crawl dữ liệu macro từ nhiều nguồn (ECB, IMF, World Bank, ...) và lưu vào PostgreSQL.

## Kiến trúc

```
project/
├── db/
│   ├── schema.sql          # PostgreSQL schema
│   └── postgres.py         # Connection pool + CRUD
├── utils/
│   ├── validators.py       # Lọc null/0/NaN/empty
│   ├── time_utils.py       # Parse period, filter >= 2025
│   └── sdmx_parser.py      # Parse SDMX dimensions
├── providers/
│   ├── ecb.py             # European Central Bank (CHẠY ĐỘC LẬP)
│   ├── imf.py             # International Monetary Fund
│   └── worldbank.py       # World Bank
└── requirements.txt
```

## Nguyên tắc thiết kế

### 1. Mỗi provider = 1 file Python độc lập

Mỗi file trong `providers/` có thể chạy riêng:

```bash
python providers/ecb.py
python providers/imf.py
python providers/worldbank.py
```

### 2. Chỉ lưu dữ liệu hợp lệ

**KHÔNG lưu** nếu:
- `value` là: `NULL`, `0`, `"NaN"`, chuỗi rỗng
- `period` < 2025-01-01

**CHỈ lưu** nếu:
- Khu vực: **US, China, Europe** (EU/EA/individual countries)
- Period: **>= 2025-01-01**
- Value: **hợp lệ** (không null/0/NaN)

### 3. Idempotent

Chạy lại nhiều lần **KHÔNG bị trùng dữ liệu** (dùng `UPSERT`).

### 4. Streaming insert

Insert theo batch nhỏ (100-500 rows), không load hết vào RAM.

### 5. Logging đầy đủ

Mọi thao tác ghi vào bảng `update_logs`.

## Cài đặt

### 1. Cài PostgreSQL

```bash
# macOS
brew install postgresql@16
brew services start postgresql@16

# Ubuntu
sudo apt update
sudo apt install postgresql postgresql-contrib
sudo systemctl start postgresql
```

### 2. Tạo database

```bash
psql -U postgres
CREATE DATABASE macro_data;
\q
```

### 3. Cài dependencies

```bash
pip install -r requirements.txt
```

### 4. Cấu hình database

Copy `.env.example` thành `.env` và cập nhật:

```bash
cp .env.example .env
```

Sửa file `.env`:

```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=macro_data
DB_USER=postgres
DB_PASSWORD=your_password
```

## Chạy pipeline

### 1. Tạo bảng (chạy 1 lần đầu)

```bash
psql -U postgres -d macro_data -f db/schema.sql
```

Hoặc để code tự tạo:

```python
from db.postgres import initialize_database
initialize_database()
```

### 2. Chạy provider riêng lẻ

```bash
# Chạy ECB
python providers/ecb.py

# Chạy IMF
python providers/imf.py

# Chạy World Bank
python providers/worldbank.py
```

### 3. Kiểm tra dữ liệu

```sql
-- Xem tổng quan
SELECT * FROM v_update_summary;

-- Xem coverage theo quốc gia
SELECT * FROM v_country_coverage;

-- Xem coverage theo category
SELECT * FROM v_category_coverage;

-- Xem series
SELECT * FROM v_series_full LIMIT 10;

-- Xem observations
SELECT
    s.series_code,
    s.country_code,
    s.category,
    o.period,
    o.value
FROM observations o
JOIN series s ON o.series_id = s.id
ORDER BY o.period_date DESC
LIMIT 100;
```

## Schema

### Bảng chính

1. **providers**: Data providers (ECB, IMF, ...)
2. **datasets**: Datasets từ mỗi provider
3. **series**: Time series metadata
4. **series_dimensions**: SDMX dimensions
5. **observations**: Time series data (>= 2025)
6. **update_logs**: Audit log

### Views

- `v_series_full`: Series với đầy đủ metadata
- `v_latest_observations`: Observation mới nhất cho mỗi series
- `v_series_stats`: Thống kê series
- `v_update_summary`: Tổng hợp logs
- `v_country_coverage`: Coverage theo quốc gia
- `v_category_coverage`: Coverage theo category

## Thêm provider mới

Tạo file `providers/your_provider.py` theo template:

```python
#!/usr/bin/env python3
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from db.postgres import *
from utils.validators import *
from utils.time_utils import *
from utils.sdmx_parser import *

PROVIDER_CODE = 'YOUR_CODE'
PROVIDER_NAME = 'Your Provider Name'

def main():
    initialize_database()

    with get_db_connection() as conn:
        # 1. Upsert provider
        provider_id = upsert_provider(conn, PROVIDER_CODE, PROVIDER_NAME)

        # 2. Crawl datasets
        datasets = fetch_your_datasets()

        for dataset in datasets:
            # 3. Insert dataset
            dataset_id = upsert_dataset(conn, provider_id, dataset['code'], dataset['name'])

            # 4. Crawl series
            series_list = fetch_your_series(dataset['code'])

            for series_info in series_list:
                # 5. Insert series
                series_id = upsert_series(conn, dataset_id, series_info['code'], ...)

                # 6. Insert dimensions
                insert_series_dimensions(conn, series_id, series_info['dimensions'])

                # 7. Crawl observations
                observations = fetch_your_observations(series_info['code'])

                # 8. Filter và insert observations
                valid_obs = []
                for obs in observations:
                    if not is_period_valid(obs['period']):
                        continue
                    value = clean_value(obs['value'])
                    if value is None:
                        continue
                    period_date = parse_period(obs['period'])
                    valid_obs.append((obs['period'], value, period_date.isoformat()))

                batch_insert_observations(conn, series_id, valid_obs)

if __name__ == '__main__':
    main()
```

## Troubleshooting

### Lỗi connection

```bash
# Check PostgreSQL running
pg_isready

# Restart PostgreSQL
brew services restart postgresql@16
```

### Lỗi permission

```sql
-- Grant permissions
GRANT ALL PRIVILEGES ON DATABASE macro_data TO your_user;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO your_user;
```

### Xóa dữ liệu cũ

```sql
-- Xóa observations
TRUNCATE observations CASCADE;

-- Xóa toàn bộ
TRUNCATE providers CASCADE;
```

## Performance tuning

### Tối ưu batch size

```python
BATCH_SIZE = 500  # Tăng nếu RAM đủ, giảm nếu bị OOM
```

### Parallel workers

```bash
# Chạy nhiều provider song song
python providers/ecb.py &
python providers/imf.py &
python providers/worldbank.py &
wait
```

### Index optimization

```sql
-- Thêm index nếu query chậm
CREATE INDEX idx_custom ON observations(series_id, period_date);
```
