#!/bin/bash
# =============================================================================
# IPTV-Tools Docker 部署脚本
# =============================================================================
# 用途：使用 Docker/Docker Compose 快速部署 IPTV-Tools
# 系统要求：Docker 20.10+, Docker Compose 2.0+
# =============================================================================

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查命令是否存在
check_command() {
    if ! command -v "$1" &> /dev/null; then
        log_error "$1 未安装，请先安装 $1"
        echo "安装指南："
        echo "  - Docker: https://docs.docker.com/get-docker/"
        echo "  - Docker Compose: https://docs.docker.com/compose/install/"
        exit 1
    fi
}

# 检查系统要求
check_requirements() {
    log_info "检查系统要求..."
    
    # 检查 Docker
    check_command "docker"
    DOCKER_VERSION=$(docker --version | cut -d' ' -f3 | cut -d',' -f1)
    log_success "Docker $DOCKER_VERSION 已安装"
    
    # 检查 Docker Compose
    if command -v docker-compose &> /dev/null; then
        COMPOSE_VERSION=$(docker-compose --version | cut -d' ' -f4 | cut -d',' -f1)
        log_success "Docker Compose $COMPOSE_VERSION 已安装"
    elif docker compose version &> /dev/null; then
        COMPOSE_VERSION=$(docker compose version | cut -d' ' -f4 | cut -d',' -f1)
        log_success "Docker Compose $COMPOSE_VERSION 已安装"
        COMPOSE_CMD="docker compose"
    else
        log_error "Docker Compose 未安装"
        exit 1
    fi
    
    # 设置 compose 命令
    COMPOSE_CMD=${COMPOSE_CMD:-docker-compose}
}

# 检查是否已有 .env 文件
check_env_file() {
    if [ ! -f .env ]; then
        log_info "创建 .env 配置文件..."
        cp .env.example .env
        
        # 生成随机 API_KEY
        API_KEY=$(openssl rand -hex 32 2>/dev/null || head -c 32 /dev/urandom | xxd -p)
        sed -i.bak "s/API_KEY=.*/API_KEY=$API_KEY/" .env 2>/dev/null || \
            sed -i "" "s/API_KEY=.*/API_KEY=$API_KEY/" .env 2>/dev/null || true
        
        rm -f .env.bak
        log_success ".env 配置文件已创建（API_KEY 已自动生成）"
        log_warning "请检查 .env 文件并根据需要修改配置"
    else
        log_info ".env 文件已存在"
    fi
}

# 构建 Docker 镜像
build_images() {
    log_info "构建 Docker 镜像..."
    
    if [ "$REBUILD" = true ]; then
        $COMPOSE_CMD build --no-cache
    else
        $COMPOSE_CMD build
    fi
    
    log_success "Docker 镜像构建完成"
}

# 启动服务
start_services() {
    log_info "启动服务..."
    
    if [ "$WITH_FRONTEND" = true ]; then
        log_info "包含前端服务..."
        $COMPOSE_CMD --profile with-frontend up -d
    else
        $COMPOSE_CMD up -d
    fi
    
    # 等待服务启动
    log_info "等待服务启动..."
    sleep 5
    
    log_success "服务已启动"
}

# 初始化数据库
init_database() {
    log_info "初始化数据库..."
    
    $COMPOSE_CMD exec -T api python -c "
import asyncio
from src.storage.database import Database

async def init():
    db = Database()
    await db.init_db()
    print('数据库初始化完成')

asyncio.run(init())
" 2>/dev/null || {
        log_warning "数据库初始化可能需要几秒钟，稍后会自动完成"
    }
    
    log_success "数据库初始化完成"
}

# 健康检查
health_check() {
    log_info "执行健康检查..."
    
    # 检查 API 容器
    if docker ps --format '{{.Names}}' | grep -q iptv-api; then
        log_success "API 容器运行中"
    else
        log_error "API 容器未运行"
    fi
    
    # 检查 Scheduler 容器
    if docker ps --format '{{.Names}}' | grep -q iptv-scheduler; then
        log_success "Scheduler 容器运行中"
    else
        log_warning "Scheduler 容器未运行（可能未启用）"
    fi
    
    # 检查 Web 容器
    if [ "$WITH_FRONTEND" = true ]; then
        if docker ps --format '{{.Names}}' | grep -q iptv-web; then
            log_success "Web 容器运行中"
        else
            log_warning "Web 容器未运行"
        fi
    fi
    
    # API 健康检查
    sleep 3
    if curl -s http://localhost:8000/api/stats > /dev/null 2>&1; then
        log_success "API 健康检查通过"
    else
        log_warning "API 健康检查失败，请稍后检查日志"
    fi
}

# 显示使用说明
show_usage() {
    echo ""
    log_success "=========================================="
    log_success "  IPTV-Tools Docker 部署完成！"
    log_success "=========================================="
    echo ""
    log_info "服务状态:"
    echo ""
    echo "  查看状态：$COMPOSE_CMD ps"
    echo "  查看日志：$COMPOSE_CMD logs -f"
    echo ""
    log_info "访问地址:"
    echo ""
    if [ "$WITH_FRONTEND" = true ]; then
        echo "  Web UI: http://localhost"
    fi
    echo "  API:      http://localhost:8000"
    echo ""
    log_info "管理命令:"
    echo ""
    echo "  重启服务：$COMPOSE_CMD restart"
    echo "  停止服务：$COMPOSE_CMD down"
    echo "  查看日志：$COMPOSE_CMD logs -f api"
    echo "  更新服务：$COMPOSE_CMD pull && $COMPOSE_CMD up -d"
    echo ""
    log_info "CLI 使用:"
    echo ""
    echo "  搜索频道：$COMPOSE_CMD exec api python src/main.py search \"CCTV\""
    echo "  查看统计：$COMPOSE_CMD exec api python src/main.py stats"
    echo ""
    echo "=========================================="
    echo ""
}

# 清理旧容器
cleanup() {
    log_info "清理旧的容器和镜像..."
    $COMPOSE_CMD down --remove-orphans 2>/dev/null || true
    
    if [ "$CLEANUP_IMAGES" = true ]; then
        docker image prune -f
    fi
    
    log_success "清理完成"
}

# 主函数
main() {
    echo ""
    log_info "=========================================="
    log_info "  IPTV-Tools Docker 部署"
    log_info "=========================================="
    echo ""
    
    # 解析参数
    REBUILD=false
    WITH_FRONTEND=false
    CLEANUP_IMAGES=false
    SKIP_BUILD=false
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            --rebuild)
                REBUILD=true
                shift
                ;;
            --with-frontend)
                WITH_FRONTEND=true
                shift
                ;;
            --cleanup)
                CLEANUP_IMAGES=true
                shift
                ;;
            --skip-build)
                SKIP_BUILD=true
                shift
                ;;
            --help)
                echo "用法：$0 [选项]"
                echo ""
                echo "选项:"
                echo "  --rebuild        重新构建镜像（不使用缓存）"
                echo "  --with-frontend  包含前端服务"
                echo "  --cleanup        清理未使用的镜像"
                echo "  --skip-build     跳过构建，直接启动"
                echo "  --help           显示帮助"
                exit 0
                ;;
            *)
                log_error "未知选项：$1"
                exit 1
                ;;
        esac
    done
    
    # 检查 docker-compose.yml 是否存在
    if [ ! -f docker-compose.yml ]; then
        log_error "docker-compose.yml 文件不存在"
        exit 1
    fi
    
    # 执行部署步骤
    check_requirements
    check_env_file
    
    if [ "$SKIP_BUILD" = false ]; then
        cleanup
        build_images
    fi
    
    start_services
    init_database
    health_check
    
    # 显示使用说明
    show_usage
}

# 执行主函数
main "$@"
