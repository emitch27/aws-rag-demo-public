import os
import json
import boto3
from pathlib import Path
from load_papers import load_papers
from extract_text import extract_paper
from clean_text import clean_pages

import sys
sys.path.append(str(Path(__file__).parent.parent))
from backend.rag.config import S3_BUCKET, ENV


OUTPUT_PATH = Path(__file__).parent.parent / "data" / "papers.json"
S3_DATA_KEY = "data/papers.json"

def ingest_all() -> list[dict]:
    papers = load_papers()
    print(f"Found {len(papers)} PDFs")
    processed = []
    for paper in papers:
        print(f"Processing: {paper['paper_id']}")
        raw = extract_paper(paper)
        cleaned = clean_pages(raw["pages"])
        processed.append({
            "paper_id": raw["paper_id"],
            "pages": cleaned,
            "source": raw["source"]
        })
    return processed


def save_output(data: list[dict], output_path: Path = OUTPUT_PATH) -> str:
    """
    Saves processed paper data to disk as JSON.
    In non-local environments, also uploads to S3.
    """
    # Always save locally
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(data, f, indent=2)
    print(f"Saved locally to: {output_path}")

    # Upload to S3 if not local
    if ENV != "local" and S3_BUCKET:
        s3 = boto3.client("s3")
        s3.upload_file(str(output_path), S3_BUCKET, S3_DATA_KEY)
        print(f"Uploaded to s3://{S3_BUCKET}/{S3_DATA_KEY}")

    return str(output_path)


if __name__ == "__main__":
    data = ingest_all()
    path = save_output(data)
    print(f"Saved ingestion output to: {path}")
    print(f"Total papers processed: {len(data)}")