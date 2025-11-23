# Script para desplegar en AWS ECS/Fargate
# Uso: .\deploy-to-ecs.ps1

param(
    [string]$Region = "us-east-1",
    [string]$ClusterName = "doctoio-cluster",
    [string]$ServiceName = "doctoio-api-service",
    [string]$TaskFamily = "doctoio-api-task"
)

Write-Host "🚀 Iniciando despliegue en AWS ECS/Fargate" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Región: $Region"
Write-Host "Cluster: $ClusterName"
Write-Host "Servicio: $ServiceName"
Write-Host ""

# 1. Crear secreto en Secrets Manager con las credenciales
Write-Host "🔐 Paso 1: Creando secreto en AWS Secrets Manager..." -ForegroundColor Yellow

# Leer credenciales del archivo .env
$envContent = Get-Content .env
$awsAccessKey = ($envContent | Select-String 'AWS_ACCESS_KEY_ID=' | ForEach-Object { $_ -replace 'AWS_ACCESS_KEY_ID=', '' }).Trim()
$awsSecretKey = ($envContent | Select-String 'AWS_SECRET_ACCESS_KEY=' | ForEach-Object { $_ -replace 'AWS_SECRET_ACCESS_KEY=', '' }).Trim()
$awsSessionToken = ($envContent | Select-String 'AWS_SESSION_TOKEN=' | ForEach-Object { $_ -replace 'AWS_SESSION_TOKEN=', '' }).Trim()
$jwtSecret = ($envContent | Select-String 'JWT_SECRET_KEY=' | ForEach-Object { $_ -replace 'JWT_SECRET_KEY=', '' }).Trim()

$secretString = @{
    AWS_ACCESS_KEY_ID = $awsAccessKey
    AWS_SECRET_ACCESS_KEY = $awsSecretKey
    AWS_SESSION_TOKEN = $awsSessionToken
    JWT_SECRET_KEY = $jwtSecret
} | ConvertTo-Json -Compress

# Intentar crear el secreto
try {
    aws secretsmanager create-secret `
        --name "doctoio/credentials" `
        --description "Credenciales para DOCTOIO API" `
        --secret-string $secretString `
        --region $Region 2>$null
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ Secreto creado exitosamente" -ForegroundColor Green
    }
} catch {
    # Si ya existe, actualizarlo
    Write-Host "ℹ️  Secreto ya existe, actualizando..." -ForegroundColor Yellow
    aws secretsmanager update-secret `
        --secret-id "doctoio/credentials" `
        --secret-string $secretString `
        --region $Region
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✅ Secreto actualizado exitosamente" -ForegroundColor Green
    }
}

# 2. Crear rol de ejecución de tareas (si no existe)
Write-Host ""
Write-Host "👤 Paso 2: Verificando rol de ejecución..." -ForegroundColor Yellow

$roleExists = $false
try {
    aws iam get-role --role-name ecsTaskExecutionRole 2>$null
    if ($LASTEXITCODE -eq 0) {
        $roleExists = $true
        Write-Host "✅ Rol ecsTaskExecutionRole ya existe" -ForegroundColor Green
    }
} catch {
    $roleExists = $false
}

if (-not $roleExists) {
    Write-Host "📝 Creando rol ecsTaskExecutionRole..." -ForegroundColor Yellow
    
    $trustPolicy = @'
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Service": "ecs-tasks.amazonaws.com"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
'@
    
    aws iam create-role `
        --role-name ecsTaskExecutionRole `
        --assume-role-policy-document $trustPolicy
    
    aws iam attach-role-policy `
        --role-name ecsTaskExecutionRole `
        --policy-arn "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
    
    aws iam attach-role-policy `
        --role-name ecsTaskExecutionRole `
        --policy-arn "arn:aws:iam::aws:policy/SecretsManagerReadWrite"
    
    Write-Host "✅ Rol creado y políticas adjuntadas" -ForegroundColor Green
    Start-Sleep -Seconds 10  # Esperar a que el rol se propague
}

# 3. Crear cluster ECS (si no existe)
Write-Host ""
Write-Host "🏗️  Paso 3: Creando cluster ECS..." -ForegroundColor Yellow

aws ecs create-cluster --cluster-name $ClusterName --region $Region 2>$null

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Cluster '$ClusterName' creado" -ForegroundColor Green
} else {
    Write-Host "ℹ️  Cluster '$ClusterName' ya existe" -ForegroundColor Yellow
}

# 4. Registrar Task Definition
Write-Host ""
Write-Host "📋 Paso 4: Registrando Task Definition..." -ForegroundColor Yellow

aws ecs register-task-definition `
    --cli-input-json file://ecs-task-definition.json `
    --region $Region

if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Error al registrar Task Definition" -ForegroundColor Red
    exit 1
}

Write-Host "✅ Task Definition registrada" -ForegroundColor Green

# 5. Obtener VPC y subnets por defecto
Write-Host ""
Write-Host "🌐 Paso 5: Obteniendo configuración de red..." -ForegroundColor Yellow

$vpcId = aws ec2 describe-vpcs --filters "Name=isDefault,Values=true" --query "Vpcs[0].VpcId" --output text --region $Region
$subnets = aws ec2 describe-subnets --filters "Name=vpc-id,Values=$vpcId" --query "Subnets[*].SubnetId" --output text --region $Region
$subnetList = $subnets -split '\s+'

Write-Host "✅ VPC: $vpcId" -ForegroundColor Green
Write-Host "✅ Subnets: $($subnetList -join ', ')" -ForegroundColor Green

# 6. Crear Security Group
Write-Host ""
Write-Host "🔒 Paso 6: Creando Security Group..." -ForegroundColor Yellow

$sgName = "doctoio-api-sg"
$sgDescription = "Security group for DOCTOIO API"

# Intentar crear el security group
$sgId = aws ec2 create-security-group `
    --group-name $sgName `
    --description $sgDescription `
    --vpc-id $vpcId `
    --region $Region `
    --query 'GroupId' `
    --output text 2>$null

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Security Group creado: $sgId" -ForegroundColor Green
    
    # Agregar regla para permitir tráfico en puerto 8000
    aws ec2 authorize-security-group-ingress `
        --group-id $sgId `
        --protocol tcp `
        --port 8000 `
        --cidr 0.0.0.0/0 `
        --region $Region
    
    Write-Host "✅ Regla de ingreso agregada (puerto 8000)" -ForegroundColor Green
} else {
    # Si ya existe, obtener su ID
    $sgId = aws ec2 describe-security-groups `
        --filters "Name=group-name,Values=$sgName" "Name=vpc-id,Values=$vpcId" `
        --query "SecurityGroups[0].GroupId" `
        --output text `
        --region $Region
    
    Write-Host "ℹ️  Security Group ya existe: $sgId" -ForegroundColor Yellow
}

# 7. Crear o actualizar servicio ECS
Write-Host ""
Write-Host "🚀 Paso 7: Creando servicio ECS..." -ForegroundColor Yellow

# Verificar si el servicio ya existe
$serviceExists = $false
try {
    aws ecs describe-services `
        --cluster $ClusterName `
        --services $ServiceName `
        --region $Region `
        --query "services[0].serviceName" `
        --output text 2>$null
    
    if ($LASTEXITCODE -eq 0) {
        $serviceExists = $true
    }
} catch {
    $serviceExists = $false
}

if ($serviceExists) {
    Write-Host "🔄 Servicio ya existe, actualizando..." -ForegroundColor Yellow
    
    aws ecs update-service `
        --cluster $ClusterName `
        --service $ServiceName `
        --task-definition $TaskFamily `
        --force-new-deployment `
        --region $Region
    
    Write-Host "✅ Servicio actualizado" -ForegroundColor Green
} else {
    Write-Host "📝 Creando nuevo servicio..." -ForegroundColor Yellow
    
    $subnetConfig = ($subnetList | ForEach-Object { "subnet=$_" }) -join ','
    
    aws ecs create-service `
        --cluster $ClusterName `
        --service-name $ServiceName `
        --task-definition $TaskFamily `
        --desired-count 1 `
        --launch-type FARGATE `
        --network-configuration "awsvpcConfiguration={subnets=[$($subnetList -join ',')],securityGroups=[$sgId],assignPublicIp=ENABLED}" `
        --region $Region
    
    if ($LASTEXITCODE -ne 0) {
        Write-Host "❌ Error al crear el servicio" -ForegroundColor Red
        exit 1
    }
    
    Write-Host "✅ Servicio creado exitosamente" -ForegroundColor Green
}

# 8. Esperar a que el servicio esté estable
Write-Host ""
Write-Host "⏳ Paso 8: Esperando a que el servicio esté estable..." -ForegroundColor Yellow
Write-Host "   (Esto puede tardar 2-3 minutos)" -ForegroundColor Gray

aws ecs wait services-stable `
    --cluster $ClusterName `
    --services $ServiceName `
    --region $Region

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Servicio estable y corriendo" -ForegroundColor Green
} else {
    Write-Host "⚠️  El servicio puede estar iniciando aún" -ForegroundColor Yellow
}

# 9. Obtener IP pública de la tarea
Write-Host ""
Write-Host "🌐 Paso 9: Obteniendo IP pública..." -ForegroundColor Yellow

$taskArn = aws ecs list-tasks `
    --cluster $ClusterName `
    --service-name $ServiceName `
    --region $Region `
    --query "taskArns[0]" `
    --output text

if (-not [string]::IsNullOrEmpty($taskArn)) {
    $eniId = aws ecs describe-tasks `
        --cluster $ClusterName `
        --tasks $taskArn `
        --region $Region `
        --query "tasks[0].attachments[0].details[?name=='networkInterfaceId'].value" `
        --output text
    
    $publicIp = aws ec2 describe-network-interfaces `
        --network-interface-ids $eniId `
        --region $Region `
        --query "NetworkInterfaces[0].Association.PublicIp" `
        --output text
    
    Write-Host ""
    Write-Host "==========================================" -ForegroundColor Cyan
    Write-Host "✅ ¡Despliegue completado exitosamente!" -ForegroundColor Green
    Write-Host ""
    Write-Host "📋 Información del despliegue:" -ForegroundColor Cyan
    Write-Host "   Cluster: $ClusterName"
    Write-Host "   Servicio: $ServiceName"
    Write-Host "   Task Definition: $TaskFamily"
    Write-Host ""
    Write-Host "🌐 Acceso a la API:" -ForegroundColor Cyan
    Write-Host "   http://${publicIp}:8000" -ForegroundColor Green
    Write-Host "   Swagger UI: http://${publicIp}:8000/docs" -ForegroundColor Green
    Write-Host ""
    Write-Host "📊 Monitoreo:" -ForegroundColor Cyan
    Write-Host "   CloudWatch Logs: /ecs/doctoio-api"
    Write-Host ""
} else {
    Write-Host "⚠️  No se pudo obtener la IP pública aún" -ForegroundColor Yellow
    Write-Host "   Ejecuta este comando en unos minutos:" -ForegroundColor Yellow
    Write-Host "   aws ecs list-tasks --cluster $ClusterName --service-name $ServiceName" -ForegroundColor Gray
}
