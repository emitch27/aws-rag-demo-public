resource "aws_ecr_repository" "rag_repo" {
  name                 = var.ecr_repo_name
  image_tag_mutability = "MUTABLE"
  image_scanning_configuration {
    scan_on_push = true
  }
  tags = {
    Project     = var.project_name
    Environment = var.environment
  }
}