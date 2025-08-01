"""
AI-powered highlight extraction from articles and papers.
"""

import logging
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableSequence
from langchain_core.output_parsers import PydanticOutputParser

from config.settings import settings
from .models import Highlight

logger = logging.getLogger(__name__)


class ExtractedHighlight(BaseModel):
    """Model for an extracted highlight."""
    text: str = Field(description="The exact quote from the text")
    note: str = Field(description="Explanation of the highlight's significance")
    location: int = Field(description="Numeric order of appearance in the text")


class ExtractionResult(BaseModel):
    """Model for extraction result."""
    highlights: List[ExtractedHighlight]


def format_highlights_for_readwise(
    extracted_highlights: ExtractionResult,
    metadata: Dict[str, Any]
) -> List[Highlight]:
    """
    Format extracted highlights for Readwise.
    
    Args:
        extracted_highlights: Extracted highlights from AI
        metadata: Document metadata
        
    Returns:
        List of formatted highlights for Readwise
    """
    highlights = []
    
    for highlight in extracted_highlights.highlights:
        highlights.append(Highlight(
            text=highlight.text.strip(),
            title=metadata.get("title", ""),
            author=metadata.get("author", ""),
            source_url=metadata.get("url", ""),
            note=highlight.note,
            location=highlight.location,
            location_type="order",
            source_type=metadata.get("source_type", "article"),
            category=metadata.get("content_type") if metadata.get("content_type") == "pdf" else "articles"
        ))
    
    return highlights


def deduplicate_highlights(highlights: List[Highlight]) -> List[Highlight]:
    """
    Deduplicate highlights based on text similarity.
    
    Args:
        highlights: List of highlights
        
    Returns:
        Deduplicated list of highlights
    """
    seen = set()
    deduplicated = []
    
    for highlight in highlights:
        normalized_text = highlight.text.lower().strip()
        if normalized_text not in seen:
            seen.add(normalized_text)
            deduplicated.append(highlight)
    
    return deduplicated


def validate_highlight(highlight: Highlight) -> bool:
    """
    Validate a highlight.
    
    Args:
        highlight: Highlight to validate
        
    Returns:
        True if valid, False otherwise
    """
    if not highlight.text or not highlight.title:
        return False
    
    text_length = len(highlight.text)
    if text_length < 20 or text_length > 8191:
        return False
    
    normalized_text = highlight.text.strip().replace(" ", "")
    if len(normalized_text) < 20:
        return False
    
    return True


def process_highlights(highlights: List[Highlight]) -> List[Highlight]:
    """
    Process highlights by deduplicating and validating.
    
    Args:
        highlights: List of highlights to process
        
    Returns:
        Processed list of highlights
    """
    # Deduplicate highlights
    deduped = deduplicate_highlights(highlights)
    
    # Validate highlights
    validated = [h for h in deduped if validate_highlight(h)]
    
    # Add location if not present
    for i, highlight in enumerate(validated):
        if highlight.location is None:
            highlight.location = i + 1
    
    return validated


async def extract_highlights(full_text: str, metadata: Dict[str, Any]) -> List[Highlight]:
    """
    Extract highlights from text using AI.
    
    Args:
        full_text: Full text to extract highlights from
        metadata: Document metadata
        
    Returns:
        List of extracted highlights
    """
    prompt_template = PromptTemplate.from_template("""You are an expert at identifying the most meaningful and important highlights from articles and papers. Your task is to extract 3-5 of the most significant quotes that capture key insights, findings, or arguments from the text.

For each highlight:
- Choose quotes that can stand alone meaningfully
- Include sufficient context to understand the point
- Focus on substantive content rather than introductory or transitional text
- Identify the approximate location in the text (will be converted to an order number)

Context about the source:
Title: {title}
Author: {author}
Type: {content_type}

Full text:
{text}
""")
    
    try:
        # Create the LLM
        llm = ChatOpenAI(
            model_name="openai/gpt-4o",
            temperature=0,
            openai_api_key=settings.OPENROUTER_API_KEY,
            openai_api_base=settings.OPENROUTER_BASE_URL,
            default_headers={
                "HTTP-Referer": "https://localhost:3000/",
                "X-Title": "Highlight Extractor",
            },
        )
        
        # Create the output parser
        output_parser = PydanticOutputParser(pydantic_object=ExtractionResult)
        
        # Create the chain
        chain = RunnableSequence(prompt_template, llm, output_parser)
        
        # Invoke the chain
        extracted_result = await chain.ainvoke({
            "text": full_text,
            "title": metadata.get("title", ""),
            "author": metadata.get("author", ""),
            "content_type": metadata.get("content_type", "article"),
        })
        
        # Format for Readwise
        formatted_highlights = format_highlights_for_readwise(extracted_result, metadata)
        return formatted_highlights
        
    except Exception as e:
        logger.error("Error extracting highlights: %s", e)
        raise e