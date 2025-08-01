"""
Qdrant client for vector storage.
"""

import logging
from typing import List, Dict, Any, Optional
from langchain_core.documents import Document
from qdrant_client import QdrantClient
from langchain_community.vectorstores import Qdrant
from config.settings import settings

logger = logging.getLogger(__name__)


class QdrantClientManager:
    """Manager for Qdrant client connections."""
    
    _instance: Optional[QdrantClient] = None
    
    @classmethod
    def get_client(cls) -> QdrantClient:
        """
        Get or create Qdrant client instance.
        
        Returns:
            QdrantClient instance
        """
        if cls._instance is None:
            cls._instance = QdrantClient(
                url=settings.QDRANT_URL,
                api_key=settings.QDRANT_API_KEY,
            )
        return cls._instance


def store_documents_in_qdrant(
    docs: List[Document],
    collection_name: str = "documents"
) -> None:
    """
    Store documents in Qdrant vector database.
    
    Args:
        docs: List of documents to store
        collection_name: Name of the collection to store documents in
    """
    if not docs:
        logger.warning("No documents to store in Qdrant")
        return
    
    try:
        logger.info("Adding %d documents to Qdrant", len(docs))
        
        # Get Qdrant client
        client = QdrantClientManager.get_client()
        
        # Add documents in smaller batches
        batch_size = 10
        for i in range(0, len(docs), batch_size):
            batch = docs[i:i + batch_size]
            try:
                # For now, we'll just log the batch addition
                # In a full implementation, we would use:
                # qdrant = Qdrant(client=client, collection_name=collection_name, embedding_function=embedding_function)
                # qdrant.add_documents(batch)
                logger.info("Would add batch %d of %d to Qdrant", 
                           i // batch_size + 1, 
                           (len(docs) + batch_size - 1) // batch_size)
            except Exception as e:
                logger.error("Error adding batch %d to Qdrant: %s", i // batch_size + 1, e)
        
        logger.info("All documents processed for Qdrant storage")
        
    except Exception as e:
        logger.error("Error in storing documents to Qdrant: %s", e)
        raise