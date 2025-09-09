#!/bin/bash

# Oleve AI System - AWS Deployment Script
# This script deploys the complete system to AWS

set -e

# Configuration
STACK_NAME="oleve-ai-system"
REGION="us-east-1"
DOMAIN=${1:-""}
EMAIL=${2:-"admin@oleve.com"}

if [ -z "$DOMAIN" ]; then
    echo "❌ Error: Domain name is required"
    echo "Usage: $0 <domain> [email]"
    echo "Example: $0 oleve.example.com admin@example.com"
    exit 1
fi

echo "🚀 Starting AWS deployment for domain: $DOMAIN"
echo "📧 Contact email: $EMAIL"
echo "🌍 Region: $REGION"

# Check AWS CLI
if ! command -v aws &> /dev/null; then
    echo "❌ AWS CLI is not installed. Please install it first."
    exit 1
fi

# Check if AWS credentials are configured
if ! aws sts get-caller-identity &> /dev/null; then
    echo "❌ AWS credentials not configured. Please run 'aws configure' first."
    exit 1
fi

# Create CloudFormation template
echo "📋 Creating CloudFormation template..."
cat > infra/cloudformation.yml <<EOF
AWSTemplateFormatVersion: '2010-09-09'
Description: 'Oleve AI System Infrastructure'

Parameters:
  DomainName:
    Type: String
    Description: Domain name for the application
    Default: $DOMAIN
  
  EmailAddress:
    Type: String
    Description: Email address for notifications
    Default: $EMAIL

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
          Value: !Sub "\${AWS::StackName}-VPC"

  # Internet Gateway
  InternetGateway:
    Type: AWS::EC2::InternetGateway
    Properties:
      Tags:
        - Key: Name
          Value: !Sub "\${AWS::StackName}-IGW"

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
          Value: !Sub "\${AWS::StackName}-PublicSubnet"

  # Route Table
  PublicRouteTable:
    Type: AWS::EC2::RouteTable
    Properties:
      VpcId: !Ref VPC
      Tags:
        - Key: Name
          Value: !Sub "\${AWS::StackName}-PublicRouteTable"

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
      GroupName: !Sub "\${AWS::StackName}-SecurityGroup"
      GroupDescription: Security group for Oleve AI System
      VpcId: !Ref VPC
      SecurityGroupIngress:
        - IpProtocol: tcp
          FromPort: 22
          ToPort: 22
          CidrIp: 0.0.0.0/0
          Description: SSH access
        - IpProtocol: tcp
          FromPort: 80
          ToPort: 80
          CidrIp: 0.0.0.0/0
          Description: HTTP access
        - IpProtocol: tcp
          FromPort: 443
          ToPort: 443
          CidrIp: 0.0.0.0/0
          Description: HTTPS access
      Tags:
        - Key: Name
          Value: !Sub "\${AWS::StackName}-SecurityGroup"

  # EC2 Instance
  EC2Instance:
    Type: AWS::EC2::Instance
    Properties:
      ImageId: ami-0c02fb55956c7d316  # Ubuntu 22.04 LTS
      InstanceType: t3.micro
      KeyName: oleve-key  # You need to create this key pair
      SecurityGroupIds:
        - !Ref SecurityGroup
      SubnetId: !Ref PublicSubnet
      IamInstanceProfile: !Ref EC2InstanceProfile
      UserData:
        Fn::Base64: !Sub |
          #!/bin/bash
          exec > >(tee /var/log/user-data.log|logger -t user-data -s 2>/dev/console) 2>&1
          
          echo "Starting Oleve AI System setup..."
          
          # Update system
          apt-get update
          apt-get upgrade -y
          
          # Install required packages
          apt-get install -y curl wget git
          
          # Download and run setup script
          curl -fsSL https://raw.githubusercontent.com/your-repo/oleve/main/infra/ec2-setup.sh | bash
          
          # Download application
          cd /opt/oleve
          git clone https://github.com/your-repo/oleve.git .
          
          # Setup environment
          cp .env.template .env
          sed -i 's/your-domain.com/${DOMAIN}/g' .env
          sed -i 's/admin@oleve.com/${EMAIL}/g' .env
          
          # Start application
          docker-compose up -d
          
          # Enable systemd service
          systemctl enable oleve.service
          systemctl start oleve.service
          
          echo "Setup completed!"
      Tags:
        - Key: Name
          Value: !Sub "\${AWS::StackName}-EC2Instance"

  # IAM Role for EC2
  EC2Role:
    Type: AWS::IAM::Role
    Properties:
      RoleName: !Sub "\${AWS::StackName}-EC2Role"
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

  # IAM Instance Profile
  EC2InstanceProfile:
    Type: AWS::IAM::InstanceProfile
    Properties:
      InstanceProfileName: !Sub "\${AWS::StackName}-InstanceProfile"
      Roles:
        - !Ref EC2Role

  # Elastic IP
  ElasticIP:
    Type: AWS::EC2::EIP
    Properties:
      Domain: vpc
      InstanceId: !Ref EC2Instance
      Tags:
        - Key: Name
          Value: !Sub "\${AWS::StackName}-ElasticIP"

  # Route53 Hosted Zone (if domain doesn't exist)
  HostedZone:
    Type: AWS::Route53::HostedZone
    Properties:
      Name: !Ref DomainName
      Tags:
        - Key: Name
          Value: !Sub "\${AWS::StackName}-HostedZone"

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

  # CloudWatch Alarm for CPU
  CPUAlarm:
    Type: AWS::CloudWatch::Alarm
    Properties:
      AlarmName: !Sub "\${AWS::StackName}-CPUAlarm"
      AlarmDescription: CPU utilization is high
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

  # CloudWatch Alarm for Memory
  MemoryAlarm:
    Type: AWS::CloudWatch::Alarm
    Properties:
      AlarmName: !Sub "\${AWS::StackName}-MemoryAlarm"
      AlarmDescription: Memory utilization is high
      MetricName: MemoryUtilization
      Namespace: System/Linux
      Statistic: Average
      Period: 300
      EvaluationPeriods: 2
      Threshold: 80
      ComparisonOperator: GreaterThanThreshold
      Dimensions:
        - Name: InstanceId
          Value: !Ref EC2Instance

Outputs:
  InstanceId:
    Description: EC2 Instance ID
    Value: !Ref EC2Instance
    Export:
      Name: !Sub "\${AWS::StackName}-InstanceId"

  PublicIP:
    Description: Public IP address
    Value: !GetAtt ElasticIP.AllocationId
    Export:
      Name: !Sub "\${AWS::StackName}-PublicIP"

  DomainName:
    Description: Domain name
    Value: !Ref DomainName
    Export:
      Name: !Sub "\${AWS::StackName}-DomainName"

  HostedZoneId:
    Description: Route53 Hosted Zone ID
    Value: !Ref HostedZone
    Export:
      Name: !Sub "\${AWS::StackName}-HostedZoneId"
EOF

# Create EC2 key pair
echo "🔑 Creating EC2 key pair..."
aws ec2 create-key-pair \
    --key-name oleve-key \
    --query 'KeyMaterial' \
    --output text > oleve-key.pem

chmod 400 oleve-key.pem
echo "✅ Key pair created: oleve-key.pem"

# Deploy CloudFormation stack
echo "☁️ Deploying CloudFormation stack..."
aws cloudformation create-stack \
    --stack-name $STACK_NAME \
    --template-body file://infra/cloudformation.yml \
    --parameters \
        ParameterKey=DomainName,ParameterValue=$DOMAIN \
        ParameterKey=EmailAddress,ParameterValue=$EMAIL \
    --capabilities CAPABILITY_NAMED_IAM \
    --region $REGION

echo "⏳ Waiting for stack creation to complete..."
aws cloudformation wait stack-create-complete \
    --stack-name $STACK_NAME \
    --region $REGION

# Get stack outputs
echo "📊 Getting stack outputs..."
INSTANCE_ID=$(aws cloudformation describe-stacks \
    --stack-name $STACK_NAME \
    --region $REGION \
    --query 'Stacks[0].Outputs[?OutputKey==`InstanceId`].OutputValue' \
    --output text)

PUBLIC_IP=$(aws cloudformation describe-stacks \
    --stack-name $STACK_NAME \
    --region $REGION \
    --query 'Stacks[0].Outputs[?OutputKey==`PublicIP`].OutputValue' \
    --output text)

echo "🎉 Deployment completed successfully!"
echo ""
echo "📋 Deployment Information:"
echo "- Instance ID: $INSTANCE_ID"
echo "- Public IP: $PUBLIC_IP"
echo "- Domain: $DOMAIN"
echo ""
echo "🔧 Next steps:"
echo "1. Wait for instance setup to complete (5-10 minutes)"
echo "2. SSH to instance: ssh -i oleve-key.pem ubuntu@$PUBLIC_IP"
echo "3. Check setup status: sudo systemctl status oleve.service"
echo "4. Setup SSL: ./infra/ssl-setup.sh $DOMAIN $EMAIL"
echo ""
echo "📊 Monitoring:"
echo "- CloudWatch alarms configured for CPU and Memory"
echo "- View logs: sudo journalctl -u oleve.service -f"
echo "- Check application: https://$DOMAIN/health"
