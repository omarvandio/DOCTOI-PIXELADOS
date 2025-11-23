import sys
import os
import json
import time
import boto3
from botocore.exceptions import ClientError

# Add current directory to sys.path to allow imports from app
sys.path.append(os.getcwd())

try:
    from app.core.config import settings
except ImportError:
    print("Could not import settings. Make sure you are running this script from the project root.")
    sys.exit(1)

def get_dynamodb_resource():
    return boto3.resource(
        "dynamodb",
        region_name=settings.AWS_REGION,
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        aws_session_token=settings.AWS_SESSION_TOKEN,
    )

def create_doctors_table(dynamodb):
    table_name = "doctors"
    try:
        print(f"Checking if table '{table_name}' exists...")
        table = dynamodb.Table(table_name)
        table.load()
        print(f"Table '{table_name}' already exists.")
        return table
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            print(f"Table '{table_name}' not found. Creating...")
            try:
                table = dynamodb.create_table(
                    TableName=table_name,
                    KeySchema=[
                        {'AttributeName': 'cmp', 'KeyType': 'HASH'}  # Partition key
                    ],
                    AttributeDefinitions=[
                        {'AttributeName': 'cmp', 'AttributeType': 'S'},
                        {'AttributeName': 'consejo_regional', 'AttributeType': 'S'}
                    ],
                    GlobalSecondaryIndexes=[
                        {
                            'IndexName': 'ConsejoRegionalIndex',
                            'KeySchema': [
                                {'AttributeName': 'consejo_regional', 'KeyType': 'HASH'}
                            ],
                            'Projection': {'ProjectionType': 'ALL'},
                            'ProvisionedThroughput': {'ReadCapacityUnits': 5, 'WriteCapacityUnits': 5}
                        }
                    ],
                    ProvisionedThroughput={'ReadCapacityUnits': 5, 'WriteCapacityUnits': 5}
                )
                print(f"Creating table '{table_name}'...")
                table.wait_until_exists()
                print(f"Table '{table_name}' created successfully.")
                return table
            except Exception as create_error:
                print(f"Error creating table: {create_error}")
                raise
        else:
            print(f"Error checking table: {e}")
            raise

import unicodedata

def normalize_text(text):
    """Remove accents and convert to uppercase"""
    if not text: return ""
    return ''.join(c for c in unicodedata.normalize('NFD', text)
                  if unicodedata.category(c) != 'Mn').upper()

def load_data_from_json(filename):
    with open(filename, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    doctors_map = {}
    
    # Iterate through the hierarchy
    # results -> types -> specialties -> doctors
    if 'results' in data:
        for reg_type in data['results']:
            type_name = reg_type.get('tipo')
            for specialty in reg_type.get('especialidades', []):
                specialty_name = specialty.get('nombre')
                for doctor in specialty.get('doctores', []):
                    cmp_code = doctor.get('cmp')
                    if not cmp_code:
                        continue
                    
                    if cmp_code not in doctors_map:
                        # Clean up doctor object
                        doc_copy = doctor.copy()
                        
                        # Remove 'error' if None
                        if doc_copy.get('error') is None:
                            doc_copy.pop('error', None)
                        
                        # Ensure menciones is a list
                        if 'menciones' not in doc_copy or doc_copy['menciones'] is None:
                            doc_copy['menciones'] = []
                            
                        # Add metadata
                        doc_copy['scraped_contexts'] = []
                        
                        doctors_map[cmp_code] = doc_copy
                    
                    # Add context
                    context = f"{type_name} - {specialty_name}"
                    if context not in doctors_map[cmp_code]['scraped_contexts']:
                        doctors_map[cmp_code]['scraped_contexts'].append(context)
                    
                    # Add explicit lists for types and specialties if not present
                    if 'tipos_registro' not in doctors_map[cmp_code]:
                        doctors_map[cmp_code]['tipos_registro'] = []
                    if 'especialidades_registro' not in doctors_map[cmp_code]:
                        doctors_map[cmp_code]['especialidades_registro'] = []
                        
                    if type_name not in doctors_map[cmp_code]['tipos_registro']:
                        doctors_map[cmp_code]['tipos_registro'].append(type_name)
                    if specialty_name not in doctors_map[cmp_code]['especialidades_registro']:
                        doctors_map[cmp_code]['especialidades_registro'].append(specialty_name)
                        
                    # Also set primary/last seen values for easy access
                    doctors_map[cmp_code]['tipo_principal'] = type_name
                    doctors_map[cmp_code]['especialidad_principal'] = specialty_name

    # Create searchable concatenated strings for DynamoDB filtering
    for doc in doctors_map.values():
        # Normalize all searchable fields to remove accents and uppercase
        tipos = [normalize_text(t) for t in doc.get('tipos_registro', [])]
        esps = [normalize_text(e) for e in doc.get('especialidades_registro', [])]
        menciones = [normalize_text(m.get('registro', '')) for m in doc.get('menciones', [])]
        
        doc['searchable_tipos'] = " | ".join(tipos)
        doc['searchable_especialidades'] = " | ".join(esps)
        doc['searchable_menciones'] = " | ".join(filter(None, menciones))
        
        # Also normalize the main name fields for consistency if we want to search them robustly
        # But for now, we'll rely on the API uppercasing for those. 
        # Actually, let's add a 'searchable_text' that combines EVERYTHING normalized
        doc['searchable_text'] = f"{normalize_text(doc.get('nombre_completo'))} | {doc.get('cmp')} | {normalize_text(doc.get('consejo_regional'))} | {doc['searchable_menciones']}"

    return list(doctors_map.values())

def save_doctors_to_dynamodb(table, doctors):
    with table.batch_writer() as batch:
        for doc in doctors:
            try:
                # Check item size roughly (DynamoDB limit 400KB)
                # If foto_base64 is too large, we might need to remove it
                item_json = json.dumps(doc)
                if len(item_json) > 350000: # Safety margin
                    print(f"Warning: Item for CMP {doc.get('cmp')} is large ({len(item_json)} bytes). Removing photo...")
                    doc['foto_base64'] = None
                
                batch.put_item(Item=doc)
                print(f"Added doctor: {doc.get('cmp')} - {doc.get('nombre_completo')}")
            except Exception as e:
                print(f"Error adding doctor {doc.get('cmp')}: {e}")

if __name__ == "__main__":
    print("Initializing DynamoDB setup...")
    try:
        dynamodb = get_dynamodb_resource()
        table = create_doctors_table(dynamodb)
        
        json_file = "scraping_test_result.json"
        if os.path.exists(json_file):
            print(f"Loading data from {json_file}...")
            doctors = load_data_from_json(json_file)
            print(f"Found {len(doctors)} unique doctors.")
            
            if doctors:
                save_doctors_to_dynamodb(table, doctors)
                print("Data import complete.")
            else:
                print("No doctors found in JSON.")
        else:
            print(f"File {json_file} not found.")
            
    except Exception as e:
        print(f"An error occurred: {e}")
