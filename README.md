# 

Este proyecto es una API RESTful construida con FastAPI que interactúa con AWS DynamoDB. Incluye autenticación JWT, limitación de velocidad (Rate Limiting) y documentación automática con Swagger UI.

## Características

-   **FastAPI**: Framework moderno y rápido para construir APIs.
-   **Web Scraping**: Extracción automatizada de datos del Colegio Médico del Perú (CMP).
-   **Doctors API**: Endpoints para gestión y consulta de doctores con filtros avanzados.

## Requisitos Previos

-   Python 3.8+
-   Cuenta de AWS y credenciales configuradas (o DynamoDB Local).
-   **Google Chrome** instalado (para Selenium).

## Instalación

1.  **Clonar el repositorio o navegar a la carpeta del proyecto**:
    ```bash
    cd fastapi_dynamodb_project
    ```

2.  **Crear un entorno virtual**:
    ```bash
    python -m venv venv
    ```

3.  **Activar el entorno virtual**:
    -   Windows:
        ```bash
        .\venv\Scripts\activate
        ```
    -   macOS/Linux:
        ```bash
        source venv/bin/activate
        ```

4.  **Instalar dependencias**:
    ```bash
    pip install -r requirements.txt
    ```

5.  **Configurar variables de entorno**:
    Crea un archivo `.env` en la raíz del proyecto basándote en el siguiente ejemplo:

    ```env
    AWS_ACCESS_KEY_ID=tu_access_key
    AWS_SECRET_ACCESS_KEY=tu_secret_key
    AWS_REGION=us-east-1
    DYNAMODB_TABLE=Items
    JWT_SECRET_KEY=tu_super_secreto_jwt
    JWT_ALGORITHM=HS256
    ACCESS_TOKEN_EXPIRE_MINUTES=30
    ```

## Inicialización de Base de Datos

Para crear la tabla `doctors` y cargar datos iniciales desde un JSON de scraping previo:

```bash
python init_doctors_table.py
```

## Ejecución

Para iniciar el servidor de desarrollo:

```bash
uvicorn app.main:app --reload
```

La API estará disponible en `http://127.0.0.1:8000`.

## Documentación

-   **Swagger UI**: `http://127.0.0.1:8000/docs`
-   **ReDoc**: `http://127.0.0.1:8000/redoc`

## API de Doctores (NUEVO)

### Endpoints Principales

-   `GET /doctors/`: Listar doctores.
-   `GET /doctors/{cmp}`: Obtener detalle de un doctor por CMP.
-   `POST /doctors/scan-colegio-medico`: Iniciar scraping del CMP.

### Filtros y Búsqueda

El endpoint `GET /doctors/` soporta filtros avanzados:

1.  **Por Tipo de Registro**:
    ```
    GET /doctors/?tipo=DOCTORADO
    ```
    (Búsqueda parcial, insensible a mayúsculas/minúsculas)

2.  **Por Especialidad**:
    ```
    GET /doctors/?especialidad=MEDICINA
    ```
    (Búsqueda parcial, insensible a mayúsculas/minúsculas)

3.  **Búsqueda Global (Search)**:
    ```
    GET /doctors/?search=LIMA
    ```
    Busca el término en:
    -   Nombre Completo
    -   Código CMP
    -   Consejo Regional (Ciudad)
    -   Menciones (Diplomaturas, Maestrías, etc.)

    *Ejemplo: Buscar "AUDITORIA" encontrará doctores con "DIPLOMATURA EN AUDITORÍA MÉDICA".*

## Estructura del Proyecto

```
fastapi_dynamodb_project/
├── app/
│   ├── __init__.py
│   ├── main.py           # Punto de entrada de la aplicación
│   ├── api/
│   │   └── deps.py       # Dependencias (Auth)
│   ├── core/             # Configuración, seguridad y limiter
│   ├── db/               # Conexión a DynamoDB
│   ├── models/           # Modelos Pydantic
│   ├── routers/          # Rutas de la API (Auth, Items, Doctors)
│   └── services/         # Lógica de negocio (Scraper)
├── .env                  # Variables de entorno (no commitear)
├── requirements.txt      # Dependencias
├── init_doctors_table.py # Script de inicialización de BD
└── README.md             # Documentación
```
