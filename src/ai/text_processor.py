"""
Text processing utilities for the AI pipeline.
"""

import re
import logging
from typing import List, Dict, Any, Optional, Union
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

logger = logging.getLogger(__name__)


def split_text(text: str, chunk_size: int = 2000, chunk_overlap: int = 500) -> List[Document]:
    """
    Split text into chunks for processing.
    
    Args:
        text: Text to split
        chunk_size: Size of each chunk
        chunk_overlap: Overlap between chunks
        
    Returns:
        List of Document objects
    """
    logger.info("Running text splitter")
    
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    
    docs = text_splitter.create_documents([text])
    return docs


def clean_text(text: str) -> str:
    """
    Clean text by removing problematic characters.
    
    Args:
        text: Text to clean
        
    Returns:
        Cleaned text
    """
    if not text:
        return ""
    
    # Remove HTML tags
    text = re.sub(r'<[^>]*>', '', text)
    # Remove markdown-style links
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
    # Remove special characters and emojis
    text = re.sub(r'[^\w\s.,?!-]', '', text)
    # Remove null characters
    text = text.replace('\0', '')
    # Trim whitespace
    text = text.strip()
    
    return text


def flatten_metadata(metadata: Dict[str, Any]) -> Dict[str, Union[str, int, float, bool]]:
    """
    Flatten nested metadata into a flat dictionary.
    
    Args:
        metadata: Nested metadata dictionary
        
    Returns:
        Flattened metadata dictionary
    """
    result: Dict[str, Union[str, int, float, bool]] = {}
    
    def _flatten(obj: Any, prefix: str = '') -> None:
        if isinstance(obj, dict):
            for key, value in obj.items():
                new_key = f"{prefix}_{key}" if prefix else key
                if isinstance(value, (dict, list)) and value:
                    if isinstance(value, dict):
                        _flatten(value, new_key)
                    elif isinstance(value, list):
                        result[new_key] = ', '.join(str(v) for v in value)
                    else:
                        result[new_key] = str(value)
                elif value is None:
                    result[new_key] = ''
                else:
                    result[new_key] = value
        elif isinstance(obj, list):
            result[prefix] = ', '.join(str(v) for v in obj)
        else:
            result[prefix] = str(obj) if obj is not None else ''
    
    _flatten(metadata)
    return result