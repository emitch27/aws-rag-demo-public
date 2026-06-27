variable "aws_region" {
  type        = string
  description = "AWS region where all infrastructure resources will be deployed"
  default     = "us-east-1"
}

variable "bucket_name" {
  type        = string
  description = "S3 bucket used to store FAISS index artifacts and metadata files"
  default     = "aws-rag-demo-artifacts"
}

variable "ecr_repo_name" {
  description = "Name of the ECR repository for the RAG Lambda container image"
  type        = string
  default     = "aws-rag-demo"
}

variable "lambda_memory_size" {
  type        = number
  description = "Memory allocation (MB) for the RAG Lambda function"
  default     = 3008
}

variable "lambda_timeout" {
  type        = number
  description = "Maximum execution time (seconds) for Lambda inference requests"
  default     = 600
}

variable "project_name" {
  type        = string
  description = "Logical project name used for resource naming and tagging"
  default     = "aws-rag-demo"
}

variable "environment" {
  type        = string
  description = "Deployment environment label"
  default     = "dev"
}

variable "deepseek_api_key" {
  type      = string
  sensitive = true
}

variable "pinecone_api_key" {
  type      = string
  sensitive = true
}