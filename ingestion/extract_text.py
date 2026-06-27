from pypdf import PdfReader


def extract_text_from_pdf(pdf_path: str) -> list[str]:
	"""
	Extracts raw text from a PDF file, preserving page-level structure.

	Args:
		pdf_path (str): Path to the PDF file.

	Returns:
		list[str]: A list of strings where each element corresponds to one page of text.
				   Empty pages are represented as empty strings.
	"""
	reader = PdfReader(pdf_path)

	pages = []

	for page in reader.pages:
		text = page.extract_text()
		pages.append(text if text else "")

	return pages


def extract_paper(paper: dict) -> dict:
	"""
	Extracts structured text from a paper object.

	Args:
		paper (dict): Dictionary containing:
			- paper_id (str)
			- path (Path)

	Returns:
		dict: Structured paper representation containing:
			- paper_id (str)
			- pages (list[str]): Extracted page-level text
			- source (str): Original file path
	"""
	pages = extract_text_from_pdf(str(paper["path"]))

	return {
		"paper_id": paper["paper_id"],
		"pages": pages,
		"source": str(paper["path"])
	}