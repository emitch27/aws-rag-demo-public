import json
import time
import os
import boto3
from backend.rag.chat import RAGChatbot

DYNAMODB_TABLE = os.environ.get("DYNAMODB_TABLE", "aws-rag-demo-jobs")

dynamodb = boto3.resource("dynamodb", region_name="us-east-1")
bot = None

def get_bot():
	global bot
	if bot is None:
		bot = RAGChatbot()
	return bot

def handler(event, context):
	job_id = event["job_id"]
	question = event["question"]
	k = event.get("k", 5)
	table = dynamodb.Table(DYNAMODB_TABLE)

	try:
		# Update status to processing
		table.update_item(
			Key={"job_id": job_id},
			UpdateExpression="SET #s = :s",
			ExpressionAttributeNames={"#s": "status"},
			ExpressionAttributeValues={":s": "processing"}
		)

		result = get_bot().ask(question, k=k)

		sources = [
			{"paper_id": c["paper_id"], "page_start": c["page_start"]}
			for c in result["chunks"]
		]

		# Write result
		table.update_item(
			Key={"job_id": job_id},
			UpdateExpression="SET #s = :s, answer = :a, sources = :src",
			ExpressionAttributeNames={"#s": "status"},
			ExpressionAttributeValues={
				":s": "complete",
				":a": result["answer"],
				":src": json.dumps(sources)
			}
		)

	except Exception as e:
		table.update_item(
			Key={"job_id": job_id},
			UpdateExpression="SET #s = :s, error = :e",
			ExpressionAttributeNames={"#s": "status"},
			ExpressionAttributeValues={
				":s": "failed",
				":e": str(e)
			}
		)
		raise