from pathlib import Path
import hashlib

PAPERS_DIR = Path(__file__).parent / "papers"


def make_paper_id(file_path: Path) -> str:
	"""
	Generates a stable, unique paper ID based on filename and file path hash.

	Args:
		file_path (Path): Path to the PDF file.

	Returns:
		str: A deterministic paper ID used throughout the pipeline.
	"""
	name = file_path.stem.lower().replace(" ", "_")
	hash_suffix = hashlib.md5(str(file_path).encode()).hexdigest()[:6]
	return f"{name}_{hash_suffix}"


def load_papers(papers_dir: Path = PAPERS_DIR) -> list[dict]:
	"""
	Loads all PDF files from the specified directory and assigns each a unique paper ID.

	Args:
		papers_dir (Path, optional): Directory containing PDF files.

	Returns:
		list[dict]: List of dictionaries, each containing:
			- paper_id (str): Unique identifier for the paper
			- path (Path): File path to the PDF
	"""
	papers = []

	for file_path in papers_dir.glob("*.pdf"):
		papers.append({
			"paper_id": make_paper_id(file_path),
			"path": file_path
		})

	return papers