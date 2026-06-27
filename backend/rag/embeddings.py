from sentence_transformers import SentenceTransformer
import numpy as np


class EmbeddingModel:
	"""
	Wrapper around local embedding model.
	Designed so it can later be swapped with AWS Bedrock embeddings.
	"""

	def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
		self.model = SentenceTransformer(model_name)

	def embed(self, texts: list[str]) -> np.ndarray:
		"""
		Converts list of texts into embedding vectors.

		Args:
			texts (list[str]): Input text chunks.

		Returns:
			np.ndarray: Shape (n, d) embedding matrix.
		"""
		embeddings = self.model.encode(texts, show_progress_bar=True)
		return np.array(embeddings, dtype="float32")