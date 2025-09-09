#!/bin/bash

# Oleve AI System - Deploy da Aplicação
# Script para fazer deploy da aplicação no EC2 após criação da infraestrutura

set -e

# Configurações
INSTANCE_ID="${1:-}"
KEY_NAME="oleve-key"
REGION="us-east-1"

# Verificar parâmetros
if [ -z "$INSTANCE_ID" ]; then
    echo "❌ Uso: $0 <instance-id>"
    echo "Exemplo: $0 i-1234567890abcdef0"
    exit 1
fi

# Verificar se a instância existe
if ! aws ec2 describe-instances --instance-ids $INSTANCE_ID &> /dev/null; then
    echo "❌ Instância $INSTANCE_ID não encontrada"
    exit 1
fi

# Obter IP público da instância
echo "🔍 Obtendo IP público da instância..."
PUBLIC_IP=$(aws ec2 describe-instances \
    --instance-ids $INSTANCE_ID \
    --query 'Reservations[0].Instances[0].PublicIpAddress' \
    --output text)

if [ "$PUBLIC_IP" = "None" ]; then
    echo "❌ Instância não possui IP público"
    exit 1
fi

echo "✅ Instância encontrada: $INSTANCE_ID"
echo "🌐 IP Público: $PUBLIC_IP"

# Verificar se a chave existe
if [ ! -f "$KEY_NAME.pem" ]; then
    echo "❌ Arquivo de chave $KEY_NAME.pem não encontrado"
    echo "📋 Execute primeiro: ./infra/aws-deploy.sh <domain> <email>"
    exit 1
fi

# Verificar se a instância está rodando
echo "⏳ Aguardando instância estar rodando..."
aws ec2 wait instance-running --instance-ids $INSTANCE_ID

# Aguardar setup inicial (UserData)
echo "⏳ Aguardando setup inicial da instância (5 minutos)..."
sleep 300

# Verificar conectividade SSH
echo "🔌 Testando conectividade SSH..."
for i in {1..10}; do
    if ssh -i $KEY_NAME.pem -o ConnectTimeout=10 -o StrictHostKeyChecking=no ubuntu@$PUBLIC_IP "echo 'SSH OK'" 2>/dev/null; then
        echo "✅ SSH conectado com sucesso"
        break
    else
        echo "⏳ Tentativa $i/10 - Aguardando SSH..."
        sleep 30
    fi
    
    if [ $i -eq 10 ]; then
        echo "❌ Falha ao conectar SSH após 10 tentativas"
        exit 1
    fi
done

# Verificar se o setup foi concluído
echo "🔍 Verificando status do setup..."
if ! ssh -i $KEY_NAME.pem -o StrictHostKeyChecking=no ubuntu@$PUBLIC_IP "test -f /opt/oleve/setup.log"; then
    echo "❌ Setup da instância não foi concluído"
    echo "📋 Verifique os logs: ssh -i $KEY_NAME.pem ubuntu@$PUBLIC_IP 'sudo journalctl -u cloud-init'"
    exit 1
fi

echo "✅ Setup da instância concluído"

# Fazer deploy da aplicação
echo "🚀 Fazendo deploy da aplicação..."

# 1. Clonar repositório
echo "1️⃣ Clonando repositório..."
ssh -i $KEY_NAME.pem -o StrictHostKeyChecking=no ubuntu@$PUBLIC_IP << 'EOF'
cd /opt/oleve

# Limpar diretório se existir
rm -rf .git

# Clonar repositório (substitua pela URL do seu repo)
echo "⚠️  IMPORTANTE: Configure a URL do seu repositório no script"
echo "📝 Edite o arquivo infra/deploy-app.sh e altere a linha:"
echo "   git clone https://github.com/seu-usuario/oleve.git ."
echo ""
echo "Pressione Enter após configurar..."
read

# git clone https://github.com/seu-usuario/oleve.git .
EOF

# 2. Configurar variáveis de ambiente
echo "2️⃣ Configurando variáveis de ambiente..."
ssh -i $KEY_NAME.pem -o StrictHostKeyChecking=no ubuntu@$PUBLIC_IP << 'EOF'
cd /opt/oleve

if [ ! -f .env ]; then
    cp .env.template .env
    echo "⚠️  Configure o arquivo .env com suas credenciais"
    echo "📝 Edite: nano .env"
    echo ""
    echo "Variáveis obrigatórias:"
    echo "- PINTEREST_EMAIL: seu-email@example.com"
    echo "- PINTEREST_PASSWORD: sua-senha"
    echo "- PINTEREST_USERNAME: seu-usuario"
    echo "- OPENAI_API_KEY: sua-chave-openai"
    echo "- GOOGLE_API_KEY: sua-chave-google"
    echo "- SECRET_KEY: chave-secreta-aleatoria"
    echo ""
    echo "Pressione Enter após configurar..."
    read
fi
EOF

# 3. Iniciar aplicação
echo "3️⃣ Iniciando aplicação..."
ssh -i $KEY_NAME.pem -o StrictHostKeyChecking=no ubuntu@$PUBLIC_IP << 'EOF'
cd /opt/oleve

# Parar containers se estiverem rodando
docker-compose down

# Fazer pull das imagens mais recentes
docker-compose pull

# Iniciar aplicação
docker-compose up -d

# Aguardar inicialização
sleep 30

# Verificar status
docker-compose ps
EOF

# 4. Verificar saúde da aplicação
echo "4️⃣ Verificando saúde da aplicação..."
for i in {1..10}; do
    if curl -s "http://$PUBLIC_IP/health" | grep -q "ok"; then
        echo "✅ Aplicação saudável"
        break
    else
        echo "⏳ Tentativa $i/10 - Aguardando aplicação..."
        sleep 30
    fi
    
    if [ $i -eq 10 ]; then
        echo "❌ Falha ao verificar saúde da aplicação"
        echo "📋 Verifique os logs: ssh -i $KEY_NAME.pem ubuntu@$PUBLIC_IP 'docker-compose logs'"
        exit 1
    fi
done

# 5. Configurar monitoramento
echo "5️⃣ Configurando monitoramento..."
ssh -i $KEY_NAME.pem -o StrictHostKeyChecking=no ubuntu@$PUBLIC_IP << 'EOF'
cd /opt/oleve

# Criar diretórios de logs se não existirem
mkdir -p logs

# Configurar permissões
sudo chown -R oleve:oleve /opt/oleve
sudo chmod -R 755 /opt/oleve

# Habilitar serviço systemd
sudo systemctl enable oleve.service
sudo systemctl start oleve.service

# Verificar status do serviço
sudo systemctl status oleve.service --no-pager
EOF

# 6. Configurar SSL (opcional)
echo "6️⃣ Configuração SSL (opcional)..."
read -p "Deseja configurar SSL agora? (y/N): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "🔒 Configurando SSL..."
    ./infra/ssl-setup.sh $DOMAIN $EMAIL
fi

# 7. Verificação final
echo "7️⃣ Verificação final..."
ssh -i $KEY_NAME.pem -o StrictHostKeyChecking=no ubuntu@$PUBLIC_IP << 'EOF'
cd /opt/oleve

echo "📊 Status dos containers:"
docker-compose ps

echo ""
echo "📊 Status do serviço:"
sudo systemctl status oleve.service --no-pager

echo ""
echo "📊 Logs recentes:"
docker-compose logs --tail=20

echo ""
echo "📊 Recursos do sistema:"
echo "CPU: $(top -bn1 | grep 'Cpu(s)' | awk '{print $2}' | cut -d'%' -f1)%"
echo "RAM: $(free | grep Mem | awk '{printf("%.2f", $3/$2 * 100.0)}')%"
echo "DISK: $(df / | tail -1 | awk '{print $5}')"
EOF

echo ""
echo "🎉 Deploy da aplicação concluído com sucesso!"
echo "============================================="
echo ""
echo "📋 Informações de Acesso:"
echo "🌐 Frontend: http://$PUBLIC_IP"
echo "🔌 API: http://$PUBLIC_IP/api/"
echo "📊 Grafana: http://$PUBLIC_IP:3001"
echo "📈 Prometheus: http://$PUBLIC_IP:9090"
echo "🔍 Health Check: http://$PUBLIC_IP/health"
echo ""
echo "🔑 Acesso SSH:"
echo "ssh -i $KEY_NAME.pem ubuntu@$PUBLIC_IP"
echo ""
echo "📋 Comandos úteis:"
echo "- Status: docker-compose ps"
echo "- Logs: docker-compose logs -f"
echo "- Restart: docker-compose restart"
echo "- Stop: docker-compose down"
echo "- Monitor: tail -f logs/monitor.log"
echo ""
echo "📊 Monitoramento:"
echo "- CloudWatch: https://console.aws.amazon.com/cloudwatch/"
echo "- EC2 Console: https://console.aws.amazon.com/ec2/"
echo ""
echo "⚠️  Próximos passos:"
echo "1. Configure seu domínio para apontar para: $PUBLIC_IP"
echo "2. Configure SSL: ./infra/ssl-setup.sh <domain> <email>"
echo "3. Configure monitoramento: ./infra/monitoring-setup.sh"
echo "4. Teste a aplicação com um prompt simples"
echo ""
echo "🔧 Manutenção:"
echo "- Backup automático: Diário às 02:00"
echo "- Monitoramento: A cada 5 minutos"
echo "- Logs: Rotação automática (30 dias)"
echo "- Updates: Manual (recomendado mensal)"
