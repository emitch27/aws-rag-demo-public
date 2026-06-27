from pydantic import BaseModel
from typing import List


class ChatRequest(BaseModel):
	"""
	Incoming chat request payload.
	"""

	question: str
	k: int = 5


class SourceChunk(BaseModel):
	"""
	Retrieved source metadata.
	"""

	paper_id: str
	page_start: int


class ChatResponse(BaseModel):
	"""
	Outgoing chat response payload.
	"""

	answer: str
	sources: List[SourceChunk]