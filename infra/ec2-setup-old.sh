#!/bin/bash

# Oleve AI System - EC2 Setup Script
# This script sets up an EC2 instance for running the Oleve AI System

set -e

echo "🚀 Starting Oleve AI System EC2 setup..."

# Update system
echo "📦 Updating system packages..."
sudo apt-get update
sudo apt-get upgrade -y

# Install Docker
echo "🐳 Installing Docker..."
sudo apt-get install -y apt-transport-https ca-certificates curl gnupg lsb-release
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg
echo "deb [arch=amd64 signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io

# Install Docker Compose
echo "🐙 Installing Docker Compose..."
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Add user to docker group
sudo usermod -aG docker $USER

# Install Nginx
echo "🌐 Installing Nginx..."
sudo apt-get install -y nginx

# Install Certbot for SSL
echo "🔒 Installing Certbot for SSL certificates..."
sudo apt-get install -y certbot python3-certbot-nginx

# Create application directory
echo "📁 Creating application directory..."
sudo mkdir -p /opt/oleve
sudo chown $USER:$USER /opt/oleve

# Create systemd service
echo "⚙️ Creating systemd service..."
sudo tee /etc/systemd/system/oleve.service > /dev/null <<EOF
[Unit]
Description=Oleve AI System
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/opt/oleve
ExecStart=/usr/local/bin/docker-compose up -d
ExecStop=/usr/local/bin/docker-compose down
TimeoutStartSec=0

[Install]
WantedBy=multi-user.target
EOF

# Create logrotate configuration
echo "📝 Creating logrotate configuration..."
sudo tee /etc/logrotate.d/oleve > /dev/null <<EOF
/opt/oleve/logs/*.log {
    daily
    missingok
    rotate 7
    compress
    delaycompress
    notifempty
    create 644 root root
    postrotate
        systemctl reload oleve.service
    endscript
}
EOF

# Create monitoring script
echo "📊 Creating monitoring script..."
sudo tee /opt/oleve/monitor.sh > /dev/null <<EOF
#!/bin/bash

# Oleve AI System Monitoring Script

LOG_FILE="/opt/oleve/logs/monitor.log"
ALERT_EMAIL="admin@oleve.com"

# Create logs directory
mkdir -p /opt/oleve/logs

# Check if containers are running
check_containers() {
    if ! docker-compose ps | grep -q "Up"; then
        echo "\$(date): ERROR - Containers are not running" >> \$LOG_FILE
        # Send alert (configure your email service)
        # echo "Oleve containers are down" | mail -s "Oleve Alert" \$ALERT_EMAIL
        return 1
    fi
    return 0
}

# Check disk space
check_disk() {
    DISK_USAGE=\$(df / | awk 'NR==2 {print \$5}' | sed 's/%//')
    if [ \$DISK_USAGE -gt 80 ]; then
        echo "\$(date): WARNING - Disk usage is \${DISK_USAGE}%" >> \$LOG_FILE
    fi
}

# Check memory usage
check_memory() {
    MEMORY_USAGE=\$(free | awk 'NR==2{printf "%.0f", \$3*100/\$2}')
    if [ \$MEMORY_USAGE -gt 80 ]; then
        echo "\$(date): WARNING - Memory usage is \${MEMORY_USAGE}%" >> \$LOG_FILE
    fi
}

# Main monitoring
check_containers
check_disk
check_memory

echo "\$(date): Monitoring check completed" >> \$LOG_FILE
EOF

sudo chmod +x /opt/oleve/monitor.sh

# Create backup script
echo "💾 Creating backup script..."
sudo tee /opt/oleve/backup.sh > /dev/null <<EOF
#!/bin/bash

# Oleve AI System Backup Script

BACKUP_DIR="/opt/oleve/backups"
DATE=\$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="oleve_backup_\$DATE.tar.gz"

# Create backup directory
mkdir -p \$BACKUP_DIR

# Create backup of application data
tar -czf \$BACKUP_DIR/\$BACKUP_FILE /opt/oleve/data 2>/dev/null || true

# Keep only last 7 backups
find \$BACKUP_DIR -name "oleve_backup_*.tar.gz" -mtime +7 -delete

echo "Backup created: \$BACKUP_FILE"
EOF

sudo chmod +x /opt/oleve/backup.sh

# Setup cron jobs
echo "⏰ Setting up cron jobs..."
(crontab -l 2>/dev/null; echo "*/5 * * * * /opt/oleve/monitor.sh") | crontab -
(crontab -l 2>/dev/null; echo "0 2 * * * /opt/oleve/backup.sh") | crontab -

# Create environment file template
echo "🔧 Creating environment file template..."
tee /opt/oleve/.env.template > /dev/null <<EOF
# Oleve AI System Environment Configuration

# Application
ENVIRONMENT=production
DEBUG=false
ALLOWED_HOSTS=["your-domain.com"]

# Database
MONGODB_URI=mongodb+srv://username:password@cluster.mongodb.net/oleve
MONGODB_DATABASE=oleve

# Redis
REDIS_URL=redis://redis:6379

# Pinterest Credentials
PINTEREST_USERNAME=your_pinterest_username
PINTEREST_PASSWORD=your_pinterest_password
PINTEREST_WARMUP_MODE=full

# AI Services
GEMINI_API_KEY=your_gemini_api_key
GEMINI_DAILY_BUDGET=10.0
GEMINI_MONTHLY_BUDGET=100.0

# Rate Limiting
PINTEREST_RATE_LIMIT_PER_MIN=10
PINTEREST_RATE_LIMIT_PER_HOUR=120
AI_RATE_LIMIT_PER_MIN=30

# Feature Flags
ENABLE_WARMUP=true
ENABLE_BLIP_CAPTION=true
ENABLE_GEMINI_FALLBACK=true

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json

# Security
SECRET_KEY=your-secret-key-change-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Frontend
VITE_API_URL=https://your-domain.com
EOF

# Create setup completion script
echo "✅ Creating setup completion script..."
tee /opt/oleve/complete-setup.sh > /dev/null <<EOF
#!/bin/bash

# Complete Oleve AI System Setup

echo "🎯 Completing Oleve AI System setup..."

# Copy your application files to /opt/oleve
# git clone https://github.com/your-repo/oleve.git /opt/oleve

# Copy environment file
# cp .env.template .env
# nano .env  # Edit with your actual values

# Start the application
cd /opt/oleve
docker-compose up -d

# Enable and start systemd service
sudo systemctl enable oleve.service
sudo systemctl start oleve.service

# Setup SSL certificate (replace with your domain)
# sudo certbot --nginx -d your-domain.com

echo "🎉 Setup completed! Your Oleve AI System should be running."
echo "📊 Check status: sudo systemctl status oleve.service"
echo "📝 View logs: docker-compose logs -f"
EOF

chmod +x /opt/oleve/complete-setup.sh

echo "🎉 EC2 setup completed!"
echo ""
echo "📋 Next steps:"
echo "1. Copy your application files to /opt/oleve"
echo "2. Run: cd /opt/oleve && ./complete-setup.sh"
echo "3. Edit .env file with your actual credentials"
echo "4. Configure your domain and SSL certificate"
echo ""
echo "📊 Monitoring:"
echo "- Check status: sudo systemctl status oleve.service"
echo "- View logs: docker-compose logs -f"
echo "- Monitor: tail -f /opt/oleve/logs/monitor.log"
