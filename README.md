# AWS RAG Demo — Minimalist Production RAG Pipeline

The idea behind this project is for it to be a reference implementation others can fork and adapt for their RAG use cases.

A fully serverless, event-driven Retrieval-Augmented Generation (RAG) pipeline built on AWS. Upload a PDF, have it automatically chunked, embedded, and indexed into a vector database — then query it via a REST API backed by an LLM.

---

## What This Is

This repo implements a complete RAG system using:

- **AWS Lambda** — serverless compute for ingestion, retrieval, and API
- **Amazon S3** — raw PDF storage and artifact storage
- **Amazon SQS** — event-driven ingestion queue with retry logic
- **Amazon DynamoDB** — async job tracking
- **Amazon API Gateway** — HTTP API layer
- **Amazon ECR** — Docker image registry
- **Pinecone** — managed vector database for embeddings
- **sentence-transformers** — local embedding model (`all-MiniLM-L6-v2`)
- **DeepSeek** — LLM for answer generation (OpenAI-compatible API)
- **FastAPI + Mangum** — API framework adapted for Lambda
- **Terraform** — all infrastructure as code

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        INGESTION PIPELINE                       │
│                                                                 │
│  You upload PDF                                                 │
│       │                                                         │
│       ▼                                                         │
│  S3 (papers/raw/)                                               │
│       │  S3 Event Notification                                  │
│       ▼                                                         │
│  SQS Queue ──── Dead Letter Queue (failed after 3 retries)      │
│       │  Event Source Mapping                                   │
│       ▼                                                         │
│  Ingestion Lambda                                               │
│       │                                                         │
│       ├── Extract text (pdfminer)                               │
│       ├── Chunk pages                                           │
│       ├── Embed chunks (sentence-transformers)                  │
│       └── Upsert vectors to Pinecone                            │
└─────────────────────────────────────────────────────────────────┘
```

<img src="figures/ingestion_arch.png" width="60%">

```
┌─────────────────────────────────────────────────────────────────┐
│                         QUERY PIPELINE                          │
│                                                                 │
│  curl POST /chat {"question": "..."}                            │
│       │                                                         │
│       ▼                                                         │
│  API Gateway (HTTP API)                                         │
│       │                                                         │
│       ▼                                                         │
│  API Lambda (thin — returns job_id immediately)                 │
│       │                                                         │
│       ├── Writes job to DynamoDB (status: pending)              │
│       └── Invokes Worker Lambda async                           │
│                                                                 │
│  curl GET /status/{job_id}  ◄── poll until complete             │
│       │                                                         │
│       ▼                                                         │
│  API Lambda → DynamoDB lookup → returns result                  │
│                                                                 │
│  Worker Lambda (heavy — runs RAG pipeline)                      │
│       │                                                         │
│       ├── Embed query (sentence-transformers)                   │
│       ├── Search Pinecone (top-k chunks)                        │
│       ├── Build prompt with context                             │
│       ├── Call DeepSeek LLM                                     │
│       └── Write result to DynamoDB (status: complete)           │
└─────────────────────────────────────────────────────────────────┘
```

<img src="figures/query_arch.png" width="60%">

---

## Why Async?

API Gateway has a hard **29 second timeout**. Loading a sentence-transformers model + querying Pinecone + calling an LLM takes longer than that on a cold start. The async pattern decouples the HTTP response from the actual work:

- `POST /chat` returns a `job_id` in under 1 second
- The worker Lambda does the heavy lifting in the background
- `GET /status/{job_id}` returns the result when ready

This is the standard pattern for long-running inference behind API Gateway.

---

## Project Structure

```
aws-rag-demo/
├── Makefile                          # build, push, deploy automation
├── Dockerfile                        # multi-stage Lambda image
├── requirements.txt                  # pinned Python dependencies
├── environment.yaml                  # used for dev conda build
│
├── backend/
│   ├── api.py                        # FastAPI app + Mangum handler
│   ├── worker_handler.py             # async RAG job processor
│   ├── ingestion_handler.py          # SQS-triggered PDF ingestion
│   ├── schemas.py                    # Pydantic request/response models
│   └── rag/
│       ├── config.py                 # env vars + Secrets Manager
│       ├── chat.py                   # RAGChatbot orchestrator
│       ├── retrieve.py               # Pinecone retrieval
│       ├── pinecone_store.py         # Pinecone upsert + search
│       ├── embeddings.py             # sentence-transformers wrapper
│       ├── chunking.py               # PDF text chunking
│       ├── llm.py                    # DeepSeek LLM wrapper
│       └── prompt.py                 # RAG prompt builder
│
├── ingestion/
│   ├── papers/                       # drop PDFs here for local dev
│   ├── ingest_pdfs.py                # local ingestion CLI
│   ├── load_papers.py
│   ├── extract_text.py
│   └── clean_text.py
│
└── terraform/
    ├── providers.tf                  # AWS + Pinecone providers
    ├── variables.tf                  # input variables
    ├── ecr.tf                        # ECR repository
    ├── s3.tf                         # S3 bucket
    ├── sqs.tf                        # ingestion queue + DLQ
    ├── lambda.tf                     # all three Lambda functions
    ├── api_gateway.tf                # HTTP API + routes
    ├── dynamodb.tf                   # async job table
    ├── iam.tf                        # roles + policies
    └── pinecone.tf                   # Pinecone index
```

---

## Prerequisites

- AWS account
- Terraform >= 1.5.0
- Docker with buildx support
- Python 3.11
- Pinecone account (free tier is sufficient)
- DeepSeek API key (or any OpenAI-compatible LLM)

---

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/emitch27/aws-rag-demo.git
cd aws-rag-demo
```

### 2. Configure AWS profile

This repo assumes an AWS profile named `rag-demo`. Update `terraform/providers.tf` if yours is different.

```bash
aws configure sso --profile rag-demo
aws sso login --profile rag-demo
```

### 3. Store secrets in AWS Secrets Manager

```bash
aws secretsmanager create-secret \
  --name aws-rag-demo/deepseek-api-key \
  --secret-string '{"DEEPSEEK_API_KEY":"your-deepseek-key","PINECONE_API_KEY":"your-pinecone-key"}' \
  --region your-aws-region \
  --profile rag-demo
```

### 4. Create `terraform/terraform.tfvars`

```hcl
deepseek_api_key = "your-deepseek-key"
pinecone_api_key = "your-pinecone-key"
```

> Add `terraform.tfvars` to `.gitignore` — never commit secrets.

### 5. Deploy infrastructure

```bash
cd terraform
terraform init
terraform apply
cd ..
```

This creates: S3 bucket, ECR repo, SQS queues, DynamoDB table, Lambda functions, API Gateway, IAM roles, and Pinecone index.

### 6. Build and push Docker image

```bash
make deploy
```

This builds the image for `linux/amd64`, pushes to ECR, and updates all three Lambda functions.

### 7. Upload PDFs

```bash
# Upload all PDFs from ingestion/papers/
make ingest

# Or upload a single PDF
make add-paper PDF=path/to/your/paper.pdf
```

The S3 upload triggers SQS which triggers the ingestion Lambda automatically. Watch it process:

```bash
make logs-ingestion
```

### 8. Query the API

```bash
# Submit a question
curl -X POST https://your-api-id.execute-api.your-aws-region.amazonaws.com/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "Your question here?"}'

# Returns: {"job_id": "abc-123", "status": "pending"}

# Poll for result
curl https://your-api-id.execute-api.your-aws-region.amazonaws.com/status/abc-123
```

Or use the included shell script for automatic polling:

```bash
./ask.sh "Your question here?"
```

---

## Configuration

All configuration is via environment variables, loaded in `backend/rag/config.py`. Env vars take precedence over Secrets Manager — useful for local development.

| Variable | Description | Default |
|---|---|---|
| `S3_BUCKET` | S3 bucket name | — |
| `PINECONE_INDEX` | Pinecone index name | `aws-rag-demo` |
| `PINECONE_API_KEY` | Pinecone API key | from Secrets Manager |
| `DEEPSEEK_API_KEY` | DeepSeek API key | from Secrets Manager |
| `DEEPSEEK_MODEL` | DeepSeek model name | `deepseek-chat` |
| `DYNAMODB_TABLE` | DynamoDB table name | `aws-rag-demo-jobs` |
| `WORKER_FUNCTION` | Worker Lambda name | `aws-rag-demo-worker` |
| `ENV` | Environment | `local` |

---

## Local Development

Run the API locally with uvicorn:

```bash
# Install dependencies
conda env create -f environment.yaml
conda activate aws-rag-demo

# Set env vars
export DEEPSEEK_API_KEY=your-key
export PINECONE_API_KEY=your-key
export ENV=local

# Run API
uvicorn backend.api:app --host 0.0.0.0 --port 8000
```

Run ingestion locally:

```bash
cd ingestion
python ingest_pdfs.py
```

---

## Makefile Reference

```bash
make deploy          # build + push image + update all Lambdas
make build           # build Docker image only
make push            # push image to ECR only
make update-lambda   # update all Lambda functions with latest image
make infra           # terraform apply
make ingest          # upload all PDFs from ingestion/papers/ to S3
make add-paper PDF=path/to/paper.pdf   # upload a single PDF
make logs-api        # tail API Lambda logs
make logs-worker     # tail worker Lambda logs
make logs-ingestion  # tail ingestion Lambda logs
```

---

## How RAG Works in This Repo

**Ingestion (offline):**
1. PDF is uploaded to S3 `papers/raw/`
2. S3 event triggers SQS message
3. SQS triggers ingestion Lambda
4. Lambda extracts text per page using `pdfminer`
5. Text is split into overlapping chunks (~500 chars with 80 char overlap)
6. Chunks are embedded using `all-MiniLM-L6-v2` (384 dimensions)
7. Vectors + metadata (paper_id, page, text) are upserted to Pinecone

**Retrieval (online):**
1. User query is embedded with the same model
2. Pinecone returns top-k most similar chunks by cosine similarity
3. Chunks are assembled into a prompt with the question
4. DeepSeek generates an answer grounded in the retrieved context
5. Answer + source citations are returned to the user

---

## Infrastructure Costs

At typical dev/demo usage this costs essentially nothing:

| Resource | Cost |
|---|---|
| Lambda | Free tier — 1M requests/month free |
| API Gateway | Free tier — 1M requests/month free |
| DynamoDB | Free tier — on-demand, pay per request |
| SQS | Free tier — 1M requests/month free |
| S3 | ~$0.023/GB/month |
| ECR | ~$0.10/GB/month (~$1-2 for this image) |
| Pinecone | Free tier — 2GB storage, 1 index |
| **Total** | **~$1-3/month idle** |

---

## Swapping Components

This repo is designed to be modular. Common swaps:

**Different embedding model:**
Update `EmbeddingModel` in `backend/rag/embeddings.py`. Change `dimension` in `terraform/pinecone.tf` to match. Delete and recreate the Pinecone index.

**Different LLM:**
Update `backend/rag/llm.py`. DeepSeek uses the OpenAI-compatible API so swapping to OpenAI, Groq, or any other compatible provider is just changing the `base_url` and model name.

**Different vector database:**
Replace `backend/rag/pinecone_store.py` with your preferred client. The interface is simple: `upsert(embeddings, chunks, paper_id)` and `search(query_embedding, k)`.

**Add more file types:**
Extend `extract_text_from_pdf` in `backend/ingestion_handler.py` to handle `.docx`, `.txt`, `.md` etc. Update the S3 bucket notification `filter_suffix` in `terraform/sqs.tf`.

---

## Known Limitations

- **Cold start latency** — first request after inactivity takes 60-90 seconds as the model loads. Subsequent warm requests are fast. Use provisioned concurrency to eliminate this in production.
- **Chunking is simple** — the current chunking strategy is character-based with overlap. For better retrieval quality consider semantic chunking or recursive character splitting.
- **Single namespace** — all papers share one Pinecone namespace. For multi-tenant use cases add namespace-per-user logic.
- **No authentication** — the API is public. Add a Lambda authorizer or API Gateway API key for production use.
- **PDF only** — only PDF ingestion is currently supported.

---

## Deployment Notes

**Always update Lambdas by digest, not tag:**

Lambda caches image digests. Pushing a new image to `:latest` does not automatically update a Lambda. Always use the explicit digest:

```bash
DIGEST=$(aws ecr describe-images \
  --repository-name aws-rag-demo \
  --image-ids imageTag=latest \
  --query 'imageDetails[0].imageDigest' \
  --output text)

aws lambda update-function-code \
  --function-name aws-rag-demo-lambda \
  --image-uri 123456789.dkr.ecr.your-aws-region.amazonaws.com/aws-rag-demo@$DIGEST
```

`make update-lambda` handles this automatically.

**SQS retry behaviour:**

If ingestion fails, SQS retries the message up to 3 times with backoff. After 3 failures the message moves to the Dead Letter Queue. Check the DLQ if a PDF doesn't appear in your knowledge base:

```bash
aws sqs get-queue-attributes \
  --queue-url https://sqs.your-aws-region.amazonaws.com/YOUR_AWS_ACCOUNT_ID/aws-rag-demo-ingestion-dlq \
  --attribute-names ApproximateNumberOfMessages \
  --region your-aws-region \
  --profile rag-demo
```

---

## Teardown

```bash
# Empty S3 bucket first (Terraform won't destroy non-empty buckets)
aws s3 rm s3://aws-rag-demo-artifacts --recursive --profile rag-demo

# Destroy all infrastructure
cd terraform
terraform destroy
```

