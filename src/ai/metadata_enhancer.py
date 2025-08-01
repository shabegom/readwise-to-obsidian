"""
AI-powered metadata enhancement.
"""

import logging
from typing import Dict, Any, List, Optional

from config.settings import settings
from .models import Metadata

logger = logging.getLogger(__name__)


def apply_metadata_to_chunk(
    metadata: Dict[str, Any], 
    chunk: Any, 
    index: int, 
    total: int
) -> Dict[str, Any]:
    """
    Apply metadata to a chunk.
    
    Args:
        metadata: Base metadata
        chunk: Document chunk
        index: Chunk index
        total: Total number of chunks
        
    Returns:
        Metadata with chunk information
    """
    chunk_metadata = metadata.copy() if metadata else {}
    chunk_metadata.update({
        "chunk_index": index,
        "total_chunks": total
    })
    
    # Add location information if available
    if hasattr(chunk, 'metadata') and chunk.metadata:
        chunk_metadata["loc"] = chunk.metadata.get("loc", {})
    
    return chunk_metadata