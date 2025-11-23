# 🚀 Guía Rápida: Subir Imagen a AWS ECR

## ✅ Archivos creados:
- `deploy-to-ecr.ps1` - Script PowerShell automatizado
- `deploy-to-ecr.sh` - Script Bash automatizado  
- `AWS_DEPLOYMENT.md` - Documentación completa

## 📋 Pasos para desplegar:

### 1. Configurar AWS CLI (SOLO LA PRIMERA VEZ)

```powershell
# Configurar credenciales AWS
aws configure

# Cuando te pregunte, ingresa:
AWS Access Key ID: <tu_AWS_ACCESS_KEY_ID>
AWS Secret Access Key: <tu_AWS_SECRET_ACCESS_KEY>
Default region name: us-east-1
Default output format: json
```

**NOTA**: Usa las mismas credenciales que están en tu archivo `.env`

### 2. Ejecutar el script de despliegue

```powershell
# Ejecutar script
.\deploy-to-ecr.ps1
```

El script automáticamente:
- ✅ Crea el repositorio ECR (si no existe)
- ✅ Autentica con ECR
- ✅ Construye la imagen Docker
- ✅ Etiqueta la imagen
- ✅ Sube la imagen a ECR

### 3. Verificar que la imagen se subió

```powershell
# Listar imágenes en ECR
aws ecr list-images --repository-name doctoio-api --region us-east-1
```

## 🎯 URI de la imagen

Una vez completado, la imagen estará disponible en:
```
<ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com/doctoio-api:latest
```

Donde `<ACCOUNT_ID>` es tu ID de cuenta AWS (12 dígitos).

## 🚀 Próximos pasos (Desplegar en ECS/Fargate)

1. **Crear Task Definition** en ECS
2. **Crear Cluster** (si no existe)
3. **Crear Service** usando la imagen de ECR
4. **Configurar Load Balancer** (opcional)

Ver `AWS_DEPLOYMENT.md` para instrucciones detalladas.

## ⚠️ Troubleshooting

### Error: "Unable to locate credentials"
```powershell
# Configurar AWS CLI
aws configure
```

### Error: "docker: command not found"
- Asegúrate de que Docker Desktop esté corriendo

### Error: "denied: Your authorization token has expired"
```powershell
# Re-autenticar (el token expira cada 12 horas)
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <ACCOUNT_ID>.dkr.ecr.us-east-1.amazonaws.com
```

## 💡 Comandos útiles

```powershell
# Ver tu ID de cuenta AWS
aws sts get-caller-identity

# Listar repositorios ECR
aws ecr describe-repositories --region us-east-1

# Ver imágenes en un repositorio
aws ecr describe-images --repository-name doctoio-api --region us-east-1

# Eliminar una imagen
aws ecr batch-delete-image --repository-name doctoio-api --image-ids imageTag=latest --region us-east-1
```
