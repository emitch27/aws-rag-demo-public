from openai import OpenAI
from backend.rag.config import DEEPSEEK_API_KEY, DEEPSEEK_MODEL
import os

BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")

class LLM:
	"""
	LLM wrapper using DeepSeek's OpenAI-compatible API.
	Designed so the rest of the RAG pipeline remains unchanged
	regardless of model provider.
	"""
	def __init__(self, model: str = DEEPSEEK_MODEL):
		"""
		Args:
			model (str): DeepSeek model name.
		"""
		self.client = OpenAI(
			api_key=DEEPSEEK_API_KEY,
			base_url=BASE_URL
		)
		self.model = model

	def generate(self, prompt: str) -> str:
		"""
		Generates a response from DeepSeek.
		Args:
			prompt (str): Fully constructed RAG prompt.
		Returns:
			str: Model-generated answer.
		"""
		response = self.client.chat.completions.create(
			model=self.model,
			messages=[
				{
					"role": "system",
					"content": (
						"You are a precise academic research assistant. "
						"Answer only using provided context."
					)
				},
				{
					"role": "user",
					"content": prompt
				}
			],
			temperature=0.2,
			max_tokens=1000
		)
		return response.choices[0].message.content