import re


def clean_text(text: str) -> str:
	"""
	Cleans raw extracted PDF text for downstream embedding and retrieval.

	This function normalizes whitespace, removes hyphenation artifacts,
	and ensures consistent formatting for chunking.

	Args:
		text (str): Raw text extracted from a PDF page.

	Returns:
		str: Cleaned, normalized text.
	"""
	if not text:
		return ""

	text = text.replace("-\n", "")
	text = text.replace("\n", " ")
	text = re.sub(r"\s+", " ", text)

	return text.strip()


def clean_pages(pages: list[str]) -> list[str]:
	"""
	Applies cleaning to a list of PDF pages.

	Args:
		pages (list[str]): List of raw page strings.

	Returns:
		list[str]: List of cleaned page strings.
	"""
	return [clean_text(page) for page in pages]