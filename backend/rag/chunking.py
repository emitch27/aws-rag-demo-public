import re
from typing import List, Dict



# core clean paragraph split
def split_into_paragraphs(text: str) -> List[str]:
	"""
	Splits text into paragraphs using newline structure.

	Args:
		text (str): Cleaned page text.

	Returns:
		List[str]: List of paragraph strings.
	"""
	if not text:
		return []

	# Split on multiple spaces / sentence breaks common in PDFs
	paragraphs = re.split(r"\n\s*\n|\.\s{2,}", text)

	# fallback cleanup
	return [p.strip() for p in paragraphs if p.strip()]



# chunk merging logic
def merge_paragraphs(paragraphs: List[str], chunk_size: int = 500) -> List[str]:
	"""
	Merges paragraphs into chunks of approximately fixed size.

	Args:
		paragraphs (List[str]): List of paragraph strings.
		chunk_size (int): Target character length per chunk.

	Returns:
		List[str]: Merged text chunks.
	"""
	chunks = []
	current_chunk = ""

	for para in paragraphs:
		# if adding paragraph exceeds chunk size → start new chunk
		if len(current_chunk) + len(para) > chunk_size:
			if current_chunk:
				chunks.append(current_chunk.strip())
			current_chunk = para
		else:
			current_chunk += " " + para

	if current_chunk:
		chunks.append(current_chunk.strip())

	return chunks



# page-level chunking
def chunk_pages(
	pages: List[str],
	chunk_size: int = 500,
	overlap: int = 80
) -> List[Dict]:
	"""
	Converts a list of pages into RAG-ready chunks with metadata.

	Each chunk preserves:
	- paper structure
	- page range
	- stable ordering

	Args:
		pages (List[str]): Cleaned page texts.
		chunk_size (int): Target chunk size in characters.
		overlap (int): Overlap between chunks for semantic continuity.

	Returns:
		List[Dict]: Chunk objects with metadata:
			- text (str)
			- page_start (int)
			- page_end (int)
			- chunk_index (int)
	"""
	all_chunks = []
	chunk_id = 0

	for page_idx, page_text in enumerate(pages):
		paragraphs = split_into_paragraphs(page_text)
		page_chunks = merge_paragraphs(paragraphs, chunk_size)

		for i, chunk in enumerate(page_chunks):
			all_chunks.append({
				"chunk_id": chunk_id,
				"text": chunk,
				"page_start": page_idx + 1,
				"page_end": page_idx + 1,
				"chunk_index_in_page": i
			})
			chunk_id += 1

	# Optional: add overlap (simple backward context injection)
	if overlap > 0:
		for i in range(1, len(all_chunks)):
			prev_text = all_chunks[i - 1]["text"]
			all_chunks[i]["text"] = prev_text[-overlap:] + " " + all_chunks[i]["text"]

	return all_chunks

if __name__ == "__main__":
	sample_pages = [
		"This is a test page.\n\nIt has two paragraphs.",
		"Second page content here."
	]

	chunks = chunk_pages(sample_pages)

	for c in chunks:
		print(c)