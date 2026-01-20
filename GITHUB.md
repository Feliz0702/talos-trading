# Talos Crypto Trading System v2.0 - GitHub 上傳指南

本文件介紹如何將 **Talos Crypto Trading System v2.0** 上傳至 GitHub 倉庫。

## 🚀 最快速方法（推薦）

根據您的作業系統，選擇對應的腳本進行上傳：

### Windows (PowerShell)
1. 在 PowerShell 中運行：
   ```powershell
   .\git_upload.ps1
   ```
   *注意：如果遇到權限問題，請先執行 `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process`*

### Linux / macOS / Git Bash
1. **賦予執行權限**
   ```bash
   chmod +x git_upload.sh
   ```

2. **運行自動化腳本**
   ```bash
   ./git_upload.sh
   ```

3. **按照提示操作**
   - 輸入 GitHub 用戶名
   - 輸入倉庫名稱（預設: `talos-crypto-v2`）
   - 選擇私有/公開（預設: 私有）

4. **完成！🎉**

---

## 📝 手動步驟（完整控制）

如果您偏好手動操作，請按照以下步驟執行：

### 步驟 1: 初始化 Git
```bash
git init
git config user.name "Your Name"
git config user.email "your.email@example.com"
```

### 步驟 2: 檢查敏感文件
確保 `.env` 等敏感文件不在倉庫中：
```bash
ls -la | grep .env
# 應該只看到 .env.example
```

### 步驟 3: 添加文件
```bash
git add .
git status  # 檢查要提交的文件
```

### 步驟 4: 創建提交
```bash
git commit -m "🎉 Initial commit: Talos Crypto Trading System v2.0

Features:
- AI-enhanced trading strategies
- Spot and futures trading support
- Real-time risk monitoring
- Streamlit dashboard
- Complete documentation
- Docker deployment ready"
```

### 步驟 5: 在 GitHub 創建倉庫
訪問: [https://github.com/new](https://github.com/new)
- **Repository name**: `talos-crypto-v2`
- **Private**: ✅
- **不要初始化**（因為我們已有本地倉庫）

### 步驟 6: 連接並推送
```bash
git remote add origin https://github.com/YOUR_USERNAME/talos-crypto-v2.git
git branch -M main
git push -u origin main
```

### 步驟 7: 設置 GitHub Secrets
在 GitHub 倉庫頁面:
`Settings` → `Secrets and variables` → `Actions` → `New repository secret`
添加:
- `DOCKER_USERNAME`
- `DOCKER_PASSWORD`

---

## 🎯 重要文件檢查清單

在上傳前，請確保以下文件結構完整：

```text
✅ 核心文件
├── main.py
├── dashboard.py
├── requirements.txt
├── README.md
├── QUICKSTART.md
├── LICENSE

✅ 配置文件
├── .gitignore
├── .gitattributes
├── .env.example
├── Dockerfile
├── docker-compose.yml

✅ 文檔
├── docs/
│   ├── API.md
│   └── DEPLOYMENT.md
├── GITHUB.md

✅ GitHub Actions
└── .github/
    └── workflows/
        └── ci.yml

✅ 源代碼
└── src/
    ├── core/
    ├── futures/
    ├── execution/
    └── monitoring/

✅ 配置目錄
└── config/
    └── config.yaml

✅ 腳本
├── setup.sh
├── git_upload.sh
├── run_paper.sh
└── run_real.sh
```

## 🔒 安全檢查（重要！）

檢查 `.gitignore` 是否正確忽略敏感文件：
```bash
cat .gitignore | grep -E "\.env|\.key|\.pem|secrets"
```

模擬查看將要提交的文件：
```bash
git add .
git status
```

**確保這些文件不在列表中：**
- ❌ `.env`
- ❌ `config/secrets.yaml`
- ❌ `*.key`
- ❌ `*.pem`

如果發現敏感文件，立即執行：
```bash
git reset HEAD .env
git reset HEAD config/secrets.yaml
```
