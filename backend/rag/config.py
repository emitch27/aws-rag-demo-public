import os
import json
import boto3

def _get_secret(secret_name: str) -> dict:
	client = boto3.client("secretsmanager", region_name="us-east-1")
	response = client.get_secret_value(SecretId=secret_name)
	return json.loads(response["SecretString"])

def _load_secrets() -> dict:
	deepseek_key = os.getenv("DEEPSEEK_API_KEY")
	pinecone_key = os.getenv("PINECONE_API_KEY")

	try:
		secrets = _get_secret("aws-rag-demo/deepseek-api-key")
		return {
			"DEEPSEEK_API_KEY": deepseek_key or secrets.get("DEEPSEEK_API_KEY", ""),
			"PINECONE_API_KEY": pinecone_key or secrets.get("PINECONE_API_KEY", "")
		}
	except Exception as e:
		print(f"Secrets Manager unavailable: {e}")
		return {
			"DEEPSEEK_API_KEY": deepseek_key or "",
			"PINECONE_API_KEY": pinecone_key or ""
		}

S3_BUCKET = os.getenv("S3_BUCKET")
PINECONE_INDEX = os.getenv("PINECONE_INDEX", "aws-rag-demo")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
ENV = os.getenv("ENV", "local")

_secrets = _load_secrets()
PINECONE_API_KEY = _secrets.get("PINECONE_API_KEY", "")
DEEPSEEK_API_KEY = _secrets.get("DEEPSEEK_API_KEY", "")