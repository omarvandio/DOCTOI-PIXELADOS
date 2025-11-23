#!/bin/bash

# Script para subir imagen Docker a AWS ECR
# Uso: ./deploy-to-ecr.sh [region] [repository-name]

# Variables
AWS_REGION="${1:-us-east-1}"
REPOSITORY_NAME="${2:-doctoio-api}"
IMAGE_TAG="${3:-latest}"

echo "🚀 Iniciando despliegue a AWS ECR"
echo "=================================="
echo "Región: $AWS_REGION"
echo "Repositorio: $REPOSITORY_NAME"
echo "Tag: $IMAGE_TAG"
echo ""

# 1. Obtener ID de cuenta AWS
echo "📋 Obteniendo ID de cuenta AWS..."
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

if [ -z "$AWS_ACCOUNT_ID" ]; then
    echo "❌ Error: No se pudo obtener el ID de cuenta AWS"
    echo "   Verifica que AWS CLI esté configurado correctamente"
    exit 1
fi

echo "✅ Cuenta AWS: $AWS_ACCOUNT_ID"

# 2. Construir URI del repositorio
ECR_URI="$AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$REPOSITORY_NAME"
echo "📦 URI del repositorio: $ECR_URI"

# 3. Crear repositorio si no existe
echo ""
echo "🔍 Verificando si el repositorio existe..."
aws ecr describe-repositories --repository-names $REPOSITORY_NAME --region $AWS_REGION > /dev/null 2>&1

if [ $? -ne 0 ]; then
    echo "📝 Creando repositorio $REPOSITORY_NAME..."
    aws ecr create-repository \
        --repository-name $REPOSITORY_NAME \
        --region $AWS_REGION \
        --image-scanning-configuration scanOnPush=true \
        --encryption-configuration encryptionType=AES256
    
    if [ $? -eq 0 ]; then
        echo "✅ Repositorio creado exitosamente"
    else
        echo "❌ Error al crear el repositorio"
        exit 1
    fi
else
    echo "✅ Repositorio ya existe"
fi

# 4. Autenticarse en ECR
echo ""
echo "🔐 Autenticando en ECR..."
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $ECR_URI

if [ $? -ne 0 ]; then
    echo "❌ Error en la autenticación"
    exit 1
fi

echo "✅ Autenticación exitosa"

# 5. Construir imagen Docker
echo ""
echo "🏗️  Construyendo imagen Docker..."
docker build -t $REPOSITORY_NAME:$IMAGE_TAG .

if [ $? -ne 0 ]; then
    echo "❌ Error al construir la imagen"
    exit 1
fi

echo "✅ Imagen construida exitosamente"

# 6. Etiquetar imagen para ECR
echo ""
echo "🏷️  Etiquetando imagen..."
docker tag $REPOSITORY_NAME:$IMAGE_TAG $ECR_URI:$IMAGE_TAG

if [ $? -ne 0 ]; then
    echo "❌ Error al etiquetar la imagen"
    exit 1
fi

echo "✅ Imagen etiquetada: $ECR_URI:$IMAGE_TAG"

# 7. Subir imagen a ECR
echo ""
echo "⬆️  Subiendo imagen a ECR..."
docker push $ECR_URI:$IMAGE_TAG

if [ $? -ne 0 ]; then
    echo "❌ Error al subir la imagen"
    exit 1
fi

echo ""
echo "=================================="
echo "✅ ¡Despliegue completado exitosamente!"
echo ""
echo "📋 Información de la imagen:"
echo "   URI: $ECR_URI:$IMAGE_TAG"
echo ""
echo "🚀 Para usar esta imagen en ECS/Fargate:"
echo "   $ECR_URI:$IMAGE_TAG"
echo ""
