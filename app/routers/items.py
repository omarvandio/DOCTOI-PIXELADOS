from fastapi import APIRouter, Depends, HTTPException, Request
from app.models.schemas import Item, ItemCreate, User
from app.api.deps import get_current_user
from app.db.dynamodb import get_table
from app.core.limiter import limiter
from botocore.exceptions import ClientError
import uuid

router = APIRouter()

@router.post("/items/", response_model=Item)
@limiter.limit("100/minute")
async def create_item(request: Request, item: ItemCreate, current_user: User = Depends(get_current_user)):
    table = get_table("doctores")
    item_id = str(uuid.uuid4())
    item_dict = item.dict()
    item_dict["id"] = item_id
    
    try:
        table.put_item(Item=item_dict)
    except ClientError as e:
        raise HTTPException(status_code=500, detail=str(e))
        
    return item_dict

@router.get("/items/{item_id}", response_model=Item)
@limiter.limit("100/minute")
async def read_item(request: Request, item_id: str, current_user: User = Depends(get_current_user)):
    table = get_table("doctores")
    try:
        response = table.get_item(Key={"id": item_id})
    except ClientError as e:
        raise HTTPException(status_code=500, detail=str(e))
        
    item = response.get("Item")
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item
