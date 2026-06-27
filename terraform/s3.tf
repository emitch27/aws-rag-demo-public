resource "aws_s3_bucket" "rag_bucket" {
  bucket = var.bucket_name

  tags = {
    Project = var.project_name
	Environment = var.environment
  }
}

resource "aws_s3_bucket_versioning" "versioning" {
  bucket = aws_s3_bucket.rag_bucket.id

  versioning_configuration {
    status = "Enabled"
  }
}

