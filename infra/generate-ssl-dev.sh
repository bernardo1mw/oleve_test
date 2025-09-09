#!/bin/bash

# Oleve AI System - SSL Certificate Generator for Development
# This script generates self-signed SSL certificates for local development

set -e

SSL_DIR="./ssl"
CERT_FILE="$SSL_DIR/cert.pem"
KEY_FILE="$SSL_DIR/key.pem"

echo "🔐 Gerando certificados SSL para desenvolvimento..."

# Create SSL directory
mkdir -p "$SSL_DIR"

# Generate private key
echo "📝 Gerando chave privada..."
openssl genrsa -out "$KEY_FILE" 2048

# Generate self-signed certificate
echo "📜 Gerando certificado auto-assinado..."
openssl req -new -x509 \
    -key "$KEY_FILE" \
    -out "$CERT_FILE" \
    -days 365 \
    -subj "/C=BR/ST=SP/L=SaoPaulo/O=Oleve/CN=localhost" \
    -addext "subjectAltName=DNS:localhost,DNS:*.localhost,IP:127.0.0.1,IP:0.0.0.0"

# Set proper permissions
chmod 600 "$KEY_FILE"
chmod 644 "$CERT_FILE"

echo "✅ Certificados SSL gerados com sucesso!"
echo ""
echo "📁 Arquivos criados:"
echo "   - Chave privada: $KEY_FILE"
echo "   - Certificado: $CERT_FILE"
echo ""
echo "⚠️  IMPORTANTE:"
echo "   - Estes são certificados AUTO-ASSINADOS para desenvolvimento"
echo "   - Seu navegador mostrará aviso de segurança (normal em dev)"
echo "   - Para produção, use Let's Encrypt ou certificados válidos"
echo ""
echo "🚀 Para usar em produção:"
echo "   ./infra/ssl-setup.sh seu-dominio.com seu-email@example.com"
