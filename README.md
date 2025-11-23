# DOCTOIO IA - Backend API

API RESTful construida con FastAPI que interactúa con AWS DynamoDB para gestionar información de médicos del Colegio Médico del Perú.

## 🚀 Características

- **FastAPI**: Framework moderno y rápido para construir APIs
- **Web Scraping**: Extracción automatizada de datos del Colegio Médico del Perú (CMP)
- **Doctors API**: Endpoints para gestión y consulta de doctores con filtros avanzados
- **AWS DynamoDB**: Base de datos NoSQL escalable
- **JWT Authentication**: Seguridad mediante tokens
- **Rate Limiting**: Limitación de peticiones por IP
- **Docker**: Containerización completa

## 📋 Requisitos Previos

- Docker y Docker Compose instalados
- Credenciales de AWS configuradas

## 🐳 Instalación con Docker

### 1. Clonar el repositorio
```bash
git clone <tu-repositorio>
cd fastapi_dynamodb_project
```

### 2. Configurar variables de entorno
Crea un archivo `.env` en la raíz del proyecto:

```env
AWS_ACCESS_KEY_ID=tu_access_key
AWS_SECRET_ACCESS_KEY=tu_secret_key
AWS_SESSION_TOKEN=tu_session_token
AWS_REGION=us-east-1

JWT_SECRET_KEY=tu_super_secreto_jwt
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

### 3. Construir y ejecutar con Docker Compose
```bash
# Construir la imagen
docker-compose build

# Iniciar el servicio
docker-compose up -d

# Ver logs
docker-compose logs -f
```

### 4. Acceder a la API
- **API**: http://localhost:8000
- **Documentación Swagger**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## 🛠️ Comandos Docker útiles

```bash
# Detener el servicio
docker-compose down

# Reconstruir la imagen
docker-compose build --no-cache

# Ver logs en tiempo real
docker-compose logs -f api

# Acceder al contenedor
docker-compose exec api bash

# Reiniciar el servicio
docker-compose restart
```

## 📚 Inicialización de Base de Datos

Para crear la tabla `doctors` y cargar datos iniciales:

```bash
# Dentro del contenedor
docker-compose exec api python init_doctors_table.py
```

## 🔍 API de Doctores

### Endpoints Principales

- `GET /doctors/`: Listar doctores
- `GET /doctors/{cmp}`: Obtener detalle de un doctor por CMP
- `POST /doctors/scan-colegio-medico`: Iniciar scraping del CMP
- `DELETE /doctors/`: Eliminar todos los doctores

### Filtros y Búsqueda

El endpoint `GET /doctors/` soporta filtros avanzados:

**1. Por Tipo de Registro:**
```bash
curl "http://localhost:8000/doctors/?tipo=DOCTORADO"
```

**2. Por Especialidad:**
```bash
curl "http://localhost:8000/doctors/?especialidad=MEDICINA"
```

**3. Búsqueda Global:**
```bash
curl "http://localhost:8000/doctors/?search=LIMA"
```

Busca en:
- Nombre Completo
- Código CMP
- Consejo Regional (Ciudad)
- Menciones (Diplomaturas, Maestrías, etc.)

*Nota: La búsqueda ignora acentos (AUDITORIA encuentra AUDITORÍA)*

## 📁 Estructura del Proyecto

```
fastapi_dynamodb_project/
├── app/
│   ├── __init__.py
│   ├── main.py              # Punto de entrada
│   ├── api/
│   │   └── deps.py          # Dependencias (Auth)
│   ├── core/                # Configuración y limiter
│   ├── db/                  # Conexión a DynamoDB
│   ├── models/              # Modelos Pydantic
│   ├── routers/             # Rutas (Auth, Doctors)
│   └── services/            # Lógica de negocio (Scraper)
├── otros/                   # Archivos de desarrollo
├── .env                     # Variables de entorno
├── Dockerfile               # Configuración Docker
├── docker-compose.yml       # Orquestación de servicios
├── requirements.txt         # Dependencias Python
├── init_doctors_table.py    # Script de inicialización
└── README.md                # Documentación
```

## ⚙️ Configuración del Scraper

El scraper está configurado para:
- ✅ Procesar: DOCTORADO, ESPECIALIDAD, MAESTRIA, SUB ESPECIALIDAD
- ❌ Omitir: DIPLOMATURA
- 💾 Insertar doctores en tiempo real durante el scraping
- 🔄 Agregar múltiples especialidades por doctor

## 🔐 Seguridad

- JWT Authentication para endpoints protegidos
- Rate limiting configurado (100 req/min general, 5 req/min para scraping)
- Variables sensibles en `.env` (no incluidas en Git)

## 📝 Notas

- El scraping puede tardar varios minutos dependiendo de la cantidad de datos
- Chrome/Selenium están incluidos en la imagen Docker
- Los datos se persisten en DynamoDB (AWS)

## 🤝 Contribuir

1. Fork el proyecto
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request
