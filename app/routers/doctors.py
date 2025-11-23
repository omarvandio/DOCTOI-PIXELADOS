from fastapi import APIRouter, HTTPException, Request, BackgroundTasks
from app.models.schemas import Doctor, DoctorCreate, DoctorUpdate, ScrapingRequest, ScrapingResponse, ScrapingResult, DoctorResponse
# TEMPORARY: Authentication disabled for testing
# TODO: Re-enable authentication before production deployment
# from app.api.deps import get_current_user
from app.db.dynamodb import get_table
from app.core.limiter import limiter
from botocore.exceptions import ClientError
from typing import List
import uuid
from datetime import datetime
from app.services.scraper_service import CMPScraper

router = APIRouter()

@router.post("/doctors/", response_model=Doctor, status_code=201)
@limiter.limit("100/minute")
async def create_doctor(
    request: Request, 
    doctor: DoctorCreate
):
    """
    Create a new doctor in the database.
    """
    table = get_table("doctors")
    timestamp = datetime.utcnow().isoformat()
    
    doctor_dict = doctor.dict()
    # Use licencia as cmp if provided, otherwise generate one (not ideal but fallback)
    if not doctor_dict.get("licencia"):
         doctor_dict["cmp"] = str(uuid.uuid4())[:8]
    else:
         doctor_dict["cmp"] = doctor_dict.pop("licencia")
         
    doctor_dict["created_at"] = timestamp
    doctor_dict["updated_at"] = timestamp
    
    try:
        table.put_item(Item=doctor_dict)
    except ClientError as e:
        raise HTTPException(status_code=500, detail=f"Error creating doctor: {str(e)}")
        
    return doctor_dict


from typing import List, Optional
from boto3.dynamodb.conditions import Attr
import unicodedata

def normalize_text(text):
    """Remove accents and convert to uppercase"""
    if not text: return ""
    return ''.join(c for c in unicodedata.normalize('NFD', text)
                  if unicodedata.category(c) != 'Mn').upper()

@router.get("/doctors/", response_model=List[DoctorResponse])
@limiter.limit("100/minute")
async def list_doctors(
    request: Request,
    tipo: Optional[str] = None,
    especialidad: Optional[str] = None,
    search: Optional[str] = None
):
    """
    List all doctors in the database.
    
    Optional filters:
    - **tipo**: Filter by registration type (e.g., "DOCTORADO")
    - **especialidad**: Filter by specialty name (e.g., "DOCTOR EN CIENCIAS: MEDICINA")
    - **search**: Global search by Name, CMP Code, Region, or Mentions (Accent insensitive)
    """
    table = get_table("doctors")
    
    try:
        scan_kwargs = {}
        filter_expression = None
        
        if tipo:
            # Check if tipo is in the searchable string (Partial match / LIKE behavior)
            condition = Attr("searchable_tipos").contains(normalize_text(tipo))
            filter_expression = condition
            
        if especialidad:
            # Check if especialidad is in the searchable string (Partial match / LIKE behavior)
            condition = Attr("searchable_especialidades").contains(normalize_text(especialidad))
            if filter_expression:
                filter_expression = filter_expression & condition
            else:
                filter_expression = condition
                
        if search:
            # Global search using the pre-computed normalized text field
            search_normalized = normalize_text(search)
            condition = Attr("searchable_text").contains(search_normalized)
            
            if filter_expression:
                filter_expression = filter_expression & condition
            else:
                filter_expression = condition
                
        if filter_expression:
            scan_kwargs["FilterExpression"] = filter_expression
            
        response = table.scan(**scan_kwargs)
        doctors = response.get("Items", [])
        
        # Handle pagination if there are more items
        while "LastEvaluatedKey" in response:
            scan_kwargs["ExclusiveStartKey"] = response["LastEvaluatedKey"]
            response = table.scan(**scan_kwargs)
            doctors.extend(response.get("Items", []))
            
    except ClientError as e:
        raise HTTPException(status_code=500, detail=f"Error listing doctors: {str(e)}")
    
    return doctors


@router.get("/doctors/{cmp}", response_model=DoctorResponse)
@limiter.limit("100/minute")
async def get_doctor(
    request: Request,
    cmp: str
):
    """
    Get a specific doctor by CMP code.
    """
    table = get_table("doctors")
    
    try:
        response = table.get_item(Key={"cmp": cmp})
    except ClientError as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving doctor: {str(e)}")
        
    doctor = response.get("Item")
    if not doctor:
        raise HTTPException(status_code=404, detail="Doctor not found")
    
    return doctor


@router.put("/doctors/{cmp}", response_model=DoctorResponse)
@limiter.limit("100/minute")
async def update_doctor(
    request: Request,
    cmp: str,
    doctor_update: DoctorUpdate
):
    """
    Update a doctor's information.
    Only provided fields will be updated.
    """
    table = get_table("doctors")
    
    # First check if doctor exists
    try:
        response = table.get_item(Key={"cmp": cmp})
        existing_doctor = response.get("Item")
        if not existing_doctor:
            raise HTTPException(status_code=404, detail="Doctor not found")
    except ClientError as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving doctor: {str(e)}")
    
    # Build update expression
    update_data = doctor_update.dict(exclude_unset=True)
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")
    
    update_data["updated_at"] = datetime.utcnow().isoformat()
    
    # Create update expression
    update_expression = "SET " + ", ".join([f"#{k} = :{k}" for k in update_data.keys()])
    expression_attribute_names = {f"#{k}": k for k in update_data.keys()}
    expression_attribute_values = {f":{k}": v for k, v in update_data.items()}
    
    try:
        response = table.update_item(
            Key={"cmp": cmp},
            UpdateExpression=update_expression,
            ExpressionAttributeNames=expression_attribute_names,
            ExpressionAttributeValues=expression_attribute_values,
            ReturnValues="ALL_NEW"
        )
    except ClientError as e:
        raise HTTPException(status_code=500, detail=f"Error updating doctor: {str(e)}")
    
    return response["Attributes"]


@router.delete("/doctors/{cmp}", status_code=204)
@limiter.limit("100/minute")
async def delete_doctor(
    request: Request,
    cmp: str
):
    """
    Delete a doctor from the database.
    """
    table = get_table("doctors")
    
    # First check if doctor exists
    try:
        response = table.get_item(Key={"cmp": cmp})
        if not response.get("Item"):
            raise HTTPException(status_code=404, detail="Doctor not found")
    except ClientError as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving doctor: {str(e)}")
    
    # Delete the doctor
    try:
        table.delete_item(Key={"cmp": cmp})
    except ClientError as e:
        raise HTTPException(status_code=500, detail=f"Error deleting doctor: {str(e)}")
    
    return None


@router.delete("/doctors/", status_code=200)
@limiter.limit("5/minute")
async def delete_all_doctors(request: Request):
    """
    Delete ALL doctors from the database.
    ⚠️ WARNING: This action cannot be undone!
    """
    table = get_table("doctors")
    
    try:
        # Scan all items
        response = table.scan()
        items = response.get("Items", [])
        
        # Handle pagination
        while "LastEvaluatedKey" in response:
            response = table.scan(ExclusiveStartKey=response["LastEvaluatedKey"])
            items.extend(response.get("Items", []))
        
        # Delete all items
        deleted_count = 0
        with table.batch_writer() as batch:
            for item in items:
                batch.delete_item(Key={"cmp": item["cmp"]})
                deleted_count += 1
        
        return {
            "message": f"Successfully deleted {deleted_count} doctors from the database",
            "deleted_count": deleted_count
        }
        
    except ClientError as e:
        raise HTTPException(status_code=500, detail=f"Error deleting doctors: {str(e)}")


@router.post("/doctors/scan-colegio-medico", response_model=ScrapingResponse)
@limiter.limit("5/minute")  # Strict rate limiting for scraping
async def scan_colegio_medico(
    request: Request,
    search_params: ScrapingRequest
):
    """
    Extracción COMPLETA del Colegio Médico del Perú - 3 niveles jerárquicos.
    
    **PROCESO**:
    1. Extrae tipos de registros (DIPLOMATURA, DOCTORADO, ESPECIALIDAD, MAESTRIA, SUB ESPECIALIDAD)
    2. Para cada tipo: extrae todas sus especialidades
    3. Para cada especialidad: extrae todos los doctores con sus datos
    
    **DATOS EXTRAÍDOS POR DOCTOR**:
    - CMP (número de colegiatura)
    - Apellido paterno
    - Apellido materno
    - Nombres
    - Nombre completo
    - URL de detalle
    - Foto, Estado, Consejo Regional, Menciones
    
    **IMPORTANTE**: Este proceso puede tardar VARIOS MINUTOS dependiendo de la cantidad de datos.
    
    **Rate Limit**: Máximo 5 peticiones por minuto.
    """
    
    print("🔍 Iniciando extracción de tipos de registros (Paso 1)...")
    
    # Ensure table exists before starting
    try:
        ensure_doctors_table_exists()
    except Exception as e:
        print(f"⚠️ Warning checking/creating table: {e}")

    try:
        # Ensure table exists before starting
        ensure_doctors_table_exists()
        
        # Get table reference
        table = get_table("doctors")
        saved_count = 0
        doctors_map = {}  # Track unique doctors
        
        # Define callback for real-time insertion
        def save_doctor_callback(doc_data, tipo_nombre, esp_nombre):
            nonlocal saved_count, doctors_map
            
            cmp_code = doc_data.get('cmp')
            if not cmp_code:
                return
                
            # Check if doctor already exists in our map
            if cmp_code not in doctors_map:
                # Create new doctor record
                doctors_map[cmp_code] = {
                    "cmp": doc_data['cmp'],
                    "nombre_completo": doc_data.get('nombre_completo'),
                    "apellido_paterno": doc_data.get('apellido_paterno'),
                    "apellido_materno": doc_data.get('apellido_materno'),
                    "nombres": doc_data.get('nombres'),
                    "estado": doc_data.get('estado'),
                    "consejo_regional": doc_data.get('consejo_regional'),
                    "email": doc_data.get('email'),
                    "foto_base64": doc_data.get('foto_base64'),
                    "detalle_url": doc_data.get('detalle_url'),
                    "menciones": doc_data.get('menciones', []),
                    "scraped_contexts": [],
                    "tipos_registro": [],
                    "especialidades_registro": [],
                    "tipo_principal": tipo_nombre,
                    "especialidad_principal": esp_nombre
                }
            
            # Update lists
            if tipo_nombre not in doctors_map[cmp_code]["tipos_registro"]:
                doctors_map[cmp_code]["tipos_registro"].append(tipo_nombre)
            
            if esp_nombre not in doctors_map[cmp_code]["especialidades_registro"]:
                doctors_map[cmp_code]["especialidades_registro"].append(esp_nombre)
                
            context = f"{tipo_nombre} - {esp_nombre}"
            if context not in doctors_map[cmp_code]["scraped_contexts"]:
                doctors_map[cmp_code]["scraped_contexts"].append(context)
            
            # Generate searchable fields
            doctor_record = doctors_map[cmp_code]
            tipos = [normalize_text(t) for t in doctor_record.get('tipos_registro', [])]
            esps = [normalize_text(e) for e in doctor_record.get('especialidades_registro', [])]
            menciones = [normalize_text(m.get('registro', '')) for m in doctor_record.get('menciones', [])]
            
            doctor_record['searchable_tipos'] = " | ".join(tipos)
            doctor_record['searchable_especialidades'] = " | ".join(esps)
            doctor_record['searchable_menciones'] = " | ".join(filter(None, menciones))
            doctor_record['searchable_text'] = f"{normalize_text(doctor_record.get('nombre_completo'))} | {doctor_record.get('cmp')} | {normalize_text(doctor_record.get('consejo_regional'))} | {doctor_record['searchable_menciones']}"
            
            # Timestamps
            timestamp = datetime.utcnow().isoformat()
            doctor_record['created_at'] = timestamp
            doctor_record['updated_at'] = timestamp
            
            # Save to DynamoDB immediately
            try:
                import json
                item_json = json.dumps(doctor_record, default=str)
                if len(item_json) > 350000:
                    doctor_record['foto_base64'] = None
                
                # Remove None values
                clean_record = {k: v for k, v in doctor_record.items() if v is not None}
                
                table.put_item(Item=clean_record)
                saved_count += 1
                print(f"       💾 Guardado: {cmp_code} ({saved_count} total)")
            except Exception as save_error:
                print(f"       ❌ Error guardando {cmp_code}: {str(save_error)[:50]}")
        
        # Initialize scraper with callback
        scraper = CMPScraper(headless=False)
        
        # Perform search with callback
        raw_results = scraper.search_doctor(
            nombres=search_params.nombres,
            apellido_paterno=search_params.apellido_paterno,
            apellido_materno=search_params.apellido_materno,
            numero_cmp=search_params.numero_cmp,
            especialidad=search_params.especialidad,
            on_doctor_found=save_doctor_callback  # Pass callback
        )
        
        # Convert raw results to ScrapingResult objects
        results = [ScrapingResult(**result) for result in raw_results]
        
        print(f"\n✅ Proceso completado: {saved_count} doctores únicos guardados")
        
        # Build response
        response = ScrapingResponse(
            success=True,
            message=f"Se encontraron {len(results)} tipos de registros. {saved_count} doctores guardados en BD.",
            total_results=len(results),
            results=results,
            search_params=search_params
        )
        
        return response
    
    except Exception as e:
        print(f"Error during CMP scraping: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Error al realizar el scraping del CMP: {str(e)}"
        )


def ensure_doctors_table_exists():
    """Check if doctors table exists, create if not"""
    table = get_table("doctors")
    try:
        table.load()
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            print("Table 'doctors' not found. Creating...")
            import boto3
            from app.core.config import settings
            
            dynamodb = boto3.resource(
                "dynamodb",
                region_name=settings.AWS_REGION,
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                aws_session_token=settings.AWS_SESSION_TOKEN,
            )
            
            try:
                table = dynamodb.create_table(
                    TableName="doctors",
                    KeySchema=[{'AttributeName': 'cmp', 'KeyType': 'HASH'}],
                    AttributeDefinitions=[
                        {'AttributeName': 'cmp', 'AttributeType': 'S'},
                        {'AttributeName': 'consejo_regional', 'AttributeType': 'S'}
                    ],
                    GlobalSecondaryIndexes=[{
                        'IndexName': 'ConsejoRegionalIndex',
                        'KeySchema': [{'AttributeName': 'consejo_regional', 'KeyType': 'HASH'}],
                        'Projection': {'ProjectionType': 'ALL'},
                        'ProvisionedThroughput': {'ReadCapacityUnits': 5, 'WriteCapacityUnits': 5}
                    }],
                    ProvisionedThroughput={'ReadCapacityUnits': 5, 'WriteCapacityUnits': 5}
                )
                table.wait_until_exists()
                print("Table 'doctors' created successfully.")
            except Exception as create_error:
                print(f"Error creating table: {create_error}")
        else:
            raise
