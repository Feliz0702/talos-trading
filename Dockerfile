# ============================================
# Talos Crypto Trading System v2.0
# Docker 生產環境配置
# ============================================

# 基礎鏡像 - Python 3.11 slim
FROM python:3.11-slim-bullseye

# 維護者信息
LABEL maintainer="your.email@example.com"
LABEL version="2.0.0"
LABEL description="AI-Enhanced Crypto Trading System"

# 設置環境變數
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    DEBIAN_FRONTEND=noninteractive \
    TZ=UTC

# 創建應用用戶（非root運行）
RUN groupadd -r talos && \
    useradd -r -g talos -d /app -s /bin/bash talos

# 安裝系統依賴
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    git \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# 設置工作目錄
WORKDIR /app

# 複製依賴文件
COPY requirements.txt .

# 安裝 Python 依賴
RUN pip install --upgrade pip setuptools wheel && \
    pip install -r requirements.txt && \
    pip cache purge

# 複製應用代碼
COPY --chown=talos:talos . .

# 創建必要目錄
RUN mkdir -p /app/data/historical \
             /app/data/models \
             /app/data/backups \
             /app/data/sqlite \
             /app/models \
             /app/logs \
             /app/config && \
    chown -R talos:talos /app

# 切換到應用用戶
USER talos

# 健康檢查
HEALTHCHECK --interval=60s --timeout=10s --start-period=30s --retries=3 \
    CMD python -c "import sys; sys.exit(0)"

# 暴露端口（Streamlit儀表板）
EXPOSE 8501

# 設置卷（數據持久化）
VOLUME ["/app/data", "/app/logs", "/app/models"]

# 默認命令
CMD ["python", "main.py", "--mode", "paper", "--log-level", "INFO"]
