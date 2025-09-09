#!/bin/bash

# Oleve AI System - AWS Deploy Script
# Arquitetura: Single EC2 + Elastic IP + Docker Compose
# Otimizado para Free Tier e simplicidade operacional

set -e

# Configurações
REGION="us-east-1"
INSTANCE_TYPE="t3.micro"
KEY_NAME="oleve-key"
STACK_NAME="oleve-ai-system"
DOMAIN="${1:-}"
EMAIL="${2:-}"

# Verificar parâmetros
if [ -z "$DOMAIN" ] || [ -z "$EMAIL" ]; then
    echo "❌ Uso: $0 <domain> <email>"
    echo "Exemplo: $0 oleve.example.com admin@example.com"
    exit 1
fi

echo "🚀 Deploy do Oleve AI System na AWS"
echo "===================================="
echo "🌐 Domínio: $DOMAIN"
echo "📧 Email: $EMAIL"
echo "🏗️  Arquitetura: Single EC2 + Elastic IP"
echo "💰 Instância: $INSTANCE_TYPE (Free Tier)"
echo ""

# Verificar AWS CLI
if ! command -v aws &> /dev/null; then
    echo "❌ AWS CLI não encontrado. Instale: https://aws.amazon.com/cli/"
    exit 1
fi

# Verificar credenciais AWS
if ! aws sts get-caller-identity &> /dev/null; then
    echo "❌ AWS não configurado. Execute: aws configure"
    exit 1
fi

echo "✅ AWS configurado: $(aws sts get-caller-identity --query 'Account' --output text)"

# Criar CloudFormation template
echo "📋 Criando template CloudFormation..."
cat > infra/cloudformation.yml <<EOF
AWSTemplateFormatVersion: '2010-09-09'
Description: 'Oleve AI System - Single EC2 + Elastic IP'

Parameters:
  DomainName:
    Type: String
    Default: '$DOMAIN'
    Description: 'Domain name for the application'
  
  EmailAddress:
    Type: String
    Default: '$EMAIL'
    Description: 'Email address for notifications'

Resources:
  # VPC
  VPC:
    Type: AWS::EC2::VPC
    Properties:
      CidrBlock: 10.0.0.0/16
      EnableDnsHostnames: true
      EnableDnsSupport: true
      Tags:
        - Key: Name
          Value: !Sub '\${AWS::StackName}-VPC'

  # Internet Gateway
  InternetGateway:
    Type: AWS::EC2::InternetGateway
    Properties:
      Tags:
        - Key: Name
          Value: !Sub '\${AWS::StackName}-IGW'

  # Attach Internet Gateway to VPC
  AttachGateway:
    Type: AWS::EC2::VPCGatewayAttachment
    Properties:
      VpcId: !Ref VPC
      InternetGatewayId: !Ref InternetGateway

  # Public Subnet
  PublicSubnet:
    Type: AWS::EC2::Subnet
    Properties:
      VpcId: !Ref VPC
      CidrBlock: 10.0.1.0/24
      AvailabilityZone: !Select [0, !GetAZs '']
      MapPublicIpOnLaunch: true
      Tags:
        - Key: Name
          Value: !Sub '\${AWS::StackName}-PublicSubnet'

  # Route Table
  PublicRouteTable:
    Type: AWS::EC2::RouteTable
    Properties:
      VpcId: !Ref VPC
      Tags:
        - Key: Name
          Value: !Sub '\${AWS::StackName}-PublicRouteTable'

  # Route to Internet Gateway
  PublicRoute:
    Type: AWS::EC2::Route
    DependsOn: AttachGateway
    Properties:
      RouteTableId: !Ref PublicRouteTable
      DestinationCidrBlock: 0.0.0.0/0
      GatewayId: !Ref InternetGateway

  # Associate Route Table with Subnet
  PublicSubnetRouteTableAssociation:
    Type: AWS::EC2::SubnetRouteTableAssociation
    Properties:
      SubnetId: !Ref PublicSubnet
      RouteTableId: !Ref PublicRouteTable

  # Security Group
  SecurityGroup:
    Type: AWS::EC2::SecurityGroup
    Properties:
      GroupName: !Sub '\${AWS::StackName}-SecurityGroup'
      GroupDescription: 'Security group for Oleve AI System'
      VpcId: !Ref VPC
      SecurityGroupIngress:
        - IpProtocol: tcp
          FromPort: 22
          ToPort: 22
          CidrIp: 0.0.0.0/0
          Description: 'SSH'
        - IpProtocol: tcp
          FromPort: 80
          ToPort: 80
          CidrIp: 0.0.0.0/0
          Description: 'HTTP'
        - IpProtocol: tcp
          FromPort: 443
          ToPort: 443
          CidrIp: 0.0.0.0/0
          Description: 'HTTPS'
        - IpProtocol: tcp
          FromPort: 3000
          ToPort: 3000
          CidrIp: 0.0.0.0/0
          Description: 'Frontend'
        - IpProtocol: tcp
          FromPort: 8000
          ToPort: 8000
          CidrIp: 0.0.0.0/0
          Description: 'API'
        - IpProtocol: tcp
          FromPort: 9090
          ToPort: 9090
          CidrIp: 0.0.0.0/0
          Description: 'Prometheus'
        - IpProtocol: tcp
          FromPort: 3001
          ToPort: 3001
          CidrIp: 0.0.0.0/0
          Description: 'Grafana'
      SecurityGroupEgress:
        - IpProtocol: -1
          CidrIp: 0.0.0.0/0
          Description: 'All outbound traffic'
      Tags:
        - Key: Name
          Value: !Sub '\${AWS::StackName}-SecurityGroup'

  # IAM Role
  EC2Role:
    Type: AWS::IAM::Role
    Properties:
      RoleName: !Sub '\${AWS::StackName}-EC2Role'
      AssumeRolePolicyDocument:
        Version: '2012-10-17'
        Statement:
          - Effect: Allow
            Principal:
              Service: ec2.amazonaws.com
            Action: sts:AssumeRole
      ManagedPolicyArns:
        - arn:aws:iam::aws:policy/CloudWatchAgentServerPolicy
        - arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore
      Policies:
        - PolicyName: OlevePolicy
          PolicyDocument:
            Version: '2012-10-17'
            Statement:
              - Effect: Allow
                Action:
                  - logs:CreateLogGroup
                  - logs:CreateLogStream
                  - logs:PutLogEvents
                  - logs:DescribeLogGroups
                  - logs:DescribeLogStreams
                Resource: '*'
              - Effect: Allow
                Action:
                  - s3:GetObject
                  - s3:PutObject
                  - s3:DeleteObject
                Resource: !Sub 'arn:aws:s3:::oleve-*/*'

  # IAM Instance Profile
  EC2InstanceProfile:
    Type: AWS::IAM::InstanceProfile
    Properties:
      InstanceProfileName: !Sub '\${AWS::StackName}-EC2Profile'
      Roles:
        - !Ref EC2Role

  # EC2 Instance
  EC2Instance:
    Type: AWS::EC2::Instance
    Properties:
      InstanceType: $INSTANCE_TYPE
      ImageId: ami-0c02fb55956c7d316  # Ubuntu 22.04 LTS (us-east-1)
      KeyName: !Ref KeyName
      IamInstanceProfile: !Ref EC2InstanceProfile
      SecurityGroupIds:
        - !Ref SecurityGroup
      SubnetId: !Ref PublicSubnet
      BlockDeviceMappings:
        - DeviceName: /dev/sda1
          Ebs:
            VolumeSize: 8
            VolumeType: gp2
            DeleteOnTermination: true
            Encrypted: true
      UserData:
        Fn::Base64: !Sub |
          #!/bin/bash
          set -e
          
          # Atualizar sistema
          apt update && apt upgrade -y
          
          # Instalar dependências
          apt install -y curl wget git unzip htop tree vim nano ufw fail2ban logrotate cron nginx certbot python3-certbot-nginx
          
          # Instalar Docker
          curl -fsSL https://get.docker.com -o get-docker.sh
          sh get-docker.sh
          
          # Instalar Docker Compose
          curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-\$(uname -s)-\$(uname -m)" -o /usr/local/bin/docker-compose
          chmod +x /usr/local/bin/docker-compose
          
          # Criar diretório da aplicação
          mkdir -p /opt/oleve
          cd /opt/oleve
          
          # Configurar firewall
          ufw --force enable
          ufw default deny incoming
          ufw default allow outgoing
          ufw allow ssh
          ufw allow 80
          ufw allow 443
          ufw allow 3000
          ufw allow 8000
          ufw allow 9090
          ufw allow 3001
          
          # Configurar fail2ban
          systemctl enable fail2ban
          systemctl start fail2ban
          
          # Criar usuário de sistema
          useradd -r -s /bin/false oleve
          usermod -aG docker oleve
          
          # Configurar systemd service
          cat > /etc/systemd/system/oleve.service << 'SERVICE_EOF'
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
          SERVICE_EOF
          
          # Habilitar serviço
          systemctl daemon-reload
          systemctl enable oleve.service
          
          # Configurar Nginx
          cat > /etc/nginx/sites-available/oleve << 'NGINX_EOF'
          server {
              listen 80;
              server_name _;
              
              location /health {
                  proxy_pass http://localhost:8000/health;
                  proxy_set_header Host \$host;
                  proxy_set_header X-Real-IP \$remote_addr;
              }
              
              location /api/ {
                  proxy_pass http://localhost:8000/;
                  proxy_set_header Host \$host;
                  proxy_set_header X-Real-IP \$remote_addr;
                  proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
                  proxy_set_header X-Forwarded-Proto \$scheme;
                  
                  proxy_http_version 1.1;
                  proxy_set_header Upgrade \$http_upgrade;
                  proxy_set_header Connection "upgrade";
              }
              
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
              
              location / {
                  proxy_pass http://localhost:3000;
                  proxy_set_header Host \$host;
                  proxy_set_header X-Real-IP \$remote_addr;
                  proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
                  proxy_set_header X-Forwarded-Proto \$scheme;
              }
          }
          NGINX_EOF
          
          # Ativar site
          ln -sf /etc/nginx/sites-available/oleve /etc/nginx/sites-enabled/
          rm -f /etc/nginx/sites-enabled/default
          systemctl enable nginx
          systemctl restart nginx
          
          # Configurar permissões
          chown -R oleve:oleve /opt/oleve
          chmod -R 755 /opt/oleve
          
          # Log de conclusão
          echo "EC2 setup completed at \$(date)" > /opt/oleve/setup.log
          
      Tags:
        - Key: Name
          Value: !Sub '\${AWS::StackName}-EC2'
        - Key: Project
          Value: OleveAI
        - Key: Environment
          Value: Production

  # Elastic IP
  ElasticIP:
    Type: AWS::EC2::EIP
    Properties:
      Domain: vpc
      InstanceId: !Ref EC2Instance
      Tags:
        - Key: Name
          Value: !Sub '\${AWS::StackName}-EIP'

  # Route53 Hosted Zone (se o domínio não existir)
  HostedZone:
    Type: AWS::Route53::HostedZone
    Properties:
      Name: !Ref DomainName
      HostedZoneConfig:
        Comment: !Sub 'Hosted zone for \${DomainName}'

  # Route53 A Record
  DNSRecord:
    Type: AWS::Route53::RecordSet
    Properties:
      HostedZoneId: !Ref HostedZone
      Name: !Ref DomainName
      Type: A
      TTL: '300'
      ResourceRecords:
        - !GetAtt ElasticIP.AllocationId

  # CloudWatch Alarms
  CPUAlarm:
    Type: AWS::CloudWatch::Alarm
    Properties:
      AlarmName: !Sub '\${AWS::StackName}-HighCPU'
      AlarmDescription: 'High CPU utilization'
      MetricName: CPUUtilization
      Namespace: AWS/EC2
      Statistic: Average
      Period: 300
      EvaluationPeriods: 2
      Threshold: 80
      ComparisonOperator: GreaterThanThreshold
      Dimensions:
        - Name: InstanceId
          Value: !Ref EC2Instance
      AlarmActions:
        - !Sub 'arn:aws:sns:${AWS::Region}:${AWS::AccountId}:oleve-alerts'

  MemoryAlarm:
    Type: AWS::CloudWatch::Alarm
    Properties:
      AlarmName: !Sub '\${AWS::StackName}-HighMemory'
      AlarmDescription: 'High memory utilization'
      MetricName: MemoryUtilization
      Namespace: System/Linux
      Statistic: Average
      Period: 300
      EvaluationPeriods: 2
      Threshold: 85
      ComparisonOperator: GreaterThanThreshold
      Dimensions:
        - Name: InstanceId
          Value: !Ref EC2Instance
      AlarmActions:
        - !Sub 'arn:aws:sns:${AWS::Region}:${AWS::AccountId}:oleve-alerts'

  DiskAlarm:
    Type: AWS::CloudWatch::Alarm
    Properties:
      AlarmName: !Sub '\${AWS::StackName}-HighDisk'
      AlarmDescription: 'High disk utilization'
      MetricName: DiskSpaceUtilization
      Namespace: System/Linux
      Statistic: Average
      Period: 300
      EvaluationPeriods: 2
      Threshold: 80
      ComparisonOperator: GreaterThanThreshold
      Dimensions:
        - Name: InstanceId
          Value: !Ref EC2Instance
      AlarmActions:
        - !Sub 'arn:aws:sns:${AWS::Region}:${AWS::AccountId}:oleve-alerts'

Outputs:
  InstanceId:
    Description: 'EC2 Instance ID'
    Value: !Ref EC2Instance
    Export:
      Name: !Sub '\${AWS::StackName}-InstanceId'

  PublicIP:
    Description: 'Public IP Address'
    Value: !GetAtt ElasticIP.AllocationId
    Export:
      Name: !Sub '\${AWS::StackName}-PublicIP'

  PublicDNS:
    Description: 'Public DNS Name'
    Value: !GetAtt ElasticIP.AllocationId
    Export:
      Name: !Sub '\${AWS::StackName}-PublicDNS'

  DomainName:
    Description: 'Domain Name'
    Value: !Ref DomainName
    Export:
      Name: !Sub '\${AWS::StackName}-DomainName'

  HostedZoneId:
    Description: 'Route53 Hosted Zone ID'
    Value: !Ref HostedZone
    Export:
      Name: !Sub '\${AWS::StackName}-HostedZoneId'

  SecurityGroupId:
    Description: 'Security Group ID'
    Value: !Ref SecurityGroup
    Export:
      Name: !Sub '\${AWS::StackName}-SecurityGroupId'
EOF

# Criar EC2 Key Pair
echo "🔑 Criando EC2 Key Pair..."
aws ec2 create-key-pair \
    --key-name $KEY_NAME \
    --query 'KeyMaterial' \
    --output text > $KEY_NAME.pem

chmod 400 $KEY_NAME.pem
echo "✅ Key Pair criado: $KEY_NAME.pem"

# Deploy CloudFormation Stack
echo "🚀 Deployando CloudFormation Stack..."
aws cloudformation create-stack \
    --stack-name $STACK_NAME \
    --template-body file://infra/cloudformation.yml \
    --parameters \
        ParameterKey=DomainName,ParameterValue=$DOMAIN \
        ParameterKey=EmailAddress,ParameterValue=$EMAIL \
    --capabilities CAPABILITY_NAMED_IAM \
    --tags \
        Key=Project,Value=OleveAI \
        Key=Environment,Value=Production \
        Key=Architecture,Value=SingleEC2

echo "⏳ Aguardando criação do stack..."
aws cloudformation wait stack-create-complete --stack-name $STACK_NAME

# Obter outputs
echo "📋 Obtendo informações do stack..."
INSTANCE_ID=$(aws cloudformation describe-stacks \
    --stack-name $STACK_NAME \
    --query 'Stacks[0].Outputs[?OutputKey==`InstanceId`].OutputValue' \
    --output text)

PUBLIC_IP=$(aws cloudformation describe-stacks \
    --stack-name $STACK_NAME \
    --query 'Stacks[0].Outputs[?OutputKey==`PublicIP`].OutputValue' \
    --output text)

HOSTED_ZONE_ID=$(aws cloudformation describe-stacks \
    --stack-name $STACK_NAME \
    --query 'Stacks[0].Outputs[?OutputKey==`HostedZoneId`].OutputValue' \
    --output text)

echo ""
echo "🎉 Deploy concluído com sucesso!"
echo "================================="
echo ""
echo "📋 Informações da Infraestrutura:"
echo "🏗️  Stack Name: $STACK_NAME"
echo "🖥️  EC2 Instance ID: $INSTANCE_ID"
echo "🌐 Public IP: $PUBLIC_IP"
echo "🔗 Domain: $DOMAIN"
echo "📍 Hosted Zone ID: $HOSTED_ZONE_ID"
echo ""
echo "📋 Próximos passos:"
echo "1. Configure DNS do seu domínio para apontar para: $PUBLIC_IP"
echo "2. Aguarde propagação DNS (pode levar até 24h)"
echo "3. Configure SSL: ./infra/ssl-setup.sh $DOMAIN $EMAIL"
echo "4. Deploy da aplicação: ./infra/deploy-app.sh $INSTANCE_ID"
echo ""
echo "🔑 Acesso SSH:"
echo "ssh -i $KEY_NAME.pem ubuntu@$PUBLIC_IP"
echo ""
echo "📊 Monitoramento:"
echo "- CloudWatch: https://console.aws.amazon.com/cloudwatch/"
echo "- EC2 Console: https://console.aws.amazon.com/ec2/"
echo "- Route53: https://console.aws.amazon.com/route53/"
echo ""
echo "💰 Custos Estimados (Free Tier):"
echo "- EC2 t3.micro: $0.00/mês (12 meses)"
echo "- EBS Storage: $0.00/mês (30 GB)"
echo "- Data Transfer: $0.00/mês (15 GB)"
echo "- Route53: $0.00/mês (1 hosted zone)"
echo "- Total: $0.00/mês"
echo ""
echo "⚠️  Lembre-se:"
echo "- Mantenha o arquivo $KEY_NAME.pem seguro"
echo "- Configure alertas de billing na AWS"
echo "- Faça backup regular dos dados"
echo "- Monitore o uso de recursos"
