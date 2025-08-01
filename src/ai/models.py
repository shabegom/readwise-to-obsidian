"""
AI model definitions.
"""

from typing import List, Optional
from pydantic import BaseModel


class Highlight(BaseModel):
    """Model for a highlight."""
    text: str
    title: str
    author: str
    source_url: Optional[str] = None
    note: Optional[str] = None
    location: Optional[int] = None
    location_type: str = "order"
    source_type: str
    category: Optional[str] = None


class Metadata(BaseModel):
    """Model for document metadata."""
    title: str
    author: str
    date: Optional[str] = None
    url: Optional[str] = None
    publication: Optional[str] = None
    tags: Optional[List[str]] = None
    content_type: str  # article, science_paper, pdf