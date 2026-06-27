def build_prompt(query: str, chunks: list[dict]) -> str:
	"""
	Builds a RAG prompt using retrieved chunks.

	Args:
		query (str): User question
		chunks (list[dict]): Retrieved FAISS results

	Returns:
		str: formatted prompt for LLM
	"""

	context_blocks = []

	for i, c in enumerate(chunks):
		block = f"""
			[Chunk {i}]
			Paper: {c.get('paper_id')}
			Page: {c.get('page_start')}
			Text:
			{c.get('text')}
			"""
		context_blocks.append(block)

	context = "\n".join(context_blocks)

	prompt = f"""
		You are a research assistant for academic papers.

		Use ONLY the provided context to answer the question.
		If the answer is not in the context, say "I don't know based on the provided papers."

		---

		CONTEXT:
		{context}

		---

		QUESTION:
		{query}

		---

		ANSWER:
		"""

	return prompt