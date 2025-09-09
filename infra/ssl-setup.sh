#!/bin/bash

# Oleve AI System - SSL Setup Script
# This script configures SSL certificates using Let's Encrypt

set -e

DOMAIN=${1:-""}
EMAIL=${2:-"admin@oleve.com"}

if [ -z "$DOMAIN" ]; then
    echo "❌ Error: Domain name is required"
    echo "Usage: $0 <domain> [email]"
    echo "Example: $0 oleve.example.com admin@example.com"
    exit 1
fi

echo "🔒 Setting up SSL for domain: $DOMAIN"
echo "📧 Contact email: $EMAIL"

# Update Nginx configuration for the domain
echo "🌐 Updating Nginx configuration..."
sudo tee /etc/nginx/sites-available/oleve > /dev/null <<EOF
server {
    listen 80;
    server_name $DOMAIN;
    
    # Redirect all HTTP traffic to HTTPS
    return 301 https://\$server_name\$request_uri;
}

server {
    listen 443 ssl http2;
    server_name $DOMAIN;
    
    # SSL configuration will be added by certbot
    
    # Security headers
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header Referrer-Policy "strict-origin-when-cross-origin";
    
    # Gzip compression
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_types text/plain text/css text/xml text/javascript application/javascript application/xml+rss application/json;
    
    # Rate limiting
    limit_req_zone \$binary_remote_addr zone=api:10m rate=10r/s;
    limit_req_zone \$binary_remote_addr zone=ws:10m rate=30r/s;
    
    # API endpoints
    location /api/ {
        limit_req zone=api burst=20 nodelay;
        proxy_pass http://localhost:8000/;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_read_timeout 86400;
    }
    
    # WebSocket endpoints
    location /ws/ {
        limit_req zone=ws burst=50 nodelay;
        proxy_pass http://localhost:8000/ws/;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_read_timeout 86400;
        proxy_send_timeout 86400;
    }
    
    # Health check
    location /health {
        proxy_pass http://localhost:8000/health;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }
    
    # Metrics (optional, for monitoring)
    location /metrics {
        proxy_pass http://localhost:8000/metrics;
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
        try_files \$uri \$uri/ /index.html;
    }
}
EOF

# Enable the site
sudo ln -sf /etc/nginx/sites-available/oleve /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default

# Test Nginx configuration
echo "🧪 Testing Nginx configuration..."
sudo nginx -t

# Reload Nginx
echo "🔄 Reloading Nginx..."
sudo systemctl reload nginx

# Obtain SSL certificate
echo "🔐 Obtaining SSL certificate from Let's Encrypt..."
sudo certbot --nginx -d $DOMAIN --email $EMAIL --agree-tos --non-interactive

# Setup automatic renewal
echo "⏰ Setting up automatic SSL renewal..."
sudo crontab -l 2>/dev/null | { cat; echo "0 12 * * * /usr/bin/certbot renew --quiet"; } | sudo crontab -

# Create SSL renewal hook
echo "🔧 Creating SSL renewal hook..."
sudo tee /etc/letsencrypt/renewal-hooks/post/nginx-reload.sh > /dev/null <<EOF
#!/bin/bash
systemctl reload nginx
EOF

sudo chmod +x /etc/letsencrypt/renewal-hooks/post/nginx-reload.sh

# Test SSL configuration
echo "🧪 Testing SSL configuration..."
curl -I https://$DOMAIN/health

echo "🎉 SSL setup completed successfully!"
echo ""
echo "📋 SSL Information:"
echo "- Domain: https://$DOMAIN"
echo "- Certificate: /etc/letsencrypt/live/$DOMAIN/"
echo "- Auto-renewal: Configured (runs daily at 12:00)"
echo ""
echo "🔧 Management commands:"
echo "- Check certificate status: sudo certbot certificates"
echo "- Test renewal: sudo certbot renew --dry-run"
echo "- View Nginx logs: sudo tail -f /var/log/nginx/access.log"
echo "- View error logs: sudo tail -f /var/log/nginx/error.log"
