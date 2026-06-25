#!/bin/bash
# ============================================================
# 曹杨新村 · 公众投诉标注平台 — 一键部署脚本
# 适用系统: Ubuntu 22.04 / 24.04 LTS
# 用法:
#   chmod +x crowdmap_deploy.sh
#   sudo ./crowdmap_deploy.sh
# ============================================================
set -e

# ── 配置区（按需修改）─────────────────────────────────────
APP_DIR="/opt/crowdmap"          # 部署目录
DOMAIN=""                        # 域名（留空则用 IP 访问）
SERVER_IP=$(curl -s ifconfig.me 2>/dev/null || echo "你的服务器IP")
# ───────────────────────────────────────────────────────────

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log()  { echo -e "${GREEN}[OK]${NC} $1"; }
warn() { echo -e "${YELLOW}[!]${NC} $1"; }
err()  { echo -e "${RED}[X]${NC} $1"; exit 1; }

# ── 检查 root ──
if [ "$EUID" -ne 0 ]; then
    err "请用 sudo 运行: sudo ./crowdmap_deploy.sh"
fi

log "===== 曹杨新村投诉标注平台 部署脚本 ====="

# ── 1. 系统更新 & 依赖 ──
log "安装系统依赖..."
apt update -y
apt install -y python3 python3-pip python3-venv nginx curl

# ── 2. 创建目录 ──
log "创建应用目录: $APP_DIR"
mkdir -p "$APP_DIR"
mkdir -p "$APP_DIR/crowdmap_data"

# ── 3. 上传代码 ──
warn "请将以下文件上传到 $APP_DIR ："
warn "  - crowdmap_app.py"
warn "  - templates/crowdmap.html"
warn "  - crowdmap_requirements.txt"
warn ""
warn "推荐用 scp 上传（在本地 PowerShell 执行）："
warn "  scp crowdmap_app.py root@<服务器IP>:$APP_DIR/"
warn "  scp -r templates root@<服务器IP>:$APP_DIR/"
warn "  scp crowdmap_requirements.txt root@<服务器IP>:$APP_DIR/"
warn ""

# 等待用户确认上传完成
read -p "文件上传完成后按 Enter 继续..."

# ── 4. Python 虚拟环境 ──
log "配置 Python 虚拟环境..."
cd "$APP_DIR"
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r crowdmap_requirements.txt
log "依赖安装完成"

# ── 5. 测试启动 ──
log "测试 Flask 应用..."
gunicorn -w 2 -b 127.0.0.1:5000 crowdmap_app:app &
sleep 3
if curl -s http://127.0.0.1:5000 > /dev/null 2>&1; then
    log "Flask 测试通过 ✓"
else
    warn "Flask 启动检测超时，请检查日志"
fi
kill %1 2>/dev/null || true

# ── 6. systemd 服务 ──
log "配置 systemd 服务..."
cat > /etc/systemd/system/crowdmap.service << 'SERVICE'
[Unit]
Description=曹杨新村投诉标注平台
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/opt/crowdmap
Environment="PATH=/opt/crowdmap/venv/bin"
ExecStart=/opt/crowdmap/venv/bin/gunicorn -w 4 -b 127.0.0.1:5000 --access-logfile /opt/crowdmap/crowdmap_data/access.log --error-logfile /opt/crowdmap/crowdmap_data/error.log crowdmap_app:app
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
SERVICE

systemctl daemon-reload
systemctl enable crowdmap
systemctl start crowdmap
sleep 2

if systemctl is-active --quiet crowdmap; then
    log "crowdmap 服务运行中 ✓"
else
    err "服务启动失败，请检查: journalctl -u crowdmap -n 30"
fi

# ── 7. Nginx ──
log "配置 Nginx 反向代理..."
NGINX_CONF="/etc/nginx/sites-available/crowdmap"

if [ -n "$DOMAIN" ]; then
    SERVER_NAME="$DOMAIN"
else
    SERVER_NAME="_"
fi

cat > "$NGINX_CONF" << 'NGINX'
server {
    listen 80;
    server_name SERVER_NAME_PLACEHOLDER;

    client_max_body_size 10M;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /static/ {
        alias /opt/crowdmap/static/;
    }
}
NGINX

sed -i "s/SERVER_NAME_PLACEHOLDER/$SERVER_NAME/" "$NGINX_CONF"

# 启用站点
ln -sf "$NGINX_CONF" /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default

# 测试 Nginx 配置
nginx -t || err "Nginx 配置测试失败"

systemctl reload nginx
log "Nginx 配置完成 ✓"

# ── 8. 防火墙 ──
log "配置防火墙..."
if command -v ufw &> /dev/null; then
    ufw allow 80/tcp
    ufw allow 443/tcp
    ufw --force enable 2>/dev/null || true
    log "防火墙已开放 80/443 端口"
fi

# ── 9. 完成 ──
echo ""
log "============================================"
log "  部署完成！"
log ""
if [ -n "$DOMAIN" ]; then
    log "  访问地址: http://$DOMAIN"
else
    log "  访问地址: http://$SERVER_IP"
fi
log ""
log "  管理命令:"
log "    systemctl status crowdmap    # 查看状态"
log "    systemctl restart crowdmap   # 重启"
log "    journalctl -u crowdmap -n 50 # 查看日志"
log ""
log "  数据导出: http://$SERVER_IP/api/export/csv"
log "============================================" 