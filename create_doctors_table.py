import boto3
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

def create_doctors_table():
    """
    Create the 'doctores' table in DynamoDB.
    """
    dynamodb = boto3.resource(
        'dynamodb',
        region_name=os.getenv('AWS_REGION'),
        aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
        aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
        aws_session_token=os.getenv('AWS_SESSION_TOKEN')
    )
    
    table_name = 'doctores'
    
    try:
        # Check if table already exists
        existing_tables = [table.name for table in dynamodb.tables.all()]
        if table_name in existing_tables:
            print(f"✓ Table '{table_name}' already exists!")
            return
        
        # Create the table
        table = dynamodb.create_table(
            TableName=table_name,
            KeySchema=[
                {
                    'AttributeName': 'id',
                    'KeyType': 'HASH'  # Partition key
                }
            ],
            AttributeDefinitions=[
                {
                    'AttributeName': 'id',
                    'AttributeType': 'S'  # String
                }
            ],
            BillingMode='PAY_PER_REQUEST'  # On-demand billing
        )
        
        # Wait for the table to be created
        print(f"Creating table '{table_name}'...")
        table.wait_until_exists()
        print(f"✓ Table '{table_name}' created successfully!")
        
        # Print table details
        print(f"\nTable Details:")
        print(f"  - Table Name: {table.table_name}")
        print(f"  - Table Status: {table.table_status}")
        print(f"  - Item Count: {table.item_count}")
        
    except Exception as e:
        print(f"✗ Error creating table: {str(e)}")
        raise

if __name__ == "__main__":
    create_doctors_table()
