#!/bin/bash
# ============================================
# Talos Crypto Trading System v2.0
# 部署腳本
# ============================================

set -e

echo "🚀 開始部署..."

# 檢查 Docker
if ! command -v docker &> /dev/null; then
    echo "❌ Docker 未安裝"
    exit 1
fi

# 構建鏡像
echo "📦 構建 Docker 鏡像..."
docker build -t talos-crypto:latest .

# 停止舊容器
echo "🛑 停止舊容器..."
docker-compose down 2>/dev/null || true

# 啟動新容器
echo "🚀 啟動容器..."
docker-compose up -d

echo "✅ 部署完成！"
echo "📊 查看日誌: docker-compose logs -f"
