#!/bin/bash
# ============================================
# Talos Crypto Trading System v2.0
# GitHub 上傳腳本
# ============================================

set -e

echo "============================================"
echo "🚀 Talos Crypto - GitHub 上傳工具"
echo "============================================"
echo ""

# 顏色定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# ========== 檢查 Git 安裝 ==========
if ! command -v git &> /dev/null; then
    echo -e "${RED}❌ Git 未安裝${NC}"
    echo "請先安裝 Git: https://git-scm.com/downloads"
    exit 1
fi

echo -e "${GREEN}✅ Git 已安裝${NC}"
echo ""

# ========== 獲取用戶輸入 ==========
echo "📝 請提供以下資訊:"
echo ""

# GitHub 用戶名
read -p "GitHub 用戶名: " GITHUB_USERNAME
if [ -z "$GITHUB_USERNAME" ]; then
    echo -e "${RED}❌ 用戶名不能為空${NC}"
    exit 1
fi

# 倉庫名稱
read -p "倉庫名稱 (預設: talos-crypto-v2): " REPO_NAME
REPO_NAME=${REPO_NAME:-talos-crypto-v2}

# 是否為私有倉庫
read -p "私有倉庫? (y/n, 預設: y): " IS_PRIVATE
IS_PRIVATE=${IS_PRIVATE:-y}

echo ""
echo "============================================"
echo "📋 配置確認"
echo "============================================"
echo "GitHub 用戶名: $GITHUB_USERNAME"
echo "倉庫名稱: $REPO_NAME"
echo "倉庫類型: $([ "$IS_PRIVATE" = "y" ] && echo "私有" || echo "公開")"
echo ""
read -p "確認以上資訊正確? (y/n): " CONFIRM

if [ "$CONFIRM" != "y" ]; then
    echo -e "${YELLOW}⚠️ 操作已取消${NC}"
    exit 0
fi

# ========== 檢查敏感文件 ==========
echo ""
echo "🔒 檢查敏感文件..."

SENSITIVE_FILES=(".env" "config/secrets.yaml" "*.key" "*.pem")
FOUND_SENSITIVE=false

for pattern in "${SENSITIVE_FILES[@]}"; do
    if ls $pattern 2>/dev/null; then
        echo -e "${RED}⚠️ 發現敏感文件: $pattern${NC}"
        FOUND_SENSITIVE=true
    fi
done

if [ "$FOUND_SENSITIVE" = true ]; then
    echo ""
    echo -e "${YELLOW}警告: 發現敏感文件！${NC}"
    echo "這些文件應該在 .gitignore 中被忽略"
    echo ""
    read -p "繼續上傳? (y/n): " CONTINUE
    if [ "$CONTINUE" != "y" ]; then
        echo -e "${YELLOW}⚠️ 操作已取消${NC}"
        exit 0
    fi
fi

# ========== 初始化 Git 倉庫 ==========
echo ""
echo "📦 初始化 Git 倉庫..."

if [ -d ".git" ]; then
    echo -e "${YELLOW}⚠️ Git 倉庫已存在${NC}"
    read -p "是否重新初始化? (y/n): " REINIT
    if [ "$REINIT" = "y" ]; then
        rm -rf .git
        git init
        echo -e "${GREEN}✅ Git 倉庫已重新初始化${NC}"
    fi
else
    git init
    echo -e "${GREEN}✅ Git 倉庫已初始化${NC}"
fi

# ========== 配置 Git ==========
echo ""
echo "⚙️ 配置 Git..."

# 設置用戶信息（如果未設置）
if [ -z "$(git config user.name)" ]; then
    read -p "Git 用戶名: " GIT_USER_NAME
    git config user.name "$GIT_USER_NAME"
fi

if [ -z "$(git config user.email)" ]; then
    read -p "Git 郵箱: " GIT_USER_EMAIL
    git config user.email "$GIT_USER_EMAIL"
fi

echo -e "${GREEN}✅ Git 配置完成${NC}"

# ========== 創建必要文件 ==========
echo ""
echo "📄 創建必要文件..."

# 創建 .gitkeep 文件（保留空目錄）
touch data/.gitkeep
touch models/.gitkeep
touch logs/.gitkeep

# 確保 .gitignore 存在
if [ ! -f ".gitignore" ]; then
    echo -e "${YELLOW}⚠️ .gitignore 不存在，正在創建...${NC}"
    cat > .gitignore << 'EOF'
# Python
__pycache__/
*.py[cod]
*.so
.Python
venv/
env/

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

# 模型
models/*.pkl
models/*.h5

# IDE
.vscode/
.idea/

# OS
.DS_Store
Thumbs.db
EOF
    echo -e "${GREEN}✅ .gitignore 已創建${NC}"
fi

# ========== 添加文件到 Git ==========
echo ""
echo "➕ 添加文件到 Git..."

git add .
echo -e "${GREEN}✅ 文件已添加${NC}"

# ========== 創建初始提交 ==========
echo ""
echo "💾 創建初始提交..."

git commit -m "🎉 Initial commit: Talos Crypto Trading System v2.0

- AI-enhanced crypto trading system
- Support for spot and futures trading
- Risk management and liquidation monitoring
- Streamlit dashboard
- Docker deployment ready
- Complete documentation"

echo -e "${GREEN}✅ 初始提交完成${NC}"

# ========== 創建 GitHub 倉庫 ==========
echo ""
echo "🌐 創建 GitHub 倉庫..."

# 檢查 GitHub CLI
if command -v gh &> /dev/null; then
    echo "使用 GitHub CLI 創建倉庫..."
    
    if [ "$IS_PRIVATE" = "y" ]; then
        gh repo create "$REPO_NAME" --private --source=. --remote=origin --push
    else
        gh repo create "$REPO_NAME" --public --source=. --remote=origin --push
    fi
    
    echo -e "${GREEN}✅ 倉庫已創建並推送${NC}"
else
    echo -e "${YELLOW}⚠️ GitHub CLI 未安裝${NC}"
    echo "請手動在 GitHub 上創建倉庫，然後運行以下命令:"
    echo ""
    echo -e "${YELLOW}git remote add origin https://github.com/$GITHUB_USERNAME/$REPO_NAME.git${NC}"
    echo -e "${YELLOW}git branch -M main${NC}"
    echo -e "${YELLOW}git push -u origin main${NC}"
    echo ""
    
    read -p "是否已在 GitHub 創建倉庫? (y/n): " REPO_CREATED
    
    if [ "$REPO_CREATED" = "y" ]; then
        echo ""
        echo "🔗 添加遠程倉庫..."
        
        git remote add origin "https://github.com/$GITHUB_USERNAME/$REPO_NAME.git"
        git branch -M main
        
        echo ""
        echo "⬆️ 推送到 GitHub..."
        git push -u origin main
        
        echo -e "${GREEN}✅ 推送完成${NC}"
    else
        echo ""
        echo "請先在 GitHub 創建倉庫: https://github.com/new"
        echo "然後重新運行此腳本"
        exit 0
    fi
fi

# ========== 完成 ==========
echo ""
echo "============================================"
echo -e "${GREEN}✅ 上傳完成！${NC}"
echo "============================================"
echo ""
echo "📊 倉庫信息:"
echo "- 名稱: $REPO_NAME"
echo "- 類型: $([ "$IS_PRIVATE" = "y" ] && echo "私有" || echo "公開")"
echo "- URL: https://github.com/$GITHUB_USERNAME/$REPO_NAME"
echo ""
echo "🎯 下一步:"
echo "1. 訪問倉庫: https://github.com/$GITHUB_USERNAME/$REPO_NAME"
echo "2. 設置倉庫 Secrets (Settings → Secrets):"
echo "   - DOCKER_USERNAME"
echo "   - DOCKER_PASSWORD"
echo "   - (其他需要的密鑰)"
echo "3. 啟用 GitHub Actions (Actions → Enable)"
echo "4. 編輯 README.md 添加項目描述"
echo ""
echo "📚 有用的命令:"
echo "- git status          # 查看狀態"
echo "- git add .           # 添加所有更改"
echo "- git commit -m 'msg' # 提交更改"
echo "- git push            # 推送到 GitHub"
echo "- git pull            # 從 GitHub 拉取"
echo ""
echo -e "${GREEN}🎉 祝您使用愉快！${NC}"
echo ""
