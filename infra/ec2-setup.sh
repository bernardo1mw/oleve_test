#!/bin/bash

# Oleve AI System - EC2 Setup Script
# Arquitetura: Single EC2 + Elastic IP + Docker Compose
# Otimizado para Free Tier e simplicidade operacional

set -e

echo "🚀 Configurando EC2 para Oleve AI System (Single Instance)"
echo "=========================================================="

# Verificar se é root
if [[ $EUID -eq 0 ]]; then
   echo "❌ Não execute este script como root. Use um usuário com sudo."
   exit 1
fi

# Atualizar sistema
echo "📦 Atualizando sistema..."
sudo apt update && sudo apt upgrade -y

# Instalar dependências essenciais
echo "🔧 Instalando dependências..."
sudo apt install -y \
    curl \
    wget \
    git \
    unzip \
    htop \
    tree \
    vim \
    nano \
    ufw \
    fail2ban \
    logrotate \
    cron \
    nginx \
    certbot \
    python3-certbot-nginx

# Instalar Docker
echo "🐳 Instalando Docker..."
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Instalar Docker Compose
echo "📋 Instalando Docker Compose..."
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Criar diretório da aplicação
echo "📁 Criando estrutura de diretórios..."
sudo mkdir -p /opt/oleve
sudo chown $USER:$USER /opt/oleve
cd /opt/oleve

# Criar estrutura de diretórios
mkdir -p {logs,backups,config,ssl}

# Configurar firewall
echo "🔥 Configurando firewall..."
sudo ufw --force enable
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh
sudo ufw allow 80
sudo ufw allow 443
sudo ufw allow 3000
sudo ufw allow 8000
sudo ufw allow 9090
sudo ufw allow 3001

# Configurar fail2ban
echo "🛡️ Configurando fail2ban..."
sudo systemctl enable fail2ban
sudo systemctl start fail2ban

# Criar usuário de sistema para a aplicação
echo "👤 Criando usuário de sistema..."
sudo useradd -r -s /bin/false oleve
sudo usermod -aG docker oleve

# Configurar systemd service para Docker Compose
echo "⚙️ Configurando systemd service..."
sudo tee /etc/systemd/system/oleve.service > /dev/null <<EOF
[Unit]
Description=Oleve AI System Docker Compose
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/opt/oleve
ExecStart=/usr/local/bin/docker-compose up -d
ExecStop=/usr/local/bin/docker-compose down
TimeoutStartSec=0
User=oleve
Group=oleve

[Install]
WantedBy=multi-user.target
EOF

# Configurar logrotate
echo "📝 Configurando logrotate..."
sudo tee /etc/logrotate.d/oleve > /dev/null <<EOF
/opt/oleve/logs/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 oleve oleve
    postrotate
        systemctl reload oleve.service
    endscript
}
EOF

# Script de monitoramento
echo "📊 Criando script de monitoramento..."
cat > /opt/oleve/monitor.sh <<'EOF'
#!/bin/bash

LOG_FILE="/opt/oleve/logs/monitor.log"
DATE=$(date '+%Y-%m-%d %H:%M:%S')

# Verificar Docker
if ! docker info > /dev/null 2>&1; then
    echo "[$DATE] ERROR: Docker não está rodando" >> $LOG_FILE
    systemctl restart docker
fi

# Verificar containers
CONTAINERS=$(docker ps -q | wc -l)
if [ $CONTAINERS -lt 6 ]; then
    echo "[$DATE] WARNING: Apenas $CONTAINERS containers rodando" >> $LOG_FILE
    cd /opt/oleve && docker-compose up -d
fi

# Verificar recursos
CPU_USAGE=$(top -bn1 | grep "Cpu(s)" | awk '{print $2}' | cut -d'%' -f1)
MEMORY_USAGE=$(free | grep Mem | awk '{printf("%.2f", $3/$2 * 100.0)}')
DISK_USAGE=$(df / | tail -1 | awk '{print $5}' | cut -d'%' -f1)

echo "[$DATE] CPU: ${CPU_USAGE}% | RAM: ${MEMORY_USAGE}% | DISK: ${DISK_USAGE}%" >> $LOG_FILE

# Limpar logs antigos
find /opt/oleve/logs -name "*.log" -mtime +30 -delete

# Limpar containers parados
docker container prune -f

# Limpar imagens não utilizadas (semanalmente)
if [ $(date +%u) -eq 1 ]; then
    docker image prune -f
fi
EOF

chmod +x /opt/oleve/monitor.sh

# Script de backup
echo "💾 Criando script de backup..."
cat > /opt/oleve/backup.sh <<'EOF'
#!/bin/bash

BACKUP_DIR="/opt/oleve/backups"
DATE=$(date '+%Y%m%d_%H%M%S')
LOG_FILE="/opt/oleve/logs/backup.log"

echo "[$DATE] Iniciando backup..." >> $LOG_FILE

# Criar diretório de backup
mkdir -p $BACKUP_DIR

# Backup do MongoDB (se estiver rodando)
if docker ps | grep -q mongo; then
    docker exec mongo mongodump --out /tmp/backup
    docker cp mongo:/tmp/backup $BACKUP_DIR/mongo_$DATE
    echo "[$DATE] Backup MongoDB criado" >> $LOG_FILE
fi

# Backup dos logs
tar -czf $BACKUP_DIR/logs_$DATE.tar.gz -C /opt/oleve logs/

# Backup das configurações
tar -czf $BACKUP_DIR/config_$DATE.tar.gz -C /opt/oleve config/

# Limpar backups antigos (manter apenas 7 dias)
find $BACKUP_DIR -type d -mtime +7 -exec rm -rf {} \;
find $BACKUP_DIR -name "*.tar.gz" -mtime +7 -delete

echo "[$DATE] Backup concluído" >> $LOG_FILE
EOF

chmod +x /opt/oleve/backup.sh

# Configurar cron jobs
echo "⏰ Configurando cron jobs..."
(crontab -l 2>/dev/null; echo "*/5 * * * * /opt/oleve/monitor.sh") | crontab -
(crontab -l 2>/dev/null; echo "0 2 * * * /opt/oleve/backup.sh") | crontab -

# Configurar Nginx para proxy reverso
echo "🌐 Configurando Nginx..."
sudo tee /etc/nginx/sites-available/oleve > /dev/null <<EOF
server {
    listen 80;
    server_name _;
    
    # Health check
    location /health {
        proxy_pass http://localhost:8000/health;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
    }
    
    # API
    location /api/ {
        proxy_pass http://localhost:8000/;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        
        # WebSocket support
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
    }
    
    # WebSocket
    location /ws/ {
        proxy_pass http://localhost:8000/ws/;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
    
    # Frontend
    location / {
        proxy_pass http://localhost:3000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
}
EOF

# Ativar site
sudo ln -sf /etc/nginx/sites-available/oleve /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo systemctl enable nginx
sudo systemctl restart nginx

# Configurar SSL básico (será configurado pelo ssl-setup.sh)
echo "🔒 SSL será configurado pelo script ssl-setup.sh"

# Habilitar e iniciar serviços
echo "🚀 Habilitando e iniciando serviços..."
sudo systemctl daemon-reload
sudo systemctl enable oleve.service

# Criar arquivo de template .env
echo "📝 Criando template .env..."
cat > /opt/oleve/.env.template <<'EOF'
# Oleve AI System - Environment Variables
# Copie este arquivo para .env e configure as variáveis

# App
APP_NAME=Oleve AI System
APP_VERSION=1.0.0
DEBUG=false
ENVIRONMENT=production

# Database
MONGODB_URL=mongodb://mongo:27017/oleve
MONGODB_DB=oleve

# Redis
REDIS_URL=redis://redis:6379

# Pinterest
PINTEREST_EMAIL=your-email@example.com
PINTEREST_PASSWORD=your-password
PINTEREST_USERNAME=your-username

# AI Models
OPENAI_API_KEY=your-openai-key
GOOGLE_API_KEY=your-google-key
CLIP_MODEL=ViT-B/32
BLIP_MODEL=base

# Rate Limiting
MAX_REQUESTS_PER_MINUTE=60
MAX_REQUESTS_PER_HOUR=1000

# Security
SECRET_KEY=your-secret-key-here
CORS_ORIGINS=https://your-domain.com

# Monitoring
PROMETHEUS_ENABLED=true
GRAFANA_ENABLED=true
EOF

# Criar script de setup completo
echo "📋 Criando script de setup completo..."
cat > /opt/oleve/complete-setup.sh <<'EOF'
#!/bin/bash

echo "🎯 Setup Completo do Oleve AI System"
echo "===================================="

# 1. Configurar variáveis de ambiente
echo "1️⃣ Configurando variáveis de ambiente..."
if [ ! -f .env ]; then
    cp .env.template .env
    echo "⚠️  Configure o arquivo .env com suas credenciais"
    echo "📝 Edite: nano .env"
    read -p "Pressione Enter após configurar..."
fi

# 2. Iniciar aplicação
echo "2️⃣ Iniciando aplicação..."
docker-compose up -d

# 3. Verificar status
echo "3️⃣ Verificando status..."
sleep 10
docker-compose ps

# 4. Verificar logs
echo "4️⃣ Verificando logs..."
docker-compose logs --tail=20

echo "✅ Setup completo! Acesse:"
echo "🌐 Frontend: http://localhost:3000"
echo "🔌 API: http://localhost:8000"
echo "📊 Grafana: http://localhost:3001"
echo "📈 Prometheus: http://localhost:9090"
echo ""
echo "📋 Comandos úteis:"
echo "- Status: docker-compose ps"
echo "- Logs: docker-compose logs -f"
echo "- Restart: docker-compose restart"
echo "- Stop: docker-compose down"
echo "- Monitor: tail -f logs/monitor.log"
EOF

chmod +x /opt/oleve/complete-setup.sh

# Configurar permissões
sudo chown -R oleve:oleve /opt/oleve
sudo chmod -R 755 /opt/oleve

echo ""
echo "🎉 Setup do EC2 concluído com sucesso!"
echo "======================================"
echo ""
echo "📋 Próximos passos:"
echo "1. Configure o arquivo .env:"
echo "   cd /opt/oleve"
echo "   cp .env.template .env"
echo "   nano .env"
echo ""
echo "2. Execute o setup completo:"
echo "   ./complete-setup.sh"
echo ""
echo "3. Configure SSL (após configurar domínio):"
echo "   ./infra/ssl-setup.sh your-domain.com your-email@example.com"
echo ""
echo "📊 Monitoramento:"
echo "- Logs: tail -f /opt/oleve/logs/monitor.log"
echo "- Status: systemctl status oleve.service"
echo "- Containers: docker-compose ps"
echo ""
echo "🔧 Manutenção:"
echo "- Backup: /opt/oleve/backup.sh"
echo "- Monitor: /opt/oleve/monitor.sh"
echo "- Logs: /opt/oleve/logs/"
echo ""
echo "🌐 Acessos:"
echo "- Frontend: http://localhost:3000"
echo "- API: http://localhost:8000"
echo "- Grafana: http://localhost:3001"
echo "- Prometheus: http://localhost:9090"
