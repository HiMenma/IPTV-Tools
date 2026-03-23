# IPTV-Tools Docker 部署文档

本文档提供 IPTV-Tools 的完整 Docker 部署指南。

---

## 📋 目录

- [系统要求](#系统要求)
- [快速部署](#快速部署)
- [生产环境部署](#生产环境部署)
- [配置说明](#配置说明)
- [服务管理](#服务管理)
- [故障排查](#故障排查)

---

## 系统要求

| 组件 | 版本 | 说明 |
|------|------|------|
| Docker | 20.10+ | 容器运行时 |
| Docker Compose | 2.0+ | 容器编排 |
| 内存 | ≥2GB | 推荐 4GB+ |
| 磁盘 | ≥5GB | 根据频道数量增加 |

### 检查安装

```bash
# 检查 Docker
docker --version

# 检查 Docker Compose
docker-compose --version
# 或
docker compose version
```

### 安装 Docker

**Ubuntu/Debian:**
```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
```

**CentOS/RHEL:**
```bash
curl -fsSL https://get.docker.com | sh
sudo systemctl enable docker
sudo systemctl start docker
```

---

## 快速部署

### 1. 克隆项目

```bash
git clone https://github.com/your-username/iptv-tools.git
cd iptv-tools
```

### 2. 运行部署脚本

```bash
# 基本部署
chmod +x deploy.sh
./deploy.sh

# 包含前端
./deploy.sh --with-frontend

# 重新构建镜像
./deploy.sh --rebuild
```

### 3. 验证部署

```bash
# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f api

# 测试 API
curl http://localhost:8000/api/stats

# 搜索频道
docker-compose exec api python src/main.py search "CCTV"
```

---

## 生产环境部署

### 方法一：自动部署（推荐）

```bash
# 克隆项目
git clone https://github.com/your-username/iptv-tools.git
cd iptv-tools

# 运行生产部署脚本（需要 root 权限）
chmod +x deploy-prod.sh
sudo ./deploy-prod.sh

# 自定义安装目录
sudo ./deploy-prod.sh --dir /opt/my-iptv

# 配置 nginx 反向代理
sudo ./deploy-prod.sh --nginx
```

### 方法二：手动部署

#### 1. 准备环境

```bash
# 创建项目目录
sudo mkdir -p /opt/iptv-tools
cd /opt/iptv-tools

# 复制项目文件
git clone https://github.com/your-username/iptv-tools.git .
```

#### 2. 配置环境变量

```bash
cp .env.example .env

# 编辑配置
vim .env
```

#### 3. 启动服务

```bash
# 构建镜像
docker-compose build

# 启动服务
docker-compose up -d

# 查看状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

#### 4. 配置防火墙（可选）

```bash
# Ubuntu UFW
sudo ufw allow 8000/tcp
sudo ufw allow 80/tcp

# CentOS firewalld
sudo firewall-cmd --permanent --add-port=8000/tcp
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --reload
```

---

## 配置说明

### 环境变量（.env）

```bash
# =============================================================================
# 数据库配置
# =============================================================================
DATABASE_URL=sqlite+aiosqlite:///app/data/iptv.db

# =============================================================================
# API 配置
# =============================================================================
API_HOST=0.0.0.0
API_PORT=8000
API_KEY=your-secret-api-key-change-in-production
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]

# =============================================================================
# 日志配置
# =============================================================================
LOG_LEVEL=INFO
LOG_FILE=/app/data/iptv.log

# =============================================================================
# 环境配置
# =============================================================================
ENVIRONMENT=production

# =============================================================================
# 抓取器配置
# =============================================================================
GITHUB_TOKEN=
SCRAPER_TIMEOUT=30.0
MAX_WEB_SEARCH_RESULTS=10

# =============================================================================
# 验证器配置
# =============================================================================
VALIDATION_TIMEOUT=10.0
VALIDATION_MAX_CONCURRENT=50

# =============================================================================
# 定时任务配置
# =============================================================================
ENABLE_SCHEDULER=true
REVALIDATE_INTERVAL_HOURS=6

# =============================================================================
# Web 前端配置（可选）
# =============================================================================
WEB_PORT=80
```

### 配置项说明

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `DATABASE_URL` | `sqlite+aiosqlite:///app/data/iptv.db` | 数据库连接 URL |
| `API_PORT` | `8000` | API 服务端口 |
| `API_KEY` | - | API 认证密钥（生产环境必须修改） |
| `LOG_LEVEL` | `INFO` | 日志级别（DEBUG/INFO/WARNING/ERROR） |
| `ENVIRONMENT` | `development` | 运行环境（development/production） |
| `ENABLE_SCHEDULER` | `true` | 是否启用定时任务 |
| `REVALIDATE_INTERVAL_HOURS` | `6` | 重新验证间隔（小时） |
| `VALIDATION_MAX_CONCURRENT` | `50` | 最大并发验证数 |

---

## 服务管理

### Docker Compose 命令

```bash
# 查看状态
docker-compose ps

# 查看日志
docker-compose logs -f api
docker-compose logs -f scheduler

# 重启服务
docker-compose restart api
docker-compose restart scheduler

# 停止服务
docker-compose down

# 启动服务
docker-compose up -d

# 更新服务
docker-compose pull
docker-compose up -d

# 重新构建
docker-compose build --no-cache
docker-compose up -d
```

### 进入容器

```bash
# 进入 API 容器
docker-compose exec api sh

# 进入 Scheduler 容器
docker-compose exec scheduler sh
```

### 执行 CLI 命令

```bash
# 搜索频道
docker-compose exec api python src/main.py search "CCTV"

# 批量验证
docker-compose exec api python src/main.py batch-validate /app/data/input.m3u -o /app/data/valid.m3u

# 查看统计
docker-compose exec api python src/main.py stats

# 批量搜索
docker-compose exec api python src/main.py batch-search /app/data/keywords.txt -d /app/data/output/
```

### 数据管理

```bash
# 备份数据库
docker-compose exec api cp /app/data/iptv.db /app/data/iptv.db.backup.$(date +%Y%m%d)

# 导出数据库
docker cp iptv-api:/app/data/iptv.db ./backup/iptv.db

# 导入数据库
docker cp ./backup/iptv.db iptv-api:/app/data/iptv.db

# 查看数据卷位置
docker volume inspect iptv-data
```

---

## 故障排查

### API 无法启动

```bash
# 查看容器日志
docker-compose logs api

# 检查容器状态
docker-compose ps

# 检查端口占用
sudo lsof -i :8000

# 手动测试
docker-compose exec api python src/api/web.py
```

### 数据库错误

```bash
# 检查数据库文件
docker-compose exec api ls -la /app/data/

# 重新初始化数据库
docker-compose exec api python -c "from src.storage.database import Database; import asyncio; asyncio.run(Database().init_db())"

# 查看数据库日志
docker-compose exec api tail -f /app/data/iptv.log
```

### 容器频繁重启

```bash
# 查看重启原因
docker inspect iptv-api --format='{{.State.Health.Log}}'

# 查看资源使用
docker stats iptv-api iptv-scheduler

# 增加资源限制（docker-compose.yml）
deploy:
  resources:
    limits:
      cpus: '2.0'
      memory: 1G
```

### 定时任务不执行

```bash
# 检查配置
docker-compose exec scheduler env | grep SCHEDULER

# 查看 scheduler 日志
docker-compose logs -f scheduler

# 手动运行测试
docker-compose exec scheduler python src/scheduler.py
```

### 网络连接问题

```bash
# 检查网络
docker network inspect iptv-network

# 测试容器间通信
docker-compose exec api ping scheduler

# 重启网络
docker-compose down
docker network prune
docker-compose up -d
```

---

## 升级指南

### 从源码升级

```bash
cd /opt/iptv-tools
git pull
docker-compose build
docker-compose up -d
```

### 从 Docker Hub 升级（如果有）

```bash
docker-compose pull
docker-compose up -d
```

### 回滚

```bash
# 停止当前服务
docker-compose down

# 恢复数据库备份
docker cp ./backup/iptv.db iptv-api:/app/data/iptv.db

# 启动旧版本
docker-compose up -d
```

---

## 监控与日志

### 查看日志

```bash
# 实时日志
docker-compose logs -f

# 指定服务
docker-compose logs -f api

# 最近 100 行
docker-compose logs --tail=100 api

# 导出日志
docker-compose logs api > api.log
```

### 健康检查

```bash
# 查看健康状态
docker inspect --format='{{.State.Health.Status}}' iptv-api

# 测试 API
curl http://localhost:8000/api/stats

# 测试 Web（如果启用）
curl http://localhost
```

### 资源监控

```bash
# 实时资源使用
docker stats

# 容器详细信息
docker inspect iptv-api

# 磁盘使用
docker system df
```

---

## 安全建议

### 1. 修改默认 API_KEY

```bash
# 生成随机密钥
openssl rand -hex 32

# 更新 .env
API_KEY=$(openssl rand -hex 32)

# 重启服务
docker-compose restart
```

### 2. 启用 HTTPS

```bash
# 使用 Let's Encrypt
sudo apt-get install certbot python3-certbot-nginx
sudo certbot --nginx -d your-domain.com
```

### 3. 配置防火墙

```bash
# Ubuntu UFW
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 8000/tcp
sudo ufw enable

# CentOS firewalld
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --permanent --add-port=8000/tcp
sudo firewall-cmd --reload
```

### 4. 限制 API 访问

```bash
# 在 .env 中配置 API_KEY
API_KEY=your-secret-key

# 在请求中添加 header
curl -H "X-API-Key: your-secret-key" http://localhost:8000/api/stats
```

### 5. 定期更新

```bash
# 每周更新一次
0 0 * * 0 cd /opt/iptv-tools && git pull && docker-compose up -d
```

---

## 备份与恢复

### 备份

```bash
# 创建备份目录
mkdir -p ~/iptv-backup

# 备份数据库
docker cp iptv-api:/app/data/iptv.db ~/iptv-backup/iptv.db.$(date +%Y%m%d)

# 备份配置文件
cp .env ~/iptv-backup/env.$(date +%Y%m%d)

# 备份播放列表
docker cp iptv-api:/app/data/*.m3u ~/iptv-backup/
```

### 恢复

```bash
# 停止服务
docker-compose down

# 恢复数据库
docker cp ~/iptv-backup/iptv.db.20260324 iptv-api:/app/data/iptv.db

# 启动服务
docker-compose up -d
```

---

## 性能优化

### 1. 调整并发数

```bash
# 在 .env 中增加并发数
VALIDATION_MAX_CONCURRENT=100
```

### 2. 使用外部数据库（可选）

```bash
# 使用 PostgreSQL
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/iptv
```

### 3. 添加缓存层（可选）

```bash
# 在 docker-compose.yml 中添加 Redis
redis:
  image: redis:alpine
  restart: unless-stopped
  volumes:
    - redis-data:/data
```

---

## 联系与支持

- **GitHub Issues**: https://github.com/your-username/iptv-tools/issues
- **文档**: https://github.com/your-username/iptv-tools/wiki

---

**最后更新**: 2026 年 3 月 24 日
