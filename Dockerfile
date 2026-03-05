# ═══════════════════════════════════════════════════════
# 一简 Resumake — Dockerfile
# 基于 Debian slim, 包含 WeasyPrint 系统依赖 + Noto Sans CJK
# ═══════════════════════════════════════════════════════

FROM python:3.11-slim-bookworm

# 安装 WeasyPrint 系统依赖 + 中文字体
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf-2.0-0 \
    libcairo2 \
    libffi-dev \
    fonts-noto-cjk \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 先装依赖（利用 Docker 缓存）
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制源码
COPY src/ src/

# 默认入口
ENTRYPOINT ["python", "-m", "src.generate"]