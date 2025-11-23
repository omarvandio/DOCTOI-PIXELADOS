from pydantic import BaseModel
from typing import Optional, List

class ItemBase(BaseModel):
    name: str
    description: Optional[str] = None

class ItemCreate(ItemBase):
    pass

class Item(ItemBase):
    id: str

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class User(BaseModel):
    username: str
    email: Optional[str] = None
    full_name: Optional[str] = None
    disabled: Optional[bool] = None

class UserInDB(User):
    hashed_password: str

# Web Scraping Models (Moved up for dependency)
class MencionItem(BaseModel):
    """Mención asociada al doctor"""
    registro: Optional[str] = None
    tipo: Optional[str] = None
    codigo: Optional[str] = None
    fecha: Optional[str] = None

class DoctorItem(BaseModel):
    """Individual doctor item from scraping"""
    cmp: Optional[str] = None
    apellido_paterno: Optional[str] = None
    apellido_materno: Optional[str] = None
    nombres: Optional[str] = None
    nombre_completo: Optional[str] = None
    detalle_url: Optional[str] = None
    # Nuevos campos de detalle
    foto_base64: Optional[str] = None
    estado: Optional[str] = None
    email: Optional[str] = None
    consejo_regional: Optional[str] = None
    menciones: List[MencionItem] = []
    error: Optional[str] = None

# Doctor Models for API
class DoctorBase(BaseModel):
    nombre: str
    especialidad: str
    licencia: Optional[str] = None
    email: Optional[str] = None
    telefono: Optional[str] = None
    direccion: Optional[str] = None

class DoctorCreate(DoctorBase):
    pass

class DoctorUpdate(BaseModel):
    nombre: Optional[str] = None
    especialidad: Optional[str] = None
    licencia: Optional[str] = None
    email: Optional[str] = None
    telefono: Optional[str] = None
    direccion: Optional[str] = None

class Doctor(DoctorBase):
    id: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True

class DoctorResponse(BaseModel):
    """Model for returning doctor data from DynamoDB"""
    cmp: str
    nombre_completo: Optional[str] = None
    apellido_paterno: Optional[str] = None
    apellido_materno: Optional[str] = None
    nombres: Optional[str] = None
    estado: Optional[str] = None
    consejo_regional: Optional[str] = None
    email: Optional[str] = None
    foto_base64: Optional[str] = None
    detalle_url: Optional[str] = None
    menciones: List[MencionItem] = []
    scraped_contexts: List[str] = []
    # New fields for registration types and specialties
    tipos_registro: List[str] = []
    especialidades_registro: List[str] = []
    tipo_principal: Optional[str] = None
    especialidad_principal: Optional[str] = None
    
    class Config:
        from_attributes = True

class ScrapingRequest(BaseModel):
    """Request model for CMP scraping"""
    nombres: Optional[str] = None
    apellido_paterno: Optional[str] = None
    apellido_materno: Optional[str] = None
    numero_cmp: Optional[str] = None
    especialidad: Optional[str] = None

class EspecialidadItem(BaseModel):
    """Individual specialty item"""
    nombre: Optional[str] = None
    url: Optional[str] = None
    key: Optional[str] = None
    doctores: list[DoctorItem] = []  # List of doctors in this specialty
    total_doctores: int = 0  # Count of doctors
    error: Optional[str] = None  # Error message if extraction failed

class ScrapingResult(BaseModel):
    """Individual registration type result from scraping"""
    tipo: Optional[str] = None  # DIPLOMATURA, DOCTORADO, ESPECIALIDAD, etc.
    url: Optional[str] = None   # Full URL to the registration type page
    key: Optional[str] = None   # Key parameter from URL (e.g., "17")
    especialidades: list[EspecialidadItem] = []  # List of specialties under this type
    total_especialidades: int = 0  # Count of specialties
    error: Optional[str] = None  # Error message if extraction failed
    
class ScrapingResponse(BaseModel):
    """Response model for scraping endpoint"""
    success: bool
    message: str
    total_results: int
    results: list[ScrapingResult]
    search_params: ScrapingRequest
