# 🔧 快速修復指南

## 主要修復內容

### 1. ✅ API配置簡化
**問題**: 原本分開現貨/期貨API金鑰太複雜  
**解決**: 統一使用一組金鑰，根據 `BINANCE_TESTNET` 切換模式

```bash
# 舊版 (.env)
BINANCE_FUTURES_API_KEY=...
BINANCE_FUTURES_API_SECRET=...
BINANCE_SPOT_API_KEY=...
BINANCE_SPOT_API_SECRET=...

# 新版 (.env) - 簡化！
BINANCE_API_KEY=your_key_here
BINANCE_API_SECRET=your_secret_here
BINANCE_TESTNET=true  # true=測試網, false=實盤
```

### 2. ✅ Windows編碼問題
**問題**: Windows CMD使用CP950，不支援emoji  
**解決**: 移除所有emoji，使用純文字標記

```python
# 舊版
logger.info("✅ 連接成功")
logger.error("❌ 連接失敗")

# 新版
logger.info("[OK] 連接成功")
logger.error("[ERROR] 連接失敗")
```

### 3. ✅ 網路連線改進
**問題**: 網路不穩定導致DNS解析失敗  
**解決**: 添加自動重試機制

```python
# 新增重試設置
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

retry_strategy = Retry(
    total=3,
    backoff_factor=1,
    status_forcelist=[429, 500, 502, 503, 504],
)
```

---

## 🚀 立即修復步驟

### Step 1: 更新 .env 文件

```bash
# 1. 刪除舊的 .env
rm .env

# 2. 複製新範本
cp .env.example .env

# 3. 編輯填入你的金鑰
nano .env
```

填入內容：
```bash
BINANCE_API_KEY=your_testnet_api_key
BINANCE_API_SECRET=your_testnet_api_secret
BINANCE_TESTNET=true
LOG_LEVEL=INFO
```

### Step 2: 更新 API 文件

將 `src/futures/binance_futures_api.py` 替換為修復版：

```python
# 新的初始化方式
api = BinanceFuturesAPI(
    api_key=os.getenv('BINANCE_API_KEY'),
    api_secret=os.getenv('BINANCE_API_SECRET'),
    is_testnet=True  # True=測試網, False=實盤
)
```

### Step 3: 更新主程式

將 `main.py` 替換為修復版

### Step 4: 測試連接

```bash
# 激活環境
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# 測試 API
python -c "
from src.futures.binance_futures_api import BinanceFuturesAPI
import os
from dotenv import load_dotenv

load_dotenv()

api = BinanceFuturesAPI(
    api_key=os.getenv('BINANCE_API_KEY'),
    api_secret=os.getenv('BINANCE_API_SECRET'),
    is_testnet=True
)

info = api.get_exchange_info()
print(f'[OK] 連接成功！交易對數量: {len(info[\"symbols\"])}')
"
```

---

## 📋 完整檢查清單

### 環境配置
- [ ] `.env` 文件已更新
- [ ] `BINANCE_API_KEY` 已填入
- [ ] `BINANCE_API_SECRET` 已填入
- [ ] `BINANCE_TESTNET=true` 已設置

### 文件更新
- [ ] `binance_futures_api.py` 已更新
- [ ] `main.py` 已更新
- [ ] `.env.example` 已更新

### 測試驗證
- [ ] API連接測試通過
- [ ] 日誌正常輸出（無編碼錯誤）
- [ ] 可以獲取市場數據

---

## 🔍 常見問題排查

### 問題1: 仍然出現編碼錯誤

```bash
# 解決方案: 設置環境變數
set PYTHONIOENCODING=utf-8  # Windows CMD
$env:PYTHONIOENCODING="utf-8"  # Windows PowerShell
export PYTHONIOENCODING=utf-8  # Linux/Mac

# 或在代碼開頭添加
import sys
sys.stdout.reconfigure(encoding='utf-8')
```

### 問題2: DNS解析失敗

```python
# 檢查網路連接
import socket
try:
    socket.gethostbyname('fapi.binance.com')
    print("[OK] DNS解析正常")
except:
    print("[ERROR] DNS解析失敗，請檢查網路")
```

解決方案：
1. 檢查防火牆設置
2. 嘗試使用VPN
3. 修改DNS為 8.8.8.8 或 1.1.1.1

### 問題3: API金鑰錯誤

```bash
# 檢查環境變數
python -c "import os; from dotenv import load_dotenv; load_dotenv(); print('API Key:', os.getenv('BINANCE_API_KEY')[:10] + '...')"
```

確保：
1. `.env` 文件在專案根目錄
2. 金鑰沒有空格或換行
3. 金鑰來自正確的來源（測試網/實盤）

---

## 🎯 驗證成功標準

運行以下命令應該看到：

```bash
python main.py --mode paper

# 預期輸出:
# [OK] Environment variables loaded from .env
# [INIT] Trading system initialized in PAPER mode
# [INIT] Initializing components...
# [TESTNET MODE] 使用測試網
# [OK] Connected to Binance Futures (XXX pairs)
# [OK] All components initialized successfully
```

---

## 📞 仍然有問題？

### 詳細日誌

```bash
# 啟用DEBUG模式
python main.py --mode paper --log-level DEBUG

# 查看完整錯誤
tail -f logs/trading_*.log
```

### 手動測試每個組件

```bash
# 測試 API
python -m src.futures.binance_futures_api

# 測試篩選器
python -m src.core.unified_screener

# 測試策略
python -m src.core.ai_turtle_strategy
```

### 聯繫支援

提供以下信息：
1. 完整錯誤訊息
2. Python版本 (`python --version`)
3. 作業系統版本
4. `.env` 配置（隱藏金鑰）
5. `logs/trading_*.log` 最後50行

---

**修復完成後，系統應該可以正常運行！** 🎉
