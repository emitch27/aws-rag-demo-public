resource "aws_lambda_function" "rag_api" {
  function_name = "${var.project_name}-lambda"
  package_type  = "Image"
  image_uri     = "${aws_ecr_repository.rag_repo.repository_url}:latest"
  role          = aws_iam_role.lambda_role.arn
  memory_size   = var.lambda_memory_size
  timeout       = var.lambda_timeout

  environment {
    variables = {
      S3_BUCKET        = var.bucket_name
      ENV              = "production"
      DEEPSEEK_API_KEY = var.deepseek_api_key
      PINECONE_API_KEY = var.pinecone_api_key
      PINECONE_INDEX   = "aws-rag-demo"
      DYNAMODB_TABLE   = "${var.project_name}-jobs"
      WORKER_FUNCTION  = "${var.project_name}-worker"
    }
  }
}

resource "aws_lambda_function" "rag_worker" {
  function_name = "${var.project_name}-worker"
  package_type  = "Image"
  image_uri     = "${aws_ecr_repository.rag_repo.repository_url}:latest"
  role          = aws_iam_role.lambda_role.arn
  memory_size   = var.lambda_memory_size
  timeout       = var.lambda_timeout

  image_config {
    command = ["backend.worker_handler.handler"]
  }

  environment {
    variables = {
      S3_BUCKET        = var.bucket_name
      ENV              = "production"
      DEEPSEEK_API_KEY = var.deepseek_api_key
      PINECONE_API_KEY = var.pinecone_api_key
      PINECONE_INDEX   = "aws-rag-demo"
      DYNAMODB_TABLE   = "${var.project_name}-jobs"
    }
  }
}

resource "aws_lambda_function" "rag_ingestion" {
  function_name = "${var.project_name}-ingestion"
  package_type  = "Image"
  image_uri     = "${aws_ecr_repository.rag_repo.repository_url}:latest"
  role          = aws_iam_role.lambda_role.arn
  memory_size   = 3008
  timeout       = 600

  image_config {
    command = ["backend.ingestion_handler.handler"]
  }

  environment {
    variables = {
      S3_BUCKET        = var.bucket_name
      ENV              = "production"
      PINECONE_API_KEY = var.pinecone_api_key
      PINECONE_INDEX   = "aws-rag-demo"
    }
  }
}

resource "aws_lambda_function_url" "rag_api" {
  function_name      = aws_lambda_function.rag_api.function_name
  authorization_type = "NONE"

  cors {
    allow_origins = ["*"]
    allow_methods = ["GET", "POST"]
    allow_headers = ["Content-Type"]
  }
}

output "function_url" {
  value = aws_lambda_function_url.rag_api.function_url
}


resource "aws_lambda_event_source_mapping" "sqs_trigger" {
  event_source_arn = aws_sqs_queue.ingestion_queue.arn
  function_name    = aws_lambda_function.rag_ingestion.arn
  batch_size       = 1
}