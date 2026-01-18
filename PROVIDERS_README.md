# Provider Orchestrator

Hệ thống chạy 102 macro data providers với concurrent limit.

## 📋 Danh sách Providers

Có tổng cộng **102 providers** từ khắp nơi trên thế giới:

- **Central Banks (25)**: FED, ECB, BOE, BOJ, PBOC, SNB, RBA, BOC, etc.
- **International Organizations (15)**: IMF, World Bank, BIS, OECD, WTO, etc.
- **Statistical Offices - Europe (15)**: Eurostat, Destatis, INSEE, ISTAT, etc.
- **Statistical Offices - Americas (9)**: BLS, BEA, Census, StatCan, INEGI, etc.
- **Statistical Offices - Asia (12)**: Stats JP, NBS China, MOSPI India, etc.
- **Statistical Offices - Oceania & Africa (6)**: ABS, Stats NZ, Stats SA, etc.
- **Data Providers (8)**: FRED, Bloomberg, Refinitiv, Trading Economics, etc.
- **Commodity & Energy (6)**: EIA, IEA, OPEC, USDA, etc.
- **Research Institutions (6)**: NBER, CEPR, Bruegel, IIF, etc.

## 🚀 Cách sử dụng

### 1. Liệt kê tất cả providers

```bash
python3 run_all_providers.py --list
```

### 2. Chạy tất cả providers (5 concurrent)

```bash
python3 run_all_providers.py
```

Mặc định chạy 5 providers cùng lúc. Khi nào xong provider nào thì tự động chạy provider tiếp theo.

### 3. Tùy chỉnh số lượng concurrent workers

```bash
# Chạy 10 providers cùng lúc
python3 run_all_providers.py --workers 10

# Chạy 3 providers cùng lúc
python3 run_all_providers.py --workers 3

# Chạy 1 provider tại một thời điểm (sequential)
python3 run_all_providers.py --workers 1
```

### 4. Chạy một provider cụ thể

```bash
# Chỉ chạy ECB
python3 run_all_providers.py --provider ECB

# Chỉ chạy IMF
python3 run_all_providers.py --provider IMF
```

### 5. Chạy provider riêng lẻ

```bash
# Chạy ECB provider độc lập
cd providers
python3 ecb.py

# Hoặc từ thư mục root
python3 providers/ecb.py
```

## 📊 Log files

Mỗi provider tạo log file riêng:
- `orchestrator.log` - Log của orchestrator
- `ecb_pipeline.log` - Log của ECB provider
- `imf_pipeline.log` - Log của IMF provider
- ... (tương tự cho các providers khác)

## 🔧 Tạo providers mới

Nếu muốn thêm providers:

```bash
# Edit danh sách PROVIDERS trong generate_providers.py
# Thêm provider mới vào list:
# ("PROVIDER_CODE", "Provider Name", "https://website.com/", "Region")

# Sau đó chạy lại script
python3 generate_providers.py
```

## ⚙️ Cấu hình

Các providers đều sử dụng cấu hình chung:
- Database config trong `.env` file
- Filter: Chỉ lấy dữ liệu US, CN, Europe
- Period: >= 2025-01-01
- Value: Chỉ lấy giá trị hợp lệ (không null/0/NaN)

## 📝 Ghi chú

- ECB provider đã được implement đầy đủ
- Các providers khác là templates, cần implement API calls
- Timeout mỗi provider: 1 giờ
- Sử dụng ProcessPoolExecutor để chạy parallel
- Tự động retry khi fail (nếu cần implement)

## 🎯 Ví dụ output

```
================================================================================
Provider Orchestrator - Starting
================================================================================
Found 102 provider(s) to run
Max concurrent workers: 5

▶ Starting ECB...
▶ Starting IMF...
▶ Starting BIS...
▶ Starting OECD...
▶ Starting FRED...
✓ ECB completed successfully (45.23s)
▶ Starting WORLDBANK...
✓ IMF completed successfully (38.12s)
▶ Starting FED...
...

================================================================================
Provider Orchestrator - Completed
================================================================================
Total providers: 102
Success: 95
Failed: 7
Total duration: 856.34s (14.27 minutes)
```
