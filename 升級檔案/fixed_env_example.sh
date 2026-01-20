# ============================================
# Talos Crypto Trading System v2.0
# 環境變數配置 - 簡化版
# ============================================

# ========== 系統設置 ==========
# 運行模式: paper (模擬) 或 real (實盤)
TRADING_MODE=paper

# 是否使用測試網 (true/false)
# true = 測試網（推薦先測試）
# false = 實盤（謹慎使用！）
BINANCE_TESTNET=true

# 日誌級別: DEBUG, INFO, WARNING, ERROR
LOG_LEVEL=INFO

# ========== Binance API（合併現貨+期貨）==========
# 注意：同一組 API Key 可用於現貨和期貨
# 測試網註冊: https://testnet.binancefuture.com

BINANCE_API_KEY=your_api_key_here
BINANCE_API_SECRET=your_api_secret_here

# ========== Discord Bot（可選）==========
# Bot Token（從 Discord Developer Portal 獲取）
DISCORD_BOT_TOKEN=

# 頻道 ID（右鍵頻道 -> 複製ID）
DISCORD_TRADING_CHANNEL=
DISCORD_SCREENING_CHANNEL=
DISCORD_SYSTEM_CHANNEL=

# ========== 風險管理 ==========
# 自動平倉（強平風險時）
AUTO_CLOSE_ON_LIQUIDATION_RISK=true

# 最大每日虧損百分比
MAX_DAILY_LOSS_PERCENT=5.0

# 最大槓桿倍數
MAX_LEVERAGE=10.0

# ========== 通知設置 ==========
ENABLE_DISCORD_NOTIFICATIONS=true

# ============================================
# 快速開始指南:
# ============================================
# 1. 複製此文件為 .env
# 2. 訪問 https://testnet.binancefuture.com
# 3. 使用 GitHub 登入
# 4. 生成 API Key
# 5. 複製 API Key 和 Secret 到上面
# 6. 保存文件
# 7. 運行: python main.py --mode paper
# ============================================

# ============================================
# 安全提示:
# ============================================
# - 務必先使用測試網（BINANCE_TESTNET=true）
# - 測試網至少運行 1-2 週
# - 實盤從小額開始（$100）
# - 永遠不要分享你的 API 密鑰
# - 設置 IP 白名單（在 Binance）
# - 啟用 2FA 雙重驗證
# ============================================
