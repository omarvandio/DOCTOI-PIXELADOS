import boto3
from app.core.config import settings

def get_dynamodb_resource():
    return boto3.resource(
        "dynamodb",
        region_name=settings.AWS_REGION,
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
        aws_session_token=settings.AWS_SESSION_TOKEN,
    )

def get_table(table_name: str):
    dynamodb = get_dynamodb_resource()
    return dynamodb.Table(table_name)
