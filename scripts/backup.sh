#!/bin/bash
# ============================================
# Talos Crypto Trading System v2.0
# 自動備份腳本
# ============================================

BACKUP_DIR="./data/backups"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="talos_backup_$DATE.tar.gz"

# 創建備份目錄
mkdir -p $BACKUP_DIR

# 備份數據
echo "📦 開始備份..."
tar -czf $BACKUP_DIR/$BACKUP_FILE \
  data/historical/ \
  data/models/ \
  data/sqlite/ \
  models/ \
  config/config.yaml \
  logs/ \
  2>/dev/null

if [ $? -eq 0 ]; then
    echo "✅ 備份完成: $BACKUP_FILE"
    
    # 保留最近30天的備份
    find $BACKUP_DIR -name "talos_backup_*.tar.gz" -mtime +30 -delete
    echo "✅ 舊備份已清理"
else
    echo "❌ 備份失敗"
    exit 1
fi
