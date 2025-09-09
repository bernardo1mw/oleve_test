#!/bin/bash

# Oleve AI System - Monitoring Setup Script
# This script sets up comprehensive monitoring for the system

set -e

echo "📊 Setting up monitoring for Oleve AI System..."

# Create monitoring directory
sudo mkdir -p /opt/oleve/monitoring
sudo chown $USER:$USER /opt/oleve/monitoring

# Create Prometheus configuration
echo "📈 Creating Prometheus configuration..."
cat > /opt/oleve/monitoring/prometheus.yml <<EOF
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  # - "first_rules.yml"
  # - "second_rules.yml"

scrape_configs:
  - job_name: 'oleve-api'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics'
    scrape_interval: 30s

  - job_name: 'oleve-frontend'
    static_configs:
      - targets: ['localhost:3000']
    metrics_path: '/health'
    scrape_interval: 30s

  - job_name: 'node-exporter'
    static_configs:
      - targets: ['localhost:9100']
    scrape_interval: 30s

  - job_name: 'redis-exporter'
    static_configs:
      - targets: ['localhost:9121']
    scrape_interval: 30s
EOF

# Create Grafana dashboard configuration
echo "📊 Creating Grafana dashboard..."
cat > /opt/oleve/monitoring/dashboard.json <<EOF
{
  "dashboard": {
    "id": null,
    "title": "Oleve AI System",
    "tags": ["oleve", "ai", "pinterest"],
    "timezone": "browser",
    "panels": [
      {
        "id": 1,
        "title": "API Requests",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(http_requests_total[5m])",
            "legendFormat": "{{method}} {{endpoint}}"
          }
        ],
        "gridPos": {"h": 8, "w": 12, "x": 0, "y": 0}
      },
      {
        "id": 2,
        "title": "API Response Time",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(http_request_duration_seconds_sum[5m]) / rate(http_request_duration_seconds_count[5m])",
            "legendFormat": "{{method}} {{endpoint}}"
          }
        ],
        "gridPos": {"h": 8, "w": 12, "x": 12, "y": 0}
      },
      {
        "id": 3,
        "title": "System CPU Usage",
        "type": "graph",
        "targets": [
          {
            "expr": "100 - (avg by (instance) (irate(node_cpu_seconds_total{mode=\"idle\"}[5m])) * 100)",
            "legendFormat": "CPU Usage %"
          }
        ],
        "gridPos": {"h": 8, "w": 12, "x": 0, "y": 8}
      },
      {
        "id": 4,
        "title": "System Memory Usage",
        "type": "graph",
        "targets": [
          {
            "expr": "(node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes) / node_memory_MemTotal_bytes * 100",
            "legendFormat": "Memory Usage %"
          }
        ],
        "gridPos": {"h": 8, "w": 12, "x": 12, "y": 8}
      },
      {
        "id": 5,
        "title": "Redis Memory Usage",
        "type": "graph",
        "targets": [
          {
            "expr": "redis_memory_used_bytes / redis_memory_max_bytes * 100",
            "legendFormat": "Redis Memory %"
          }
        ],
        "gridPos": {"h": 8, "w": 12, "x": 0, "y": 16}
      },
      {
        "id": 6,
        "title": "Active WebSocket Connections",
        "type": "stat",
        "targets": [
          {
            "expr": "websocket_connections_active",
            "legendFormat": "Active Connections"
          }
        ],
        "gridPos": {"h": 4, "w": 6, "x": 12, "y": 16}
      }
    ],
    "time": {
      "from": "now-1h",
      "to": "now"
    },
    "refresh": "30s"
  }
}
EOF

# Create alerting rules
echo "🚨 Creating alerting rules..."
cat > /opt/oleve/monitoring/alerts.yml <<EOF
groups:
  - name: oleve_alerts
    rules:
      - alert: HighCPUUsage
        expr: 100 - (avg by (instance) (irate(node_cpu_seconds_total{mode="idle"}[5m])) * 100) > 80
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High CPU usage on {{ $labels.instance }}"
          description: "CPU usage is above 80% for more than 5 minutes"

      - alert: HighMemoryUsage
        expr: (node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes) / node_memory_MemTotal_bytes * 100 > 80
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High memory usage on {{ $labels.instance }}"
          description: "Memory usage is above 80% for more than 5 minutes"

      - alert: HighDiskUsage
        expr: (node_filesystem_size_bytes - node_filesystem_free_bytes) / node_filesystem_size_bytes * 100 > 85
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High disk usage on {{ $labels.instance }}"
          description: "Disk usage is above 85% for more than 5 minutes"

      - alert: APIDown
        expr: up{job="oleve-api"} == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "API is down on {{ $labels.instance }}"
          description: "API has been down for more than 1 minute"

      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m]) > 0.05
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High error rate on {{ $labels.instance }}"
          description: "Error rate is above 5% for more than 5 minutes"

      - alert: HighResponseTime
        expr: rate(http_request_duration_seconds_sum[5m]) / rate(http_request_duration_seconds_count[5m]) > 2
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High response time on {{ $labels.instance }}"
          description: "Average response time is above 2 seconds for more than 5 minutes"
EOF

# Create monitoring docker-compose
echo "🐳 Creating monitoring docker-compose..."
cat > /opt/oleve/monitoring/docker-compose.yml <<EOF
version: '3.8'

services:
  prometheus:
    image: prom/prometheus:latest
    container_name: oleve-prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.console.libraries=/etc/prometheus/console_libraries'
      - '--web.console.templates=/etc/prometheus/consoles'
      - '--storage.tsdb.retention.time=200h'
      - '--web.enable-lifecycle'
    restart: unless-stopped

  grafana:
    image: grafana/grafana:latest
    container_name: oleve-grafana
    ports:
      - "3001:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=oleveadmin123
      - GF_USERS_ALLOW_SIGN_UP=false
    volumes:
      - grafana_data:/var/lib/grafana
      - ./dashboard.json:/etc/grafana/provisioning/dashboards/dashboard.json
    restart: unless-stopped

  node-exporter:
    image: prom/node-exporter:latest
    container_name: oleve-node-exporter
    ports:
      - "9100:9100"
    volumes:
      - /proc:/host/proc:ro
      - /sys:/host/sys:ro
      - /:/rootfs:ro
    command:
      - '--path.procfs=/host/proc'
      - '--path.sysfs=/host/sys'
      - '--collector.filesystem.mount-points-exclude=^/(sys|proc|dev|host|etc)($$|/)'
    restart: unless-stopped

  redis-exporter:
    image: oliver006/redis_exporter:latest
    container_name: oleve-redis-exporter
    ports:
      - "9121:9121"
    environment:
      - REDIS_ADDR=redis://redis:6379
    restart: unless-stopped

volumes:
  prometheus_data:
  grafana_data:
EOF

# Create log aggregation script
echo "📝 Creating log aggregation script..."
cat > /opt/oleve/monitoring/log-aggregator.sh <<EOF
#!/bin/bash

# Oleve AI System Log Aggregator

LOG_DIR="/opt/oleve/logs"
AGGREGATED_LOG="/opt/oleve/logs/aggregated.log"

# Create logs directory
mkdir -p \$LOG_DIR

# Function to aggregate logs
aggregate_logs() {
    echo "[\$(date '+%Y-%m-%d %H:%M:%S')] Starting log aggregation..."
    
    # Aggregate Docker logs
    docker-compose logs --timestamps --tail=1000 > \$LOG_DIR/docker.log 2>/dev/null || true
    
    # Aggregate system logs
    sudo journalctl -u oleve.service --since "1 hour ago" --no-pager > \$LOG_DIR/system.log 2>/dev/null || true
    
    # Aggregate Nginx logs
    sudo tail -n 1000 /var/log/nginx/access.log > \$LOG_DIR/nginx-access.log 2>/dev/null || true
    sudo tail -n 1000 /var/log/nginx/error.log > \$LOG_DIR/nginx-error.log 2>/dev/null || true
    
    # Create aggregated log
    {
        echo "=== DOCKER LOGS ==="
        cat \$LOG_DIR/docker.log
        echo ""
        echo "=== SYSTEM LOGS ==="
        cat \$LOG_DIR/system.log
        echo ""
        echo "=== NGINX ACCESS LOGS ==="
        cat \$LOG_DIR/nginx-access.log
        echo ""
        echo "=== NGINX ERROR LOGS ==="
        cat \$LOG_DIR/nginx-error.log
    } > \$AGGREGATED_LOG
    
    # Compress old logs
    find \$LOG_DIR -name "*.log" -mtime +7 -exec gzip {} \;
    
    echo "[\$(date '+%Y-%m-%d %H:%M:%S')] Log aggregation completed"
}

# Run aggregation
aggregate_logs
EOF

chmod +x /opt/oleve/monitoring/log-aggregator.sh

# Create health check script
echo "🏥 Creating health check script..."
cat > /opt/oleve/monitoring/health-check.sh <<EOF
#!/bin/bash

# Oleve AI System Health Check

HEALTH_FILE="/opt/oleve/monitoring/health.json"
LOG_FILE="/opt/oleve/logs/health.log"

# Create logs directory
mkdir -p /opt/oleve/logs

# Function to check service health
check_service() {
    local service=\$1
    local url=\$2
    local timeout=\${3:-10}
    
    if curl -f -s --max-time \$timeout \$url > /dev/null 2>&1; then
        echo "healthy"
    else
        echo "unhealthy"
    fi
}

# Function to check container status
check_container() {
    local container=\$1
    
    if docker ps --format "table {{.Names}}" | grep -q \$container; then
        echo "running"
    else
        echo "stopped"
    fi
}

# Function to get system metrics
get_system_metrics() {
    local cpu_usage=\$(top -bn1 | grep "Cpu(s)" | awk '{print \$2}' | cut -d'%' -f1)
    local memory_usage=\$(free | awk 'NR==2{printf "%.1f", \$3*100/\$2}')
    local disk_usage=\$(df / | awk 'NR==2 {print \$5}' | sed 's/%//')
    
    echo "{\"cpu\": \$cpu_usage, \"memory\": \$memory_usage, \"disk\": \$disk_usage}"
}

# Main health check
main() {
    echo "[\$(date '+%Y-%m-%d %H:%M:%S')] Starting health check..."
    
    # Check services
    local api_health=\$(check_service "api" "http://localhost:8000/health")
    local frontend_health=\$(check_service "frontend" "http://localhost:3000/health")
    local prometheus_health=\$(check_service "prometheus" "http://localhost:9090/-/healthy")
    local grafana_health=\$(check_service "grafana" "http://localhost:3001/api/health")
    
    # Check containers
    local api_container=\$(check_container "oleve-api")
    local frontend_container=\$(check_container "oleve-frontend")
    local redis_container=\$(check_container "oleve-redis")
    local worker_container=\$(check_container "oleve-worker")
    
    # Get system metrics
    local system_metrics=\$(get_system_metrics)
    
    # Create health report
    cat > \$HEALTH_FILE <<HEALTH_EOF
{
    "timestamp": "\$(date -u +%Y-%m-%dT%H:%M:%SZ)",
    "overall_status": "\$([ "\$api_health" = "healthy" ] && [ "\$frontend_health" = "healthy" ] && echo "healthy" || echo "unhealthy")",
    "services": {
        "api": {
            "status": "\$api_health",
            "container": "\$api_container"
        },
        "frontend": {
            "status": "\$frontend_health",
            "container": "\$frontend_container"
        },
        "redis": {
            "container": "\$redis_container"
        },
        "worker": {
            "container": "\$worker_container"
        }
    },
    "monitoring": {
        "prometheus": "\$prometheus_health",
        "grafana": "\$grafana_health"
    },
    "system": \$system_metrics
}
HEALTH_EOF
    
    echo "[\$(date '+%Y-%m-%d %H:%M:%S')] Health check completed" >> \$LOG_FILE
}

# Run health check
main
EOF

chmod +x /opt/oleve/monitoring/health-check.sh

# Setup cron jobs for monitoring
echo "⏰ Setting up monitoring cron jobs..."
(crontab -l 2>/dev/null; echo "*/5 * * * * /opt/oleve/monitoring/health-check.sh") | crontab -
(crontab -l 2>/dev/null; echo "0 * * * * /opt/oleve/monitoring/log-aggregator.sh") | crontab -

# Create monitoring startup script
echo "🚀 Creating monitoring startup script..."
cat > /opt/oleve/monitoring/start-monitoring.sh <<EOF
#!/bin/bash

# Start Oleve AI System Monitoring

echo "📊 Starting monitoring services..."

cd /opt/oleve/monitoring

# Start monitoring stack
docker-compose up -d

echo "✅ Monitoring services started!"
echo ""
echo "📊 Monitoring URLs:"
echo "- Prometheus: http://localhost:9090"
echo "- Grafana: http://localhost:3001 (admin/oleveadmin123)"
echo "- Health Check: http://localhost:8000/health"
echo ""
echo "📝 Logs:"
echo "- Health logs: tail -f /opt/oleve/logs/health.log"
echo "- Aggregated logs: tail -f /opt/oleve/logs/aggregated.log"
echo ""
echo "🔧 Management:"
echo "- Stop monitoring: cd /opt/oleve/monitoring && docker-compose down"
echo "- View logs: cd /opt/oleve/monitoring && docker-compose logs -f"
EOF

chmod +x /opt/oleve/monitoring/start-monitoring.sh

echo "🎉 Monitoring setup completed!"
echo ""
echo "📋 Monitoring Components:"
echo "- Prometheus: Metrics collection and alerting"
echo "- Grafana: Dashboards and visualization"
echo "- Node Exporter: System metrics"
echo "- Redis Exporter: Redis metrics"
echo "- Health checks: Service status monitoring"
echo "- Log aggregation: Centralized logging"
echo ""
echo "🚀 To start monitoring:"
echo "cd /opt/oleve/monitoring && ./start-monitoring.sh"
echo ""
echo "📊 Access URLs:"
echo "- Prometheus: http://localhost:9090"
echo "- Grafana: http://localhost:3001 (admin/oleveadmin123)"
echo "- Health API: http://localhost:8000/health"
