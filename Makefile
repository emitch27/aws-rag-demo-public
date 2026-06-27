AWS_REGION=your-aws-region
AWS_PROFILE=rag-demo
AWS_ACCOUNT_ID=your-aws-account-id
ECR_URI=$(AWS_ACCOUNT_ID).dkr.ecr.$(AWS_REGION).amazonaws.com/aws-rag-demo

.PHONY: all deploy infra build push update-lambda ingest add-paper

# Full deploy from scratch
all: infra build push update-lambda

# Just redeploy code changes
deploy: build push update-lambda

# Stand up or update infrastructure
infra:
	cd terraform && terraform apply -var="deepseek_api_key=$(DEEPSEEK_API_KEY)" -var="pinecone_api_key=$(PINECONE_API_KEY)"

# Build Docker image
build:
	docker buildx build --platform linux/amd64 --provenance=false --load -t $(ECR_URI):latest .

# Push image to ECR
push:
	aws ecr get-login-password --region $(AWS_REGION) --profile $(AWS_PROFILE) | docker login --username AWS --password-stdin $(ECR_URI)
	docker push $(ECR_URI):latest

# Update all Lambda functions with new image
update-lambda:
	aws lambda update-function-code --function-name aws-rag-demo-lambda --image-uri $(ECR_URI):latest --region $(AWS_REGION) --profile $(AWS_PROFILE)
	aws lambda wait function-updated --function-name aws-rag-demo-lambda --region $(AWS_REGION) --profile $(AWS_PROFILE)
	aws lambda update-function-code --function-name aws-rag-demo-worker --image-uri $(ECR_URI):latest --region $(AWS_REGION) --profile $(AWS_PROFILE)
	aws lambda wait function-updated --function-name aws-rag-demo-worker --region $(AWS_REGION) --profile $(AWS_PROFILE)
	aws lambda update-function-code --function-name aws-rag-demo-ingestion --image-uri $(ECR_URI):latest --region $(AWS_REGION) --profile $(AWS_PROFILE)
	aws lambda wait function-updated --function-name aws-rag-demo-ingestion --region $(AWS_REGION) --profile $(AWS_PROFILE)

# Upload all PDFs from ingestion/papers/ to S3
ingest:
	aws s3 cp ingestion/papers/ s3://aws-rag-demo-artifacts/papers/raw/ --recursive --exclude "*" --include "*.pdf" --profile $(AWS_PROFILE) --region $(AWS_REGION)

# Upload a single PDF: make add-paper PDF=path/to/paper.pdf
add-paper:
	@test -n "$(PDF)" || (echo "Usage: make add-paper PDF=path/to/paper.pdf" && exit 1)
	aws s3 cp $(PDF) s3://aws-rag-demo-artifacts/papers/raw/ --profile $(AWS_PROFILE) --region $(AWS_REGION)

# Tail logs for each Lambda
logs-api:
	aws logs tail /aws/lambda/aws-rag-demo-lambda --follow --region $(AWS_REGION) --profile $(AWS_PROFILE)

logs-worker:
	aws logs tail /aws/lambda/aws-rag-demo-worker --follow --region $(AWS_REGION) --profile $(AWS_PROFILE)

logs-ingestion:
	aws logs tail /aws/lambda/aws-rag-demo-ingestion --follow --region $(AWS_REGION) --profile $(AWS_PROFILE)