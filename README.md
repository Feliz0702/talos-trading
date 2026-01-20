# Talos Crypto Trading System v2.0

以 Python 實作的加密貨幣（Binance Futures）交易/監控系統，提供：

- 市場篩選（Screener）
- 策略訊號產生（Strategy）
- 風險管理與強平監控（Risk / Liquidation Monitor）
- Discord 通知（可選）
- Streamlit Dashboard（可選）

> 建議先使用 **paper 模式** 測試（paper/real 都連實盤；差別在 paper 不下真單）。

---

## 系統需求

- Windows 10/11（PowerShell）
- Python（建議 3.11+）
- 已建立虛擬環境：本專案預設使用 `.venv`

---

## 安裝與啟動（Windows / PowerShell）

### 1) 進入專案目錄

```powershell
# 請在 PowerShell 進入此資料夾
C:\塔羅斯加密貨幣交易系統\talos_crypto_v2
```

### 2) 啟用虛擬環境

```powershell
.\.venv\Scripts\Activate.ps1
```

看到 `(.venv)` 代表成功。

> Linux/Mac 用法的 `source venv/bin/activate` 在 PowerShell 會失敗，屬正常現象。

### 3) 安裝依賴

```powershell
pip install -r requirements.txt
```

---

## 環境變數（.env）設定

### 1) 建立 `.env`

```powershell
Copy-Item .env.example .env
```

### 2) 必填變數

`.env` 至少需要：

```env
BINANCE_FUTURES_API_KEY=your_futures_api_key_here
BINANCE_FUTURES_API_SECRET=your_futures_api_secret_here
LOG_LEVEL=INFO
TRADING_MODE=paper
```

### 3) 現貨 API（可選）

```env
BINANCE_SPOT_API_KEY=your_spot_api_key_here
BINANCE_SPOT_API_SECRET=your_spot_api_secret_here
```

### 4) Discord（可選）

```env
DISCORD_BOT_TOKEN=your_discord_bot_token_here
DISCORD_TRADING_CHANNEL=123456789012345678
DISCORD_SCREENING_CHANNEL=123456789012345678
DISCORD_SYSTEM_CHANNEL=123456789012345678
```

注意：
- `DISCORD_BOT_TOKEN` 應為 **Bot Token**（Discord Developer Portal 產生）。
- `webhooks/...` URL 不等於 Bot Token。

### 安全提醒（非常重要）

- 不要把真實金鑰寫進 `.env.example`。
- 不要提交 `.env` 到 Git。
- 若金鑰曾曝光（貼到聊天、截圖、傳到公開倉庫），請立刻旋轉/重建金鑰。

---

## 測試 API 連線（不下單）

在專案根目錄執行：

```powershell
python -c "from dotenv import load_dotenv; load_dotenv(); import os; from src.futures.binance_futures_api import BinanceFuturesAPI; api=BinanceFuturesAPI(api_key=os.getenv('BINANCE_FUTURES_API_KEY',''), api_secret=os.getenv('BINANCE_FUTURES_API_SECRET',''), testnet=False); info=api.get_exchange_info(); print('[OK] pairs=', len(info['symbols']))"
```

測試「需要簽名」的帳戶 API（可檢查 key 權限/IP）：

```powershell
python -c "from dotenv import load_dotenv; load_dotenv(override=True); import os; from src.futures.binance_futures_api import BinanceFuturesAPI; api=BinanceFuturesAPI(api_key=os.getenv('BINANCE_FUTURES_API_KEY',''), api_secret=os.getenv('BINANCE_FUTURES_API_SECRET',''), testnet=False); a=api.get_account_info(); print('[OK] account ok, keys=', list(a.keys())[:5])"
```

---

## 啟動主程式

### Paper 模式（建議先用）

```powershell
python main.py --mode paper --log-level INFO
```

`paper` 模式：連實盤，但不下真單（模擬下單）。

### Real 模式（高風險，請謹慎）

```powershell
python main.py --mode real --log-level INFO
```

`real` 模式：連實盤，會下真單。

> Real 模式會要求你輸入 `yes` 二次確認。

---

## 啟動 Dashboard（可選）

```powershell
streamlit run dashboard.py
```

預設網址：

- http://localhost:8501

---

## 常見問題排查

### 1) `401` / `API-key format invalid`

可能原因：

- `.env` 的 key/secret 貼錯（含空白、換行、把 Secret 放到 Key、或貼到錯的欄位）。


建議作法：

- 確認 API key 已啟用、權限足夠，且沒有被 IP 白名單限制擋掉。

### 2) Windows 輸出編碼錯誤（emoji / CP950）

若你在終端機看到亂碼或編碼錯誤：

```powershell
$env:PYTHONIOENCODING="utf-8"
```

或改用 Windows Terminal / PowerShell（通常比舊 CMD 友善）。

---

## 專案結構（快速導覽）

- `main.py`: 主程式入口
- `src/futures/binance_futures_api.py`: Binance Futures API 包裝
- `dashboard.py`: Streamlit Dashboard
- `config/`: 主要配置
- `logs/`: 系統日誌

---

## 免責聲明

本專案僅供研究與教育用途。加密貨幣交易風險極高，請自行承擔所有損益。
