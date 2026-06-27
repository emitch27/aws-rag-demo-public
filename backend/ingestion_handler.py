import json
import os
import tempfile
import boto3
from backend.rag.embeddings import EmbeddingModel
from backend.rag.chunking import chunk_pages
from backend.rag.pinecone_store import PineconeStore

s3 = boto3.client("s3")

# Module-level init so these persist across warm invocations
model = None
store = None

def get_model():
    global model
    if model is None:
        model = EmbeddingModel()
    return model

def get_store():
    global store
    if store is None:
        store = PineconeStore()
    return store

def extract_text_from_pdf(pdf_path: str) -> list[str]:
    """
    Extracts text per page from a PDF file.
    Returns list of page strings.
    """
    import pdfminer.high_level
    from pdfminer.layout import LAParams
    from io import StringIO

    pages = []
    with open(pdf_path, "rb") as f:
        for page_text in pdfminer.high_level.extract_pages(f, laparams=LAParams()):
            page_str = ""
            for element in page_text:
                if hasattr(element, "get_text"):
                    page_str += element.get_text()
            pages.append(page_str.strip())
    return pages

def handler(event, context):
    """
    Triggered by SQS which is triggered by S3 PutObject on papers/raw/*.pdf
    Extracts, chunks, embeds, and upserts to Pinecone.
    """
    for record in event["Records"]:
        # SQS wraps the S3 event as a JSON string in the body
        body = json.loads(record["body"])
        s3_records = body.get("Records", [])

        for s3_record in s3_records:
            bucket = s3_record["s3"]["bucket"]["name"]
            key = s3_record["s3"]["object"]["key"]
            paper_id = os.path.splitext(os.path.basename(key))[0]

            print(f"Processing: {paper_id} from s3://{bucket}/{key}")

            # Download PDF to /tmp
            tmp_pdf = f"/tmp/{paper_id}.pdf"
            s3.download_file(bucket, key, tmp_pdf)

            # Extract text per page
            pages = extract_text_from_pdf(tmp_pdf)
            print(f"Extracted {len(pages)} pages")

            # Chunk
            chunks = chunk_pages(pages)
            texts = [c["text"] for c in chunks]
            print(f"Created {len(chunks)} chunks")

            # Embed
            embeddings = get_model().embed(texts)
            print(f"Embedded {len(embeddings)} chunks")

            # Delete existing vectors for this paper (handles re-ingestion)
            get_store().delete_paper(paper_id)

            # Upsert to Pinecone
            get_store().upsert(embeddings, chunks, paper_id)
            print(f"Upserted {len(chunks)} vectors for {paper_id}")

            # Cleanup
            os.remove(tmp_pdf)

    return {"statusCode": 200, "body": "Ingestion complete"}