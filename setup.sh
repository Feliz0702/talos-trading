#!/bin/bash
# ============================================
# Talos Crypto Trading System v2.0
# 快速安裝腳本
# ============================================

set -e  # 遇到錯誤立即退出

echo "============================================"
echo "Talos Crypto Trading System v2.0"
echo "快速安裝程序"
echo "============================================"
echo ""

# 檢查 Python 版本
echo "📋 檢查 Python 版本..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
required_version="3.11.0"

if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 未安裝"
    echo "請安裝 Python 3.11 或更高版本"
    exit 1
fi

echo "✅ Python 版本: $python_version"
echo ""

# 創建虛擬環境
echo "📦 創建虛擬環境..."
if [ -d "venv" ]; then
    echo "⚠️  虛擬環境已存在，跳過創建"
else
    python3 -m venv venv
    echo "✅ 虛擬環境創建完成"
fi
echo ""

# 激活虛擬環境
echo "🔌 激活虛擬環境..."
source venv/bin/activate
echo "✅ 虛擬環境已激活"
echo ""

# 升級 pip
echo "⬆️  升級 pip..."
pip install --upgrade pip setuptools wheel
echo "✅ pip 升級完成"
echo ""

# 安裝依賴
echo "📥 安裝依賴套件..."
echo "這可能需要幾分鐘..."
pip install -r requirements.txt

if [ $? -eq 0 ]; then
    echo "✅ 依賴套件安裝完成"
else
    echo "❌ 依賴安裝失敗"
    exit 1
fi
echo ""

# 創建必要目錄
echo "📁 創建項目目錄..."
mkdir -p data/historical
mkdir -p data/models
mkdir -p data/backups
mkdir -p data/sqlite
mkdir -p models
mkdir -p logs
mkdir -p config
mkdir -p notebooks

echo "✅ 目錄創建完成"
echo ""

# 複製配置文件
echo "⚙️  設置配置文件..."
if [ ! -f ".env" ]; then
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo "✅ .env 文件已創建（從 .env.example 複製）"
        echo "⚠️  請編輯 .env 文件並填入你的 API 密鑰"
    else
        echo "❌ .env.example 文件不存在"
    fi
else
    echo "⚠️  .env 文件已存在，跳過創建"
fi
echo ""

# 檢查配置文件
if [ ! -f "config/config.yaml" ]; then
    echo "⚠️  config/config.yaml 不存在"
    echo "請確保配置文件存在"
fi
echo ""

# 創建 .gitignore
echo "🔒 創建 .gitignore..."
cat > .gitignore << 'EOF'
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
venv/
env/
ENV/

# 環境變數
.env
.env.local

# 日誌
logs/
*.log

# 數據
data/
*.db
*.sqlite
*.sqlite3

# 模型
models/*.pkl
models/*.h5
models/*.pt

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# 備份
backups/
*.bak

# 測試
.coverage
htmlcov/
.pytest_cache/
EOF

echo "✅ .gitignore 創建完成"
echo ""

# 測試導入
echo "🧪 測試核心模塊..."
python3 << 'PYEOF'
import sys
try:
    import pandas
    import numpy
    import sklearn
    import discord
    import requests
    import yaml
    print("✅ 核心模塊導入成功")
except ImportError as e:
    print(f"❌ 模塊導入失敗: {e}")
    sys.exit(1)
PYEOF

if [ $? -ne 0 ]; then
    echo "❌ 模塊測試失敗"
    exit 1
fi
echo ""

# 創建啟動腳本
echo "🚀 創建啟動腳本..."

# 模擬盤啟動腳本
cat > run_paper.sh << 'EOF'
#!/bin/bash
source venv/bin/activate
python main.py --mode paper --log-level INFO
EOF
chmod +x run_paper.sh

# 實盤啟動腳本
cat > run_real.sh << 'EOF'
#!/bin/bash
source venv/bin/activate
python main.py --mode real --log-level INFO
EOF
chmod +x run_real.sh

# 測試腳本
cat > run_test.sh << 'EOF'
#!/bin/bash
source venv/bin/activate
pytest tests/ -v --cov=src
EOF
chmod +x run_test.sh

echo "✅ 啟動腳本創建完成"
echo ""

# 顯示下一步
echo "============================================"
echo "✅ 安裝完成！"
echo "============================================"
echo ""
echo "📝 下一步操作:"
echo ""
echo "1. 編輯 .env 文件，填入你的 API 密鑰:"
echo "   nano .env"
echo ""
echo "2. 檢查配置文件:"
echo "   nano config/config.yaml"
echo ""
echo "3. 測試 API 連接:"
echo "   source venv/bin/activate"
echo "   python -m src.futures.binance_futures_api"
echo ""
echo "4. 運行模擬盤 (推薦先測試):"
echo "   ./run_paper.sh"
echo ""
echo "5. 運行實盤 (確認無誤後):"
echo "   ./run_real.sh"
echo ""
echo "============================================"
echo "⚠️  重要提示:"
echo "============================================"
echo ""
echo "1. 務必先使用測試網 API (設置 BINANCE_TESTNET=true)"
echo "2. 模擬盤測試至少 1 週"
echo "3. 實盤從小額開始 (\$100)"
echo "4. 設置嚴格的止損"
echo "5. 永遠不要投資超過你能承受損失的金額"
echo ""
echo "============================================"
echo "📚 文檔與支持:"
echo "============================================"
echo ""
echo "README: 查看 README.md"
echo "配置: 查看 config/config.yaml"
echo "環境變數: 查看 .env"
echo ""
echo "祝交易順利！🚀"
echo ""
