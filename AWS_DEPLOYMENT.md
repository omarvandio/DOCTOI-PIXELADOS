# 🚀 Despliegue a AWS ECR

Guía paso a paso para subir la imagen Docker a AWS Elastic Container Registry (ECR).

## 📋 Prerequisitos

1. **AWS CLI instalado y configurado**
   ```bash
   aws --version
   aws configure
   ```

2. **Docker Desktop corriendo**
   ```bash
   docker --version
   ```

3. **Credenciales AWS válidas**
   - Las mismas del archivo `.env`

## 🔧 Método 1: Script Automatizado (Recomendado)

### Windows (PowerShell)
```powershell
# Ejecutar con parámetros por defecto
.\deploy-to-ecr.ps1

# O especificar parámetros personalizados
.\deploy-to-ecr.ps1 -Region "us-east-1" -RepositoryName "doctoio-api" -ImageTag "v1.0.0"
```

### Linux/Mac (Bash)
```bash
# Dar permisos de ejecución
chmod +x deploy-to-ecr.sh

# Ejecutar con parámetros por defecto
./deploy-to-ecr.sh

# O especificar parámetros personalizados
./deploy-to-ecr.sh us-east-1 doctoio-api v1.0.0
```

## 🛠️ Método 2: Comandos Manuales

### 1. Obtener ID de cuenta AWS
```bash
aws sts get-caller-identity --query Account --output text
```

### 2. Crear repositorio ECR (si no existe)
```bash
aws ecr create-repository \
    --repository-name doctoio-api \
    --region us-east-1 \
    --image-scanning-configuration scanOnPush=true \
    --encryption-configuration encryptionType=AES256
```

### 3. Autenticarse en ECR
```bash
# Obtener el login
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com
```

### 4. Construir la imagen
```bash
docker build -t doctoio-api:latest .
```

### 5. Etiquetar la imagen
```bash
docker tag doctoio-api:latest <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/doctoio-api:latest
```

### 6. Subir la imagen a ECR
```bash
docker push <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/doctoio-api:latest
```

## 📦 Verificar imagen en ECR

```bash
# Listar imágenes en el repositorio
aws ecr list-images --repository-name doctoio-api --region us-east-1

# Ver detalles de la imagen
aws ecr describe-images --repository-name doctoio-api --region us-east-1
```

## 🚀 Desplegar en AWS ECS/Fargate

Una vez que la imagen esté en ECR, puedes usarla en:

### ECS Task Definition
```json
{
  "family": "doctoio-api-task",
  "containerDefinitions": [
    {
      "name": "doctoio-api",
      "image": "<ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/doctoio-api:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "AWS_REGION",
          "value": "us-east-1"
        }
      ],
      "secrets": [
        {
          "name": "AWS_ACCESS_KEY_ID",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:doctoio/aws-credentials:AWS_ACCESS_KEY_ID::"
        },
        {
          "name": "AWS_SECRET_ACCESS_KEY",
          "valueFrom": "arn:aws:secretsmanager:us-east-1:ACCOUNT_ID:secret:doctoio/aws-credentials:AWS_SECRET_ACCESS_KEY::"
        }
      ]
    }
  ],
  "requiresCompatibilities": ["FARGATE"],
  "networkMode": "awsvpc",
  "cpu": "512",
  "memory": "1024"
}
```

## 🛡️ Roles IAM y Seguridad

El despliegue utiliza roles IAM específicos para garantizar la seguridad siguiendo el principio de menor privilegio.

### 1. ECS Task Execution Role (`executionRoleArn`)
**Rol:** `ecsTaskExecutionRole`
**Uso:** Utilizado por el agente de infraestructura de ECS (no por tu código).
**Permisos:**
- `AmazonECSTaskExecutionRolePolicy`: Permite descargar imágenes de ECR y crear logs en CloudWatch.
- `SecretsManagerReadWrite`: Permite desencriptar las credenciales guardadas en Secrets Manager para pasarlas al contenedor.

### 2. ECS Task Role (`taskRoleArn`)
**Rol:** *Opcional (No configurado actualmente)*
**Uso:** Utilizado por el código de la aplicación para acceder a servicios AWS sin credenciales.
**Nota:** Actualmente la aplicación utiliza credenciales explícitas inyectadas vía variables de entorno desde Secrets Manager, por lo que este rol no es estrictamente necesario, pero es una mejora de seguridad recomendada para el futuro.

## 🔐 Gestión de Secretos

### Opción 1: AWS Secrets Manager (Recomendado para producción)
```bash
# Crear secreto
aws secretsmanager create-secret \
    --name doctoio/aws-credentials \
    --secret-string '{
      "AWS_ACCESS_KEY_ID":"tu_access_key",
      "AWS_SECRET_ACCESS_KEY":"tu_secret_key",
      "AWS_SESSION_TOKEN":"tu_session_token",
      "JWT_SECRET_KEY":"tu_jwt_secret"
    }' \
    --region us-east-1
```

### Opción 2: Variables de entorno en ECS
Puedes pasar las variables directamente en la Task Definition (menos seguro).

## 📊 Monitoreo

### CloudWatch Logs
Los logs de la aplicación se enviarán automáticamente a CloudWatch si configuras:

```json
"logConfiguration": {
  "logDriver": "awslogs",
  "options": {
    "awslogs-group": "/ecs/doctoio-api",
    "awslogs-region": "us-east-1",
    "awslogs-stream-prefix": "ecs"
  }
}
```

## 🧹 Limpieza

### Eliminar imágenes antiguas
```bash
# Listar imágenes
aws ecr list-images --repository-name doctoio-api --region us-east-1

# Eliminar imagen específica
aws ecr batch-delete-image \
    --repository-name doctoio-api \
    --image-ids imageTag=old-tag \
    --region us-east-1
```

### Eliminar repositorio completo
```bash
aws ecr delete-repository \
    --repository-name doctoio-api \
    --region us-east-1 \
    --force
```

## ⚠️ Troubleshooting

### Error: "no basic auth credentials"
```bash
# Re-autenticarse en ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com
```

### Error: "denied: Your authorization token has expired"
```bash
# El token de ECR expira después de 12 horas, volver a autenticarse
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com
```

### Error: "RepositoryNotFoundException"
```bash
# Crear el repositorio primero
aws ecr create-repository --repository-name doctoio-api --region us-east-1
```

## 💰 Costos Estimados

- **ECR Storage**: ~$0.10 por GB/mes
- **Data Transfer**: Gratis dentro de la misma región
- **ECS Fargate**: ~$0.04048 por vCPU/hora + ~$0.004445 por GB/hora

**Ejemplo**: 1 tarea con 0.5 vCPU y 1GB RAM corriendo 24/7:
- ~$15-20 USD/mes

## 📚 Recursos Adicionales

- [AWS ECR Documentation](https://docs.aws.amazon.com/ecr/)
- [AWS ECS Documentation](https://docs.aws.amazon.com/ecs/)
- [AWS Fargate Pricing](https://aws.amazon.com/fargate/pricing/)
