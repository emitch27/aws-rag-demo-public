from backend.rag.retrieve import Retriever
from backend.rag.prompt import build_prompt
from backend.rag.llm import LLM


class RAGChatbot:
	"""
	End-to-end RAG chatbot:
	retrieval → prompt → Groq LLM generation
	"""

	def __init__(self):
		self.retriever = Retriever()
		self.llm = LLM()

	def ask(self, question: str, k: int = 5):
		"""
		Runs full RAG pipeline.

		Args:
			question (str): User query
			k (int): number of retrieved chunks

		Returns:
			dict: full debug + answer payload
		"""

		# 1. Retrieve relevant chunks from FAISS
		chunks = self.retriever.retrieve(question, k=k)

		# 2. Build RAG prompt with context
		prompt = build_prompt(question, chunks)

		# 3. Generate final answer via Groq
		answer = self.llm.generate(prompt)

		return {
			"question": question,
			"answer": answer,
			"chunks": chunks,
			"prompt": prompt  # useful for debugging + portfolio
		}


if __name__ == "__main__":
	bot = RAGChatbot()

	result = bot.ask("What results do they point to in Topo-RAG as sign of their method being good?")
	# result = bot.ask("What does Topo-RAG propose?")

	print("\n=== ANSWER ===\n")
	print(result["answer"])

	print("\n=== SOURCED CHUNKS ===\n")

	for c in result["chunks"]:
		print(f"- {c['paper_id']} | page {c['page_start']}")