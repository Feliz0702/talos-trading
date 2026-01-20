# 🚀 Talos Crypto 部署指南

完整的生產環境部署教程

---

## 目錄

- [Docker 部署](#docker-部署)
  - [單容器部署](#單容器部署)
  - [Docker Compose 部署](#docker-compose-部署)
- [雲端部署](#雲端部署)
  - [AWS EC2](#aws-ec2)
  - [Google Cloud](#google-cloud)
  - [Azure](#azure)
  - [Railway](#railway-最簡單)
- [VPS 部署](#vps-部署)
- [Streamlit 儀表板](#streamlit-儀表板)
- [監控與日誌](#監控與日誌)
- [備份與恢復](#備份與恢復)

---

## Docker 部署

### 前置要求

- Docker 20.10+
- Docker Compose 2.0+
- 4GB+ RAM
- 20GB+ 磁盤空間

### 單容器部署

#### 1. 構建鏡像

```bash
# 克隆項目
git clone <your-repo-url>
cd talos_crypto_v2

# 構建 Docker 鏡像
docker build -t talos-crypto:latest .
```

#### 2. 運行容器

```bash
# 創建數據目錄
mkdir -p data logs models

# 運行容器（模擬盤）
docker run -d \
  --name talos-trading \
  --restart unless-stopped \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/logs:/app/logs \
  -v $(pwd)/models:/app/models \
  -v $(pwd)/config:/app/config:ro \
  -p 8501:8501 \
  --env-file .env \
  talos-crypto:latest

# 查看日誌
docker logs -f talos-trading

# 停止容器
docker stop talos-trading

# 重啟容器
docker restart talos-trading
```

#### 3. 進入容器

```bash
# 進入容器 shell
docker exec -it talos-trading bash

# 運行命令
python -m src.core.unified_screener --manual
```

---

### Docker Compose 部署

#### 1. 準備環境

```bash
# 複製配置文件
cp .env.example .env

# 編輯環境變數
nano .env
```

#### 2. 啟動服務

```bash
# 啟動所有服務（背景運行）
docker-compose up -d

# 查看服務狀態
docker-compose ps

# 查看日誌
docker-compose logs -f trading-system

# 僅查看儀表板日誌
docker-compose logs -f dashboard
```

#### 3. 管理服務

```bash
# 停止所有服務
docker-compose down

# 停止並刪除數據卷
docker-compose down -v

# 重啟特定服務
docker-compose restart trading-system

# 重新構建並啟動
docker-compose up -d --build

# 擴展服務（多實例）
docker-compose up -d --scale trading-system=2
```

#### 4. 健康檢查

```bash
# 檢查容器健康狀態
docker-compose ps

# 手動健康檢查
docker exec talos-trading python -c "import sys; sys.exit(0)"
```

---

## 雲端部署

### AWS EC2

#### 1. 啟動 EC2 實例

```bash
# 實例規格建議
- 類型: t3.medium (2 vCPU, 4GB RAM)
- AMI: Ubuntu 22.04 LTS
- 儲存: 30GB gp3
- 安全組: 開放 8501 (Streamlit), 22 (SSH)
```

#### 2. 連接並設置

```bash
# SSH 連接
ssh -i your-key.pem ubuntu@your-ec2-ip

# 安裝 Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker ubuntu

# 安裝 Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# 克隆項目
git clone <your-repo-url>
cd talos_crypto_v2

# 配置環境
cp .env.example .env
nano .env

# 啟動服務
docker-compose up -d
```

#### 3. 配置域名（可選）

```bash
# 安裝 Nginx
sudo apt install nginx

# 配置反向代理
sudo nano /etc/nginx/sites-available/talos

# 添加配置
server {
    listen 80;
    server_name your-domain.com;
    
    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }
}

# 啟用站點
sudo ln -s /etc/nginx/sites-available/talos /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx

# 配置 SSL（Let's Encrypt）
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

---

### Google Cloud (GCE)

#### 1. 創建實例

```bash
# 使用 gcloud CLI
gcloud compute instances create talos-trading \
  --machine-type=e2-medium \
  --image-family=ubuntu-2204-lts \
  --image-project=ubuntu-os-cloud \
  --boot-disk-size=30GB \
  --tags=http-server,https-server
```

#### 2. 防火牆規則

```bash
# 允許 Streamlit 端口
gcloud compute firewall-rules create allow-streamlit \
  --allow=tcp:8501 \
  --target-tags=http-server
```

#### 3. 部署步驟

```bash
# SSH 連接
gcloud compute ssh talos-trading

# 後續步驟同 AWS EC2
```

---

### Railway（最簡單）

Railway 提供免費層級，非常適合測試。

#### 1. 準備 Railway 配置

創建 `railway.json`:

```json
{
  "build": {
    "builder": "DOCKERFILE",
    "dockerfilePath": "./Dockerfile"
  },
  "deploy": {
    "startCommand": "python main.py --mode paper",
    "restartPolicyType": "ON_FAILURE",
    "restartPolicyMaxRetries": 3
  }
}
```

#### 2. 部署步驟

```bash
# 1. 訪問 railway.app
# 2. 連接 GitHub 倉庫
# 3. 選擇項目
# 4. 配置環境變數（從 .env 複製）
# 5. 點擊 Deploy
```

#### 3. 配置環境變數

在 Railway Dashboard：
- Variables → Add all from `.env`
- 設置 `TRADING_MODE=paper`

---

### Azure

#### 1. 創建容器實例

```bash
# 使用 Azure CLI
az container create \
  --resource-group talos-rg \
  --name talos-trading \
  --image <your-docker-hub-username>/talos-crypto:latest \
  --cpu 2 \
  --memory 4 \
  --ports 8501 \
  --environment-variables \
    TRADING_MODE=paper
```

---

## VPS 部署

### 前置要求

- Ubuntu 22.04 LTS
- 4GB+ RAM
- 穩定網路連接

### 完整安裝腳本

```bash
#!/bin/bash
# Talos Crypto VPS 部署腳本

set -e

echo "🚀 開始部署 Talos Crypto Trading System"

# 更新系統
echo "📦 更新系統套件..."
sudo apt update && sudo apt upgrade -y

# 安裝依賴
echo "📦 安裝系統依賴..."
sudo apt install -y \
  python3.11 \
  python3.11-venv \
  python3-pip \
  git \
  build-essential \
  nginx \
  supervisor

# 創建應用目錄
echo "📁 創建應用目錄..."
sudo mkdir -p /opt/talos
sudo chown $USER:$USER /opt/talos
cd /opt/talos

# 克隆項目
echo "📥 克隆項目..."
git clone <your-repo-url> .

# 創建虛擬環境
echo "🐍 創建 Python 虛擬環境..."
python3.11 -m venv venv
source venv/bin/activate

# 安裝依賴
echo "📦 安裝 Python 依賴..."
pip install --upgrade pip
pip install -r requirements.txt

# 配置環境變數
echo "⚙️ 配置環境變數..."
cp .env.example .env
echo "請編輯 .env 文件並填入 API 密鑰"
nano .env

# 創建 Supervisor 配置
echo "🔧 配置 Supervisor..."
sudo tee /etc/supervisor/conf.d/talos.conf > /dev/null <<EOF
[program:talos-trading]
command=/opt/talos/venv/bin/python /opt/talos/main.py --mode paper
directory=/opt/talos
user=$USER
autostart=true
autorestart=true
stderr_logfile=/var/log/talos/error.log
stdout_logfile=/var/log/talos/access.log
environment=HOME="/home/$USER",USER="$USER"

[program:talos-dashboard]
command=/opt/talos/venv/bin/streamlit run /opt/talos/dashboard.py --server.port=8501
directory=/opt/talos
user=$USER
autostart=true
autorestart=true
stderr_logfile=/var/log/talos/dashboard-error.log
stdout_logfile=/var/log/talos/dashboard-access.log
EOF

# 創建日誌目錄
sudo mkdir -p /var/log/talos
sudo chown $USER:$USER /var/log/talos

# 啟動服務
echo "🚀 啟動服務..."
sudo supervisorctl reread
sudo supervisorctl update
sudo supervisorctl start talos-trading
sudo supervisorctl start talos-dashboard

# 配置 Nginx（可選）
echo "🌐 配置 Nginx..."
sudo tee /etc/nginx/sites-available/talos > /dev/null <<EOF
server {
    listen 80;
    server_name _;
    
    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
    }
}
EOF

sudo ln -sf /etc/nginx/sites-available/talos /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx

echo "✅ 部署完成！"
echo "📊 儀表板: http://your-server-ip:8501"
echo "📜 查看日誌: sudo supervisorctl tail -f talos-trading"
```

---

## Streamlit 儀表板

### 本地運行

```bash
# 激活環境
source venv/bin/activate

# 運行儀表板
streamlit run dashboard.py

# 自定義端口
streamlit run dashboard.py --server.port=8502

# 綁定所有網卡
streamlit run dashboard.py --server.address=0.0.0.0
```

### 生產環境配置

創建 `.streamlit/config.toml`:

```toml
[server]
port = 8501
address = "0.0.0.0"
maxUploadSize = 200

[browser]
gatherUsageStats = false

[theme]
primaryColor = "#1f77b4"
backgroundColor = "#ffffff"
secondaryBackgroundColor = "#f0f2f6"
textColor = "#262730"
```

---

## 監控與日誌

### 使用 Prometheus + Grafana

#### 1. 配置 Prometheus

創建 `monitoring/prometheus.yml`:

```yaml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'talos-trading'
    static_configs:
      - targets: ['trading-system:8000']
```

#### 2. 啟動監控棧

```bash
docker-compose up -d prometheus grafana
```

#### 3. 訪問 Grafana

- URL: http://localhost:3000
- 默認: admin / admin
- 添加 Prometheus 數據源
- 導入儀表板

### 日誌管理

```bash
# 查看實時日誌
tail -f logs/trading_*.log

# 搜索錯誤
grep ERROR logs/trading_*.log

# 查看最後100行
tail -100 logs/trading_*.log

# 日誌輪轉配置（logrotate）
sudo tee /etc/logrotate.d/talos > /dev/null <<EOF
/opt/talos/logs/*.log {
    daily
    rotate 30
    compress
    delaycompress
    notifempty
    create 0640 talos talos
    sharedscripts
}
EOF
```

---

## 備份與恢復

### 自動備份腳本

創建 `scripts/backup.sh`:

```bash
#!/bin/bash
# 自動備份腳本

BACKUP_DIR="/opt/talos/backups"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="talos_backup_$DATE.tar.gz"

# 創建備份目錄
mkdir -p $BACKUP_DIR

# 備份數據
tar -czf $BACKUP_DIR/$BACKUP_FILE \
  data/ \
  models/ \
  config/ \
  .env

# 保留最近30天的備份
find $BACKUP_DIR -name "talos_backup_*.tar.gz" -mtime +30 -delete

echo "✅ 備份完成: $BACKUP_FILE"
```

### 設置定時備份

```bash
# 添加到 crontab
crontab -e

# 每天凌晨2點備份
0 2 * * * /opt/talos/scripts/backup.sh

# 每週日上傳到 S3
0 3 * * 0 aws s3 cp /opt/talos/backups/ s3://your-bucket/talos/ --recursive
```

### 恢復數據

```bash
# 停止服務
docker-compose down

# 解壓備份
tar -xzf backups/talos_backup_20260119_020000.tar.gz

# 重啟服務
docker-compose up -d
```

---

## 安全最佳實踐

### 1. 環境變數保護

```bash
# 設置文件權限
chmod 600 .env
chmod 700 config/

# 使用密鑰管理服務
# AWS Secrets Manager
# Google Secret Manager
# Azure Key Vault
```

### 2. 防火牆配置

```bash
# UFW（Ubuntu）
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS
sudo ufw allow 8501/tcp  # Streamlit
sudo ufw enable
```

### 3. SSL/TLS 配置

```bash
# Let's Encrypt
sudo certbot --nginx -d your-domain.com
```

### 4. 定期更新

```bash
# 更新系統
sudo apt update && sudo apt upgrade -y

# 更新 Docker 鏡像
docker-compose pull
docker-compose up -d
```

---

## 故障排除

### 容器無法啟動

```bash
# 查看日誌
docker logs talos-trading

# 檢查配置
docker-compose config

# 重新構建
docker-compose build --no-cache
```

### API 連接失敗

```bash
# 測試網路
curl https://fapi.binance.com/fapi/v1/ping

# 檢查 DNS
nslookup fapi.binance.com

# 檢查防火牆
sudo ufw status
```

### 性能問題

```bash
# 查看資源使用
docker stats

# 調整資源限制
# 編輯 docker-compose.yml
deploy:
  resources:
    limits:
      cpus: '4.0'
      memory: 8G
```

---

## 成本估算

### 雲端服務月費用（估算）

| 服務商 | 配置 | 月費用 |
|--------|------|--------|
| AWS EC2 | t3.medium | ~$30 |
| Google Cloud | e2-medium | ~$25 |
| Azure | B2s | ~$30 |
| Railway | Hobby Plan | $5 |
| VPS (Linode) | 4GB RAM | $12 |

### 推薦方案

- **測試**: Railway (免費/$5)
- **小型**: Linode VPS ($12)
- **中型**: AWS EC2 t3.medium ($30)
- **大型**: 多實例 + 負載均衡

---

## 總結檢查清單

### 部署前

- [ ] API 密鑰已獲取
- [ ] `.env` 已配置
- [ ] 測試網模式已開啟
- [ ] 備份計劃已設置
- [ ] 監控已配置

### 部署後

- [ ] 容器正常運行
- [ ] API 連接成功
- [ ] 儀表板可訪問
- [ ] 日誌正常記錄
- [ ] Discord Bot 已連接
- [ ] 備份腳本已測試

### 運行中

- [ ] 每日檢查日誌
- [ ] 週檢查備份
- [ ] 月更新依賴
- [ ] 季度安全審計

---

**準備好部署了嗎？祝部署順利！🚀**
