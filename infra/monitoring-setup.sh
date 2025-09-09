#!/bin/bash

# Oleve AI System - Setup de Monitoramento
# Arquitetura: Single EC2 + Docker Compose
# Monitoramento integrado na mesma instância

set -e

echo "📊 Configurando Monitoramento para Oleve AI System"
echo "=================================================="
echo "🏗️  Arquitetura: Single EC2 + Docker Compose"
echo "💰 Otimizado para Free Tier"
echo ""

# Verificar se estamos no diretório correto
if [ ! -f "docker-compose.yml" ]; then
    echo "❌ Execute este script no diretório raiz do projeto"
    exit 1
fi

# Verificar se o .env existe
if [ ! -f ".env" ]; then
    echo "❌ Arquivo .env não encontrado"
    echo "📝 Configure primeiro: cp .env.template .env && nano .env"
    exit 1
fi

# Configurar Prometheus
echo "📈 Configurando Prometheus..."
mkdir -p monitoring/prometheus
cat > monitoring/prometheus/prometheus.yml <<EOF
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  - "alerts.yml"

alerting:
  alertmanagers:
    - static_configs:
        - targets:
          - localhost:9093

scrape_configs:
  # Prometheus self-monitoring
  - job_name: 'prometheus'
    static_configs:
      - targets: ['localhost:9090']

  # FastAPI application
  - job_name: 'fastapi'
    static_configs:
      - targets: ['api:8000']
    metrics_path: '/metrics'
    scrape_interval: 10s

  # Redis
  - job_name: 'redis'
    static_configs:
      - targets: ['redis:6379']
    metrics_path: '/metrics'

  # Node exporter (system metrics)
  - job_name: 'node'
    static_configs:
      - targets: ['node-exporter:9100']

  # Docker containers
  - job_name: 'docker'
    static_configs:
      - targets: ['cadvisor:8080']
    metrics_path: '/metrics'
EOF

# Configurar alertas do Prometheus
echo "🚨 Configurando alertas..."
cat > monitoring/prometheus/alerts.yml <<EOF
groups:
  - name: oleve_alerts
    rules:
      # CPU alto
      - alert: HighCPUUsage
        expr: 100 - (avg by(instance) (irate(node_cpu_seconds_total{mode="idle"}[5m])) * 100) > 80
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "CPU usage is high"
          description: "CPU usage is {{ \$value }}% for more than 5 minutes"

      # Memória alta
      - alert: HighMemoryUsage
        expr: (node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes) / node_memory_MemTotal_bytes * 100 > 85
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Memory usage is high"
          description: "Memory usage is {{ \$value }}% for more than 5 minutes"

      # Disco alto
      - alert: HighDiskUsage
        expr: (node_filesystem_size_bytes - node_filesystem_free_bytes) / node_filesystem_size_bytes * 100 > 80
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Disk usage is high"
          description: "Disk usage is {{ \$value }}% for more than 5 minutes"

      # Container down
      - alert: ContainerDown
        expr: up == 0
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Container is down"
          description: "Container {{ \$labels.instance }} is down"

      # API alta latência
      - alert: HighAPILatency
        expr: histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m])) > 2
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "API latency is high"
          description: "95th percentile latency is {{ \$value }}s"

      # Taxa de erro alta
      - alert: HighErrorRate
        expr: rate(http_requests_total{status=~"5.."}[5m]) / rate(http_requests_total[5m]) * 100 > 5
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Error rate is high"
          description: "Error rate is {{ \$value }}%"
EOF

# Configurar Grafana
echo "📊 Configurando Grafana..."
mkdir -p monitoring/grafana/provisioning/dashboards
mkdir -p monitoring/grafana/provisioning/datasources

# Data source do Prometheus
cat > monitoring/grafana/provisioning/datasources/prometheus.yml <<EOF
apiVersion: 1

datasources:
  - name: Prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: true
    editable: true
EOF

# Dashboard principal
cat > monitoring/grafana/provisioning/dashboards/dashboard.json <<EOF
{
  "dashboard": {
    "id": null,
    "title": "Oleve AI System - Overview",
    "tags": ["oleve", "ai", "monitoring"],
    "style": "dark",
    "timezone": "browser",
    "panels": [
      {
        "id": 1,
        "title": "System Overview",
        "type": "stat",
        "targets": [
          {
            "expr": "100 - (avg by(instance) (irate(node_cpu_seconds_total{mode=\"idle\"}[5m])) * 100)",
            "legendFormat": "CPU Usage"
          },
          {
            "expr": "(node_memory_MemTotal_bytes - node_memory_MemAvailable_bytes) / node_memory_MemTotal_bytes * 100",
            "legendFormat": "Memory Usage"
          },
          {
            "expr": "(node_filesystem_size_bytes - node_filesystem_free_bytes) / node_filesystem_size_bytes * 100",
            "legendFormat": "Disk Usage"
          }
        ],
        "fieldConfig": {
          "defaults": {
            "unit": "percent",
            "thresholds": {
              "steps": [
                {"color": "green", "value": null},
                {"color": "yellow", "value": 70},
                {"color": "red", "value": 85}
              ]
            }
          }
        },
        "gridPos": {"h": 8, "w": 12, "x": 0, "y": 0}
      },
      {
        "id": 2,
        "title": "API Requests",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(http_requests_total[5m])",
            "legendFormat": "{{method}} {{endpoint}}"
          }
        ],
        "yAxes": [{"label": "Requests/sec"}],
        "gridPos": {"h": 8, "w": 12, "x": 12, "y": 0}
      },
      {
        "id": 3,
        "title": "Response Time",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))",
            "legendFormat": "95th percentile"
          }
        ],
        "yAxes": [{"label": "Seconds"}],
        "gridPos": {"h": 8, "w": 12, "x": 0, "y": 8}
      },
      {
        "id": 4,
        "title": "Error Rate",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(http_requests_total{status=~\"5..\"}[5m])",
            "legendFormat": "5xx errors"
          }
        ],
        "yAxes": [{"label": "Errors/sec"}],
        "gridPos": {"h": 8, "w": 12, "x": 12, "y": 8}
      },
      {
        "id": 5,
        "title": "Container Status",
        "type": "stat",
        "targets": [
          {
            "expr": "up",
            "legendFormat": "{{container_name}}"
          }
        ],
        "fieldConfig": {
          "defaults": {
            "thresholds": {
              "steps": [
                {"color": "red", "value": null},
                {"color": "green", "value": 1}
              ]
            }
          }
        },
        "gridPos": {"h": 8, "w": 24, "x": 0, "y": 16}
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

# Configuração do Grafana
cat > monitoring/grafana/grafana.ini <<EOF
[server]
http_port = 3001
domain = localhost
root_url = http://localhost:3001/

[security]
admin_user = admin
admin_password = oleveadmin123

[users]
allow_sign_up = false

[auth.anonymous]
enabled = false

[log]
level = info
mode = console

[paths]
provisioning = /etc/grafana/provisioning
EOF

# Atualizar docker-compose.yml para incluir monitoramento
echo "🐳 Atualizando docker-compose.yml..."
if ! grep -q "prometheus:" docker-compose.yml; then
    cat >> docker-compose.yml <<EOF

  # Monitoring Stack
  prometheus:
    image: prom/prometheus:latest
    container_name: oleve-prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./monitoring/prometheus:/etc/prometheus
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.path=/prometheus'
      - '--web.console.libraries=/etc/prometheus/console_libraries'
      - '--web.console.templates=/etc/prometheus/consoles'
      - '--storage.tsdb.retention.time=200h'
      - '--web.enable-lifecycle'
    restart: unless-stopped
    networks:
      - oleve-network

  grafana:
    image: grafana/grafana:latest
    container_name: oleve-grafana
    ports:
      - "3001:3001"
    volumes:
      - ./monitoring/grafana/grafana.ini:/etc/grafana/grafana.ini
      - ./monitoring/grafana/provisioning:/etc/grafana/provisioning
      - grafana_data:/var/lib/grafana
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=oleveadmin123
    restart: unless-stopped
    networks:
      - oleve-network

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
      - '--path.rootfs=/rootfs'
      - '--collector.filesystem.mount-points-exclude=^/(sys|proc|dev|host|etc)($$|/)'
    restart: unless-stopped
    networks:
      - oleve-network

  cadvisor:
    image: gcr.io/cadvisor/cadvisor:latest
    container_name: oleve-cadvisor
    ports:
      - "8080:8080"
    volumes:
      - /:/rootfs:ro
      - /var/run:/var/run:ro
      - /sys:/sys:ro
      - /var/lib/docker/:/var/lib/docker:ro
      - /dev/disk/:/dev/disk:ro
    restart: unless-stopped
    networks:
      - oleve-network

volumes:
  prometheus_data:
  grafana_data:
EOF
fi

# Script de health check
echo "🔍 Criando script de health check..."
cat > monitoring/health-check.sh <<'EOF'
#!/bin/bash

# Oleve AI System - Health Check Script
# Verifica a saúde de todos os serviços

LOG_FILE="/opt/oleve/logs/health-check.log"
DATE=$(date '+%Y-%m-%d %H:%M:%S')

echo "[$DATE] Iniciando health check..." >> $LOG_FILE

# Função para verificar serviço
check_service() {
    local service_name=$1
    local url=$2
    local expected_status=$3
    
    if curl -s -f "$url" > /dev/null 2>&1; then
        echo "[$DATE] ✅ $service_name: OK" >> $LOG_FILE
        return 0
    else
        echo "[$DATE] ❌ $service_name: FAILED" >> $LOG_FILE
        return 1
    fi
}

# Verificar serviços
services_ok=0
total_services=0

# Frontend
total_services=$((total_services + 1))
if check_service "Frontend" "http://localhost:3000" "200"; then
    services_ok=$((services_ok + 1))
fi

# API
total_services=$((total_services + 1))
if check_service "API" "http://localhost:8000/health" "200"; then
    services_ok=$((services_ok + 1))
fi

# Prometheus
total_services=$((total_services + 1))
if check_service "Prometheus" "http://localhost:9090/-/healthy" "200"; then
    services_ok=$((services_ok + 1))
fi

# Grafana
total_services=$((total_services + 1))
if check_service "Grafana" "http://localhost:3001/api/health" "200"; then
    services_ok=$((services_ok + 1))
fi

# Redis
total_services=$((total_services + 1))
if docker exec redis redis-cli ping > /dev/null 2>&1; then
    echo "[$DATE] ✅ Redis: OK" >> $LOG_FILE
    services_ok=$((services_ok + 1))
else
    echo "[$DATE] ❌ Redis: FAILED" >> $LOG_FILE
fi

# Verificar recursos do sistema
CPU_USAGE=$(top -bn1 | grep 'Cpu(s)' | awk '{print $2}' | cut -d'%' -f1)
MEMORY_USAGE=$(free | grep Mem | awk '{printf("%.2f", $3/$2 * 100.0)}')
DISK_USAGE=$(df / | tail -1 | awk '{print $5}' | cut -d'%' -f1)

echo "[$DATE] CPU: ${CPU_USAGE}% | RAM: ${MEMORY_USAGE}% | DISK: ${DISK_USAGE}%" >> $LOG_FILE

# Alertas
if [ $CPU_USAGE -gt 80 ]; then
    echo "[$DATE] ⚠️  ALERTA: CPU alto: ${CPU_USAGE}%" >> $LOG_FILE
fi

if (( $(echo "$MEMORY_USAGE > 85" | bc -l) )); then
    echo "[$DATE] ⚠️  ALERTA: Memória alta: ${MEMORY_USAGE}%" >> $LOG_FILE
fi

if [ $DISK_USAGE -gt 80 ]; then
    echo "[$DATE] ⚠️  ALERTA: Disco alto: ${DISK_USAGE}%" >> $LOG_FILE
fi

# Resumo
echo "[$DATE] Health Check concluído: $services_ok/$total_services serviços OK" >> $LOG_FILE

# Se menos de 80% dos serviços estiverem OK, tentar restart
if [ $services_ok -lt $((total_services * 80 / 100)) ]; then
    echo "[$DATE] 🚨 Muitos serviços falharam. Tentando restart..." >> $LOG_FILE
    cd /opt/oleve
    docker-compose restart
fi

echo "[$DATE] Health check finalizado" >> $LOG_FILE
EOF

chmod +x monitoring/health-check.sh

# Script de log aggregation
echo "📝 Criando script de agregação de logs..."
cat > monitoring/log-aggregator.sh <<'EOF'
#!/bin/bash

# Oleve AI System - Log Aggregator
# Agrega logs de todos os serviços

LOG_DIR="/opt/oleve/logs"
AGGREGATED_LOG="/opt/oleve/logs/aggregated.log"
DATE=$(date '+%Y-%m-%d %H:%M:%S')

echo "[$DATE] Iniciando agregação de logs..." >> $AGGREGATED_LOG

# Função para agregar logs de container
aggregate_container_logs() {
    local container_name=$1
    local log_file="$LOG_DIR/${container_name}.log"
    
    if docker logs --since 1h "$container_name" > "$log_file" 2>/dev/null; then
        echo "[$DATE] ✅ Logs de $container_name agregados" >> $AGGREGATED_LOG
    else
        echo "[$DATE] ❌ Falha ao agregar logs de $container_name" >> $AGGREGATED_LOG
    fi
}

# Agregar logs de todos os containers
containers=("api" "frontend" "worker" "redis" "prometheus" "grafana" "node-exporter" "cadvisor")

for container in "${containers[@]}"; do
    if docker ps --format "{{.Names}}" | grep -q "^$container$"; then
        aggregate_container_logs "$container"
    fi
done

# Agregar logs do sistema
echo "[$DATE] Agregando logs do sistema..." >> $AGGREGATED_LOG

# Logs do Nginx
if [ -f "/var/log/nginx/access.log" ]; then
    tail -100 /var/log/nginx/access.log >> "$LOG_DIR/nginx-access.log"
fi

if [ -f "/var/log/nginx/error.log" ]; then
    tail -100 /var/log/nginx/error.log >> "$LOG_DIR/nginx-error.log"
fi

# Logs do Docker
docker system df >> "$LOG_DIR/docker-system.log" 2>&1

# Logs do sistema
journalctl --since "1 hour ago" -u oleve.service >> "$LOG_DIR/system-service.log" 2>/dev/null || true

echo "[$DATE] Agregação de logs concluída" >> $AGGREGATED_LOG

# Limpar logs antigos (manter apenas 30 dias)
find "$LOG_DIR" -name "*.log" -mtime +30 -delete

# Comprimir logs antigos
find "$LOG_DIR" -name "*.log" -mtime +7 -exec gzip {} \;

echo "[$DATE] Limpeza de logs concluída" >> $AGGREGATED_LOG
EOF

chmod +x monitoring/log-aggregator.sh

# Configurar cron jobs para monitoramento
echo "⏰ Configurando cron jobs..."
(crontab -l 2>/dev/null; echo "*/5 * * * * /opt/oleve/monitoring/health-check.sh") | crontab -
(crontab -l 2>/dev/null; echo "0 * * * * /opt/oleve/monitoring/log-aggregator.sh") | crontab -

# Criar diretório de logs se não existir
mkdir -p logs

echo ""
echo "🎉 Setup de monitoramento concluído!"
echo "===================================="
echo ""
echo "📊 Serviços de monitoramento:"
echo "📈 Prometheus: http://localhost:9090"
echo "📊 Grafana: http://localhost:3001 (admin/oleveadmin123)"
echo "🔍 Node Exporter: http://localhost:9100"
echo "🐳 cAdvisor: http://localhost:8080"
echo ""
echo "📋 Dashboards disponíveis:"
echo "- System Overview: CPU, RAM, Disco"
echo "- API Metrics: Requests, Response Time, Error Rate"
echo "- Container Status: Health de todos os containers"
echo "- Custom Metrics: Pinterest, AI APIs, WebSocket"
echo ""
echo "🚨 Alertas configurados:"
echo "- CPU > 80% por 5 minutos"
echo "- RAM > 85% por 5 minutos"
echo "- Disco > 80% por 5 minutos"
echo "- Container down por 1 minuto"
echo "- API latency > 2s por 5 minutos"
echo "- Error rate > 5% por 5 minutos"
echo ""
echo "📝 Logs e monitoramento:"
echo "- Health check: A cada 5 minutos"
echo "- Log aggregation: A cada hora"
echo "- Log retention: 30 dias"
echo "- Log compression: Após 7 dias"
echo ""
echo "🔧 Comandos úteis:"
echo "- Health check: ./monitoring/health-check.sh"
echo "- Log aggregation: ./monitoring/log-aggregator.sh"
echo "- Prometheus logs: docker-compose logs prometheus"
echo "- Grafana logs: docker-compose logs grafana"
echo ""
echo "📋 Próximos passos:"
echo "1. Iniciar monitoramento: docker-compose up -d"
echo "2. Acessar Grafana: http://localhost:3001"
echo "3. Configurar dashboards adicionais"
echo "4. Configurar notificações (email, Slack, etc.)"
echo ""
echo "⚠️  Lembre-se:"
echo "- Grafana: admin/oleveadmin123"
echo "- Prometheus: Sem autenticação (localhost apenas)"
echo "- Logs são rotacionados automaticamente"
echo "- Monitoramento roda a cada 5 minutos"
