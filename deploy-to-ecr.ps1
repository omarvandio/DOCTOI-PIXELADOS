# Script para subir imagen Docker a AWS ECR (PowerShell)
# Uso: .\deploy-to-ecr.ps1 [-Region "us-east-1"] [-RepositoryName "doctoio-api"] [-ImageTag "latest"]

param(
    [string]$Region = "us-east-1",
    [string]$RepositoryName = "doctoio-api",
    [string]$ImageTag = "latest"
)

Write-Host "🚀 Iniciando despliegue a AWS ECR" -ForegroundColor Cyan
Write-Host "==================================" -ForegroundColor Cyan
Write-Host "Región: $Region"
Write-Host "Repositorio: $RepositoryName"
Write-Host "Tag: $ImageTag"
Write-Host ""

# 1. Obtener ID de cuenta AWS
Write-Host "📋 Obteniendo ID de cuenta AWS..." -ForegroundColor Yellow
try {
    $AWS_ACCOUNT_ID = aws sts get-caller-identity --query Account --output text
    if ([string]::IsNullOrEmpty($AWS_ACCOUNT_ID)) {
        throw "No se pudo obtener el ID de cuenta"
    }
    Write-Host "✅ Cuenta AWS: $AWS_ACCOUNT_ID" -ForegroundColor Green
} catch {
    Write-Host "❌ Error: No se pudo obtener el ID de cuenta AWS" -ForegroundColor Red
    Write-Host "   Verifica que AWS CLI esté configurado correctamente" -ForegroundColor Red
    exit 1
}

# 2. Construir URI del repositorio
$ECR_URI = "$AWS_ACCOUNT_ID.dkr.ecr.$Region.amazonaws.com/$RepositoryName"
Write-Host "📦 URI del repositorio: $ECR_URI"

# 3. Crear repositorio si no existe
Write-Host ""
Write-Host "🔍 Verificando si el repositorio existe..." -ForegroundColor Yellow

$repoExists = $false
try {
    aws ecr describe-repositories --repository-names $RepositoryName --region $Region 2>$null
    if ($LASTEXITCODE -eq 0) {
        $repoExists = $true
    }
} catch {
    $repoExists = $false
}

if (-not $repoExists) {
    Write-Host "📝 Creando repositorio $RepositoryName..." -ForegroundColor Yellow
    aws ecr create-repository `
        --repository-name $RepositoryName `
        --region $Region `
        --image-scanning-configuration scanOnPush=true `
        --encryption-configuration encryptionType=AES256
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ Repositorio creado exitosamente" -ForegroundColor Green
    } else {
        Write-Host "❌ Error al crear el repositorio" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "✅ Repositorio ya existe" -ForegroundColor Green
}

# 4. Autenticarse en ECR
Write-Host ""
Write-Host "🔐 Autenticando en ECR..." -ForegroundColor Yellow

$loginPassword = aws ecr get-login-password --region $Region
if ([string]::IsNullOrEmpty($loginPassword)) {
    Write-Host "❌ Error al obtener password de ECR" -ForegroundColor Red
    exit 1
}

echo $loginPassword | docker login --username AWS --password-stdin $ECR_URI

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Error en la autenticación" -ForegroundColor Red
    exit 1
}

Write-Host "✅ Autenticación exitosa" -ForegroundColor Green

# 5. Construir imagen Docker
Write-Host ""
Write-Host "🏗️  Construyendo imagen Docker..." -ForegroundColor Yellow
docker build -t "${RepositoryName}:${ImageTag}" .

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Error al construir la imagen" -ForegroundColor Red
    exit 1
}

Write-Host "✅ Imagen construida exitosamente" -ForegroundColor Green

# 6. Etiquetar imagen para ECR
Write-Host ""
Write-Host "🏷️  Etiquetando imagen..." -ForegroundColor Yellow
docker tag "${RepositoryName}:${ImageTag}" "${ECR_URI}:${ImageTag}"

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Error al etiquetar la imagen" -ForegroundColor Red
    exit 1
}

Write-Host "✅ Imagen etiquetada: ${ECR_URI}:${ImageTag}" -ForegroundColor Green

# 7. Subir imagen a ECR
Write-Host ""
Write-Host "⬆️  Subiendo imagen a ECR..." -ForegroundColor Yellow
docker push "${ECR_URI}:${ImageTag}"

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Error al subir la imagen" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "==================================" -ForegroundColor Cyan
Write-Host "✅ ¡Despliegue completado exitosamente!" -ForegroundColor Green
Write-Host ""
Write-Host "📋 Información de la imagen:" -ForegroundColor Cyan
Write-Host "   URI: ${ECR_URI}:${ImageTag}"
Write-Host ""
Write-Host "🚀 Para usar esta imagen en ECS/Fargate:" -ForegroundColor Cyan
Write-Host "   ${ECR_URI}:${ImageTag}"
Write-Host ""
