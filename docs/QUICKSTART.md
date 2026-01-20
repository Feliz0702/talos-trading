# 🚀 快速開始指南

從零到運行只需 10 分鐘！

---

## ⚡ 超快速啟動（5分鐘）

```bash
# 1. 一鍵安裝
git clone <repo-url> && cd talos_crypto_v2
chmod +x setup.sh && ./setup.sh

# 2. 設置實盤 API
# 複製 API Key 到 .env

# 3. 啟動！
./run_paper.sh
```

---

## 📋 詳細步驟

### 步驟 1: 準備環境（2分鐘）

```bash
# 檢查 Python 版本（需要 3.11+）
python3 --version

# 克隆項目
git clone <your-repo-url>
cd talos_crypto_v2

# 運行安裝腳本
chmod +x setup.sh
./setup.sh
```

### 步驟 2: 獲取 API 密鑰（3分鐘）

#### Binance Futures（實盤）
1. 於 Binance 期貨頁面建立 API Key
2. 複製 API Key 和 Secret

#### Discord Bot（可選）
1. 訪問 https://discord.com/developers/applications
2. 「New Application」→ 輸入名稱
3. 「Bot」→「Add Bot」
4. 複製 Token
5. 「OAuth2」→「URL Generator」→ 勾選權限
6. 使用生成的 URL 邀請 Bot 到伺服器

### 步驟 3: 配置系統（2分鐘）

編輯 `.env` 文件：

```bash
nano .env
```

最少需要填寫：

```env
# 必填
BINANCE_FUTURES_API_KEY=your_testnet_key
BINANCE_FUTURES_API_SECRET=your_testnet_secret

# Discord（可選）
DISCORD_BOT_TOKEN=your_token
DISCORD_TRADING_CHANNEL=channel_id
```

### 步驟 4: 測試連接（1分鐘）

```bash
# 激活環境
\.venv\\Scripts\\Activate.ps1

# 測試 API
python3 << EOF
from src.futures.binance_futures_api import BinanceFuturesAPI
import os

api = BinanceFuturesAPI(
    api_key=os.getenv('BINANCE_FUTURES_API_KEY'),
    api_secret=os.getenv('BINANCE_FUTURES_API_SECRET'),
    testnet=False
)

print("✅ 測試連接...")
info = api.get_exchange_info()
print(f"✅ 成功！找到 {len(info['symbols'])} 個交易對")
EOF
```

### 步驟 5: 啟動系統（1分鐘）

```bash
# 模擬盤模式（推薦）
./run_paper.sh

# 或手動運行
python main.py --mode paper --log-level INFO
```

---

## 🎯 第一次使用檢查清單

- [ ] Python 3.11+ 已安裝
- [ ] 虛擬環境已創建
- [ ] 依賴已安裝（`pip list | grep pandas`）
- [ ] `.env` 文件已配置
- [ ] API 測試通過
- [ ] 日誌目錄已創建（`ls logs/`）
- [ ] 系統可以啟動

---

## 📊 驗證系統運行

### 查看日誌

```bash
# 實時查看
tail -f logs/trading_*.log

# 應該看到類似輸出：
# INFO - Trading system initialized in PAPER mode
# INFO - Initializing components...
# INFO - Connected to Binance Futures (XXX pairs)
```

### Discord Bot 測試

在 Discord 輸入：

```
!status
!help
!screen
```

### 查看進程

```bash
# 確認運行中
ps aux | grep python

# 查看資源使用
htop
```

---

## 🔧 常見問題快速修復

### 問題 1: 安裝依賴失敗

```bash
# 升級 pip
pip install --upgrade pip setuptools wheel

# 重新安裝
pip install -r requirements.txt --no-cache-dir
```

### 問題 2: API 連接錯誤

```bash
# 檢查環境變數
echo $BINANCE_FUTURES_API_KEY

# 檢查網路
ping api.binance.com

# 測試 API
curl https://testnet.binancefuture.com/fapi/v1/ping
```

### 問題 3: Discord Bot 無響應

```bash
# 檢查 Token
echo $DISCORD_BOT_TOKEN

# 確認 Bot 在線
# 在 Discord 查看 Bot 是否顯示「在線」狀態

# 檢查權限
# Bot 需要: Send Messages, Embed Links, Read Message History
```

### 問題 4: 日誌顯示錯誤

```bash
# 查看完整錯誤
grep ERROR logs/trading_*.log

# 查看最後 50 行
tail -50 logs/trading_*.log

# 啟用詳細日誌
python main.py --mode paper --log-level DEBUG
```

---

## 🎮 基本操作

### Discord 指令速查

```
!screen              # 手動篩選市場
!positions           # 查看持倉
!risk                # 檢查風險
!close BTC/USDT      # 平倉
!status              # 系統狀態
!help                # 幫助
```

### 系統命令

```bash
# 啟動模擬盤
./run_paper.sh

# 啟動實盤（謹慎！）
./run_real.sh

# 停止系統
Ctrl + C

# 查看日誌
tail -f logs/trading_$(date +%Y%m%d).log

# 重啟系統
./run_paper.sh
```

---

## 📈 下一步

### 1. 觀察系統運行（1週）

- 每天檢查 Discord 通知
- 查看日誌是否有錯誤
- 觀察篩選結果
- 了解系統邏輯

### 2. 調整參數（1週）

編輯 `config/config.yaml`:

```yaml
# 降低風險
trading:
  risk_per_trade: 0.005  # 從 1% 降到 0.5%
  max_daily_loss: 0.03   # 從 5% 降到 3%

# 更保守的篩選
screening:
  min_volume_24h: 10000000  # 提高到 $10M
  min_atr_percent: 2.0
  max_atr_percent: 10.0
```

### 3. 準備實盤（2週後）

確認以下條件：

- [ ] 模擬盤運行穩定 2週+
- [ ] 理解所有參數意義
- [ ] 熟悉風險管理
- [ ] 測試過緊急平倉
- [ ] 準備好承擔損失

然後：

```bash
# 1. 修改 .env
BINANCE_TESTNET=false
TRADING_MODE=real

# 2. 使用實際 API Key
BINANCE_FUTURES_API_KEY=real_key
BINANCE_FUTURES_API_SECRET=real_secret

# 3. 小額啟動（$100）
./run_real.sh
```

---

## 🆘 需要幫助？

### 文檔

- 完整文檔: [README.md](README.md)
- API 參考: [docs/API.md](docs/API.md)
- 配置說明: [docs/CONFIG.md](docs/CONFIG.md)

### 社群

- GitHub Issues: 報告問題
- Discord: 即時討論
- Email: 技術支援

### 調試技巧

```bash
# 1. 啟用詳細日誌
python main.py --log-level DEBUG

# 2. 測試單個模塊
python -m src.core.unified_screener

# 3. 運行測試
pytest tests/ -v

# 4. 檢查系統資源
top
df -h
free -h
```

---

## ⚠️ 重要提醒

### ❌ 不要做的事

- ❌ 不要在實盤未測試就使用
- ❌ 不要投入超過能承受的資金
- ❌ 不要分享 API 密鑰
- ❌ 不要忽視風險警告
- ❌ 不要使用過高槓桿

### ✅ 應該做的事

- ✅ 先用測試網充分測試
- ✅ 模擬盤至少運行 2週
- ✅ 實盤從小額開始（$100）
- ✅ 設置嚴格止損
- ✅ 定期檢查日誌
- ✅ 備份重要數據

---

## 🎓 學習資源

### 交易策略

- 海龜交易法則
- 趨勢跟隨策略
- 風險管理原則

### 技術文檔

- Binance API 文檔
- Discord.py 教程
- Python 最佳實踐

### 推薦閱讀

- 《海龜交易法則》
- 《交易心理分析》
- 《算法交易》

---

**準備好了嗎？開始你的交易之旅！🚀**

記住：謹慎、測試、學習！
