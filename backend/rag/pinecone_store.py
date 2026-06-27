from pinecone import Pinecone
from backend.rag.config import PINECONE_API_KEY, PINECONE_INDEX

class PineconeStore:
	"""
	Handles Pinecone vector upsert and query.
	"""
	def __init__(self):
		pc = Pinecone(api_key=PINECONE_API_KEY)
		self.index = pc.Index(PINECONE_INDEX)

	def upsert(self, embeddings, chunks: list[dict], paper_id: str):
		"""
		Upserts embeddings and metadata to Pinecone.
		Args:
			embeddings: np.ndarray of shape (n, dim)
			chunks: list of chunk dicts with text, page_start, etc.
			paper_id: identifier for the source paper
		"""
		vectors = []
		for i, (embedding, chunk) in enumerate(zip(embeddings, chunks)):
			vector_id = f"{paper_id}-chunk-{chunk['chunk_id']}"
			vectors.append({
				"id": vector_id,
				"values": embedding.tolist(),
				"metadata": {
					"paper_id": paper_id,
					"text": chunk["text"],
					"page_start": chunk["page_start"],
					"page_end": chunk["page_end"],
					"chunk_index": chunk["chunk_id"]
				}
			})

		# Upsert in batches of 100
		batch_size = 100
		for i in range(0, len(vectors), batch_size):
			batch = vectors[i:i + batch_size]
			self.index.upsert(vectors=batch)
			print(f"Upserted batch {i // batch_size + 1} ({len(batch)} vectors)")

	def search(self, query_embedding, k: int = 5) -> list[dict]:
		"""
		Queries Pinecone for similar vectors.
		Args:
			query_embedding: np.ndarray of shape (1, dim)
			k: number of results
		Returns:
			list of chunk metadata dicts
		"""
		results = self.index.query(
			vector=query_embedding[0].tolist(),
			top_k=k,
			include_metadata=True
		)

		return [
			{
				"paper_id": match.metadata["paper_id"],
				"text": match.metadata["text"],
				"page_start": int(match.metadata["page_start"]),
				"page_end": int(match.metadata.get("page_end", match.metadata["page_start"])),
				"score": match.score
			}
			for match in results.matches
		]

	def delete_paper(self, paper_id: str):
		"""
		Deletes all vectors for a given paper.
		Skips if namespace doesn't exist yet.
		"""
		try:
			self.index.delete(filter={"paper_id": {"$eq": paper_id}})
			print(f"Deleted existing vectors for paper: {paper_id}")
		except Exception as e:
			# Namespace doesn't exist yet on first ingest — that's fine
			print(f"No existing vectors to delete for {paper_id}: {e}")