#!/bin/bash
# =============================================================================
# IPTV-Tools 生产环境 Docker 部署脚本
# =============================================================================
# 用途：生产环境 Docker 部署（自动安装 Docker、配置防火墙等）
# 系统要求：Ubuntu 20.04+ / Debian 11+ / CentOS 8+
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

# 检查 root 权限
check_root() {
    if [ "$EUID" -ne 0 ]; then
        log_error "请使用 root 权限运行此脚本 (sudo $0)"
        exit 1
    fi
}

# 检查系统
check_system() {
    if [ -f /etc/os-release ]; then
        . /etc/os-release
        OS=$NAME
        log_info "检测到操作系统：$OS"
    else
        log_error "无法检测操作系统版本"
        exit 1
    fi
}

# 安装 Docker
install_docker() {
    if command -v docker &> /dev/null; then
        DOCKER_VERSION=$(docker --version | cut -d' ' -f3 | cut -d',' -f1)
        log_success "Docker $DOCKER_VERSION 已安装"
        return
    fi
    
    log_info "安装 Docker..."
    
    case $OS in
        *"Ubuntu"*|*"Debian"*)
            apt-get update
            apt-get install -y apt-transport-https ca-certificates curl gnupg lsb-release
            
            # 添加 Docker GPG 密钥
            curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg
            
            # 添加 Docker 仓库
            echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] \
                https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | \
                tee /etc/apt/sources.list.d/docker.list > /dev/null
            
            # 安装 Docker
            apt-get update
            apt-get install -y docker-ce docker-ce-cli containerd.io
            ;;
            
        *"CentOS"*|*"Red Hat"*)
            yum install -y yum-utils
            yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
            yum install -y docker-ce docker-ce-cli containerd.io
            systemctl start docker
            systemctl enable docker
            ;;
            
        *)
            log_warning "未知系统，尝试使用官方脚本安装..."
            curl -fsSL https://get.docker.com | sh
            ;;
    esac
    
    log_success "Docker 安装完成"
}

# 安装 Docker Compose
install_docker_compose() {
    if command -v docker-compose &> /dev/null || docker compose version &> /dev/null; then
        log_success "Docker Compose 已安装"
        return
    fi
    
    log_info "安装 Docker Compose..."
    
    COMPOSE_VERSION="v2.24.0"
    ARCH=$(uname -m)
    
    case $ARCH in
        x86_64) ARCH="x86_64" ;;
        aarch64) ARCH="aarch64" ;;
        *) log_error "不支持的架构：$ARCH"; exit 1 ;;
    esac
    
    curl -L "https://github.com/docker/compose/releases/download/${COMPOSE_VERSION}/docker-compose-$(uname -s)-${ARCH}" \
        -o /usr/local/bin/docker-compose
    
    chmod +x /usr/local/bin/docker-compose
    
    log_success "Docker Compose 安装完成"
}

# 配置防火墙
setup_firewall() {
    log_info "配置防火墙..."
    
    # UFW (Ubuntu/Debian)
    if command -v ufw &> /dev/null; then
        ufw allow 80/tcp comment "HTTP"
        ufw allow 443/tcp comment "HTTPS"
        ufw allow 8000/tcp comment "IPTV API"
        log_success "UFW 防火墙规则已配置"
    fi
    
    # firewalld (CentOS/RHEL)
    if command -v firewall-cmd &> /dev/null; then
        firewall-cmd --permanent --add-service=http
        firewall-cmd --permanent --add-service=https
        firewall-cmd --permanent --add-port=8000/tcp
        firewall-cmd --reload
        log_success "firewalld 防火墙规则已配置"
    fi
}

# 创建项目目录
setup_directory() {
    INSTALL_DIR=${INSTALL_DIR:-/opt/iptv-tools}
    
    log_info "设置项目目录：$INSTALL_DIR"
    
    mkdir -p "$INSTALL_DIR"
    
    # 复制项目文件（如果是从源码运行）
    if [ -d "$(pwd)/src" ]; then
        cp -r ./* "$INSTALL_DIR/" 2>/dev/null || true
    fi
    
    cd "$INSTALL_DIR"
    
    log_success "项目目录设置完成"
}

# 初始化配置
init_config() {
    log_info "初始化配置文件..."
    
    if [ ! -f .env ]; then
        cp .env.example .env
        
        # 生成随机 API_KEY
        if command -v openssl &> /dev/null; then
            API_KEY=$(openssl rand -hex 32)
        else
            API_KEY=$(head -c 32 /dev/urandom | xxd -p)
        fi
        
        sed -i.bak "s/API_KEY=.*/API_KEY=$API_KEY/" .env
        rm -f .env.bak
        
        # 生产环境配置
        cat >> .env << EOF

# Production
ENVIRONMENT=production
LOG_LEVEL=WARNING
ENABLE_SCHEDULER=true
REVALIDATE_INTERVAL_HOURS=12
EOF
        
        log_success ".env 配置文件已创建（API_KEY 已自动生成）"
    else
        log_info ".env 文件已存在"
    fi
    
    # 设置权限
    chown -R 1000:1000 "$INSTALL_DIR" 2>/dev/null || true
}

# 构建镜像
build_images() {
    log_info "构建 Docker 镜像..."
    
    if command -v docker-compose &> /dev/null; then
        COMPOSE_CMD="docker-compose"
    else
        COMPOSE_CMD="docker compose"
    fi
    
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
    
    if command -v docker-compose &> /dev/null; then
        COMPOSE_CMD="docker-compose"
    else
        COMPOSE_CMD="docker compose"
    fi
    
    $COMPOSE_CMD up -d
    
    # 等待服务启动
    log_info "等待服务启动..."
    sleep 5
    
    log_success "服务已启动"
}

# 配置 nginx（可选）
setup_nginx() {
    if [ "$SETUP_NGINX" = true ]; then
        log_info "配置 nginx 反向代理..."
        
        # 检查 nginx 是否已安装
        if ! command -v nginx &> /dev/null; then
            case $OS in
                *"Ubuntu"*|*"Debian"*)
                    apt-get install -y nginx
                    ;;
                *"CentOS"*|*"Red Hat"*)
                    yum install -y nginx
                    systemctl start nginx
                    systemctl enable nginx
                    ;;
            esac
        fi
        
        # 配置 nginx
        cat > /etc/nginx/sites-available/iptv-tools << 'EOF'
server {
    listen 80;
    server_name _;
    
    # API 代理
    location /api/ {
        proxy_pass http://127.0.0.1:8000/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    # 静态文件（如果有前端）
    location / {
        root /opt/iptv-tools/web/dist;
        try_files $uri $uri/ /index.html;
    }
}
EOF
        
        ln -sf /etc/nginx/sites-available/iptv-tools /etc/nginx/sites-enabled/
        rm -f /etc/nginx/sites-enabled/default
        
        nginx -t
        systemctl restart nginx
        
        log_success "nginx 配置完成"
    fi
}

# 健康检查
health_check() {
    log_info "执行健康检查..."
    
    # 检查容器
    if docker ps --format '{{.Names}}' | grep -q iptv-api; then
        log_success "API 容器运行中"
    else
        log_error "API 容器未运行"
        docker-compose logs api 2>/dev/null || docker compose logs api 2>/dev/null || true
    fi
    
    if docker ps --format '{{.Names}}' | grep -q iptv-scheduler; then
        log_success "Scheduler 容器运行中"
    else
        log_warning "Scheduler 容器未运行"
    fi
    
    # API 健康检查
    sleep 3
    if curl -s http://localhost:8000/api/stats > /dev/null 2>&1; then
        log_success "API 健康检查通过"
    else
        log_warning "API 健康检查失败，请检查日志"
    fi
}

# 显示状态
show_status() {
    echo ""
    log_success "=========================================="
    log_success "  IPTV-Tools 生产环境部署完成！"
    log_success "=========================================="
    echo ""
    log_info "安装目录：$INSTALL_DIR"
    echo ""
    log_info "服务状态:"
    echo ""
    echo "  查看状态：docker-compose ps"
    echo "  查看日志：docker-compose logs -f"
    echo ""
    log_info "访问地址:"
    echo ""
    echo "  API:  http://localhost:8000"
    if [ "$SETUP_NGINX" = true ]; then
        echo "  Web:  http://localhost (nginx)"
    fi
    echo ""
    log_info "管理命令:"
    echo ""
    echo "  重启服务：docker-compose restart"
    echo "  停止服务：docker-compose down"
    echo "  更新服务：docker-compose pull && docker-compose up -d"
    echo "  查看日志：docker-compose logs -f api"
    echo ""
    log_info "CLI 使用:"
    echo ""
    echo "  搜索频道：docker-compose exec api python src/main.py search \"CCTV\""
    echo "  查看统计：docker-compose exec api python src/main.py stats"
    echo ""
    log_info "防火墙配置:"
    echo ""
    echo "  已开放端口：80 (HTTP), 443 (HTTPS), 8000 (API)"
    echo ""
    echo "=========================================="
    echo ""
}

# 主函数
main() {
    echo ""
    log_info "=========================================="
    log_info "  IPTV-Tools 生产环境 Docker 部署"
    log_info "=========================================="
    echo ""
    
    # 解析参数
    INSTALL_DIR=""
    REBUILD=false
    SETUP_NGINX=false
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            --dir)
                INSTALL_DIR="$2"
                shift 2
                ;;
            --rebuild)
                REBUILD=true
                shift
                ;;
            --nginx)
                SETUP_NGINX=true
                shift
                ;;
            --help)
                echo "用法：sudo $0 [选项]"
                echo ""
                echo "选项:"
                echo "  --dir <路径>    安装目录（默认：/opt/iptv-tools）"
                echo "  --rebuild       重新构建镜像（不使用缓存）"
                echo "  --nginx         配置 nginx 反向代理"
                echo "  --help          显示帮助"
                exit 0
                ;;
            *)
                log_error "未知选项：$1"
                exit 1
                ;;
        esac
    done
    
    # 执行部署
    check_root
    check_system
    install_docker
    install_docker_compose
    setup_firewall
    setup_directory
    init_config
    build_images
    start_services
    setup_nginx
    health_check
    
    # 显示状态
    show_status
}

# 执行主函数
main "$@"
