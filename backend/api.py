import uuid
import json
import time
import os
import boto3
from fastapi import FastAPI, HTTPException
from mangum import Mangum
from backend.schemas import ChatRequest, ChatResponse, SourceChunk

app = FastAPI(
    title="Academic Papers RAG API",
    description="FastAPI wrapper for local academic-paper retrieval augmented generation",
    version="0.1.0"
)

DYNAMODB_TABLE = os.environ.get("DYNAMODB_TABLE", "aws-rag-demo-jobs")
WORKER_FUNCTION = os.environ.get("WORKER_FUNCTION", "aws-rag-demo-worker")

dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
lambda_client = boto3.client("lambda", region_name="us-east-1")

@app.get("/")
def healthcheck():
    return {"status": "ok", "service": "aws-rag-demo"}

@app.post("/chat")
def chat(request: ChatRequest):
    job_id = str(uuid.uuid4())
    table = dynamodb.Table(DYNAMODB_TABLE)

    # Save job as pending with 1 hour TTL
    table.put_item(Item={
        "job_id": job_id,
        "status": "pending",
        "question": request.question,
        "expires_at": int(time.time()) + 3600
    })

    # Invoke worker asynchronously
    lambda_client.invoke(
        FunctionName=WORKER_FUNCTION,
        InvocationType="Event",  # async, don't wait
        Payload=json.dumps({
            "job_id": job_id,
            "question": request.question,
            "k": request.k
        })
    )

    return {"job_id": job_id, "status": "pending"}

@app.get("/status/{job_id}")
def status(job_id: str):
    table = dynamodb.Table(DYNAMODB_TABLE)
    result = table.get_item(Key={"job_id": job_id})

    if "Item" not in result:
        raise HTTPException(status_code=404, detail="Job not found")

    item = result["Item"]

    if item["status"] == "complete":
        return {
            "job_id": job_id,
            "status": "complete",
            "answer": item["answer"],
            "sources": json.loads(item["sources"])
        }

    return {"job_id": job_id, "status": item["status"]}

handler = Mangum(app)