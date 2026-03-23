# =============================================================================
# IPTV-Tools Docker 构建文件
# =============================================================================
# 使用多阶段构建优化镜像大小
# =============================================================================

# ----- 阶段 1: 构建前端（如果需要） -----
FROM node:20-alpine AS frontend-builder

WORKDIR /app/frontend

# 复制前端文件
COPY web/package*.json ./

# 安装前端依赖
RUN npm ci --only=production

COPY web/ ./

# 构建前端
RUN npm run build

# ----- 阶段 2: Python 运行时 -----
FROM python:3.12-slim

# 设置环境变量
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONPATH=/app

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# 安装 uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# 复制项目文件
COPY pyproject.toml uv.lock ./
COPY src/ ./src/

# 安装 Python 依赖
RUN uv pip install --system --no-cache -e .

# 从构建阶段复制前端文件（可选）
COPY --from=frontend-builder /app/frontend/dist ./web/dist 2>/dev/null || true

# 创建非 root 用户
RUN useradd -r -u 1000 -m iptv && \
    mkdir -p /app/data && \
    chown -R iptv:iptv /app

# 切换到非 root 用户
USER iptv

# 暴露端口
EXPOSE 8000

# 设置数据卷
VOLUME ["/app/data"]

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD python -c "import httpx; httpx.get('http://localhost:8000/api/stats', timeout=5)" || exit 1

# 默认启动命令
CMD ["python", "src/api/web.py"]
