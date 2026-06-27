from backend.rag.embeddings import EmbeddingModel
from backend.rag.pinecone_store import PineconeStore

class Retriever:
    """
    End-to-end retrieval interface:
    query → embedding → Pinecone search → chunks
    """
    def __init__(self):
        self.model = EmbeddingModel()
        self.store = PineconeStore()

    def retrieve(self, query: str, k: int = 5) -> list[dict]:
        """
        Retrieves top-k relevant chunks.
        Args:
            query: user question
            k: number of chunks to retrieve
        Returns:
            list of chunk metadata dicts
        """
        query_emb = self.model.embed([query])
        results = self.store.search(query_emb, k=k)
        return results

if __name__ == "__main__":
    r = Retriever()
    query = "What is topology-aware retrieval?"
    results = r.retrieve(query)
    print("\nTOP RESULTS:\n")
    for i, result in enumerate(results):
        print(f"\n--- RESULT {i} ---")
        print("paper:", result["paper_id"])
        print("page:", result["page_start"])
        print(result["text"][:300])