resource "pinecone_index" "rag_index" {
  name      = "aws-rag-demo"
  dimension = 384
  metric    = "cosine"

  spec = {
    serverless = {
      cloud  = "aws"
      region = var.aws_region
    }
  }
}

output "pinecone_index_name" {
  value = pinecone_index.rag_index.name
}