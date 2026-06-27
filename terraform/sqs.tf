# Dead letter queue — catches messages that fail repeatedly
resource "aws_sqs_queue" "ingestion_dlq" {
  name                      = "${var.project_name}-ingestion-dlq"
  message_retention_seconds = 1209600  # 14 days

  tags = {
    Project     = var.project_name
    Environment = var.environment
  }
}

# Main ingestion queue
resource "aws_sqs_queue" "ingestion_queue" {
  name                       = "${var.project_name}-ingestion"
  visibility_timeout_seconds = 600  # must be >= Lambda timeout
  message_retention_seconds  = 86400  # 1 day

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.ingestion_dlq.arn
    maxReceiveCount     = 3  # retry 3 times before sending to DLQ
  })

  tags = {
    Project     = var.project_name
    Environment = var.environment
  }
}

# Allow S3 to send messages to SQS
resource "aws_sqs_queue_policy" "ingestion_queue_policy" {
  queue_url = aws_sqs_queue.ingestion_queue.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "s3.amazonaws.com" }
      Action    = "sqs:SendMessage"
      Resource  = aws_sqs_queue.ingestion_queue.arn
      Condition = {
        ArnLike = {
          "aws:SourceArn" = aws_s3_bucket.rag_bucket.arn
        }
      }
    }]
  })
}

# S3 fires to SQS when a PDF lands in papers/raw/
resource "aws_s3_bucket_notification" "paper_upload" {
  bucket = aws_s3_bucket.rag_bucket.id

  queue {
    queue_arn     = aws_sqs_queue.ingestion_queue.arn
    events        = ["s3:ObjectCreated:*"]
    filter_prefix = "papers/raw/"
    filter_suffix = ".pdf"
  }

  depends_on = [aws_sqs_queue_policy.ingestion_queue_policy]
}

output "ingestion_queue_url" {
  value = aws_sqs_queue.ingestion_queue.url
}