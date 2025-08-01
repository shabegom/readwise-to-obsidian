"""
Raindrop.io API client.
"""

import logging
from typing import List, Dict, Any, Optional

import aiohttp

from config.settings import settings

logger = logging.getLogger(__name__)


class RaindropClient:
    """Raindrop.io API client."""
    
    BASE_URL = "https://api.raindrop.io/rest/v1"
    
    def __init__(self) -> None:
        self.session: Optional[aiohttp.ClientSession] = None
    
    async def __aenter__(self) -> 'RaindropClient':
        """Async context manager entry."""
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Async context manager exit."""
        if self.session:
            await self.session.close()
        # Silence unused parameter warnings
        _ = exc_type, exc_val, exc_tb
    
    async def create_raindrop(self, raindrop_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Create a new raindrop (bookmark).
        
        Args:
            raindrop_data: Data for the new raindrop
            
        Returns:
            Response from the API or None if failed
        """
        if not settings.RAINDROP_TOKEN:
            logger.warning("RAINDROP_TOKEN not set")
            return None
        
        if not self.session:
            raise RuntimeError("Client session not initialized")
        
        try:
            logger.info("Sending data to Raindrop.io")
            
            async with self.session.post(
                f"{self.BASE_URL}/raindrop",
                headers={
                    "Authorization": f"Bearer {settings.RAINDROP_TOKEN}",
                    "Content-Type": "application/json",
                },
                json=raindrop_data
            ) as response:
                if response.ok:
                    result = await response.json()
                    logger.info("Raindrop created successfully: %s", result.get("result", {}))
                    return result
                else:
                    error_text = await response.text()
                    logger.error("Failed to create raindrop: %s - %s", response.status, error_text)
                    return None
        
        except Exception as e:
            logger.error("Error creating raindrop: %s", e)
            return None


def parse_documents_for_raindrop(
    documents: List[Dict[str, Any]], 
    existing_ids: List[str]
) -> List[Dict[str, Any]]:
    """
    Parse documents for Raindrop.io export.
    
    Args:
        documents: List of documents to parse
        existing_ids: List of existing document IDs to filter out
        
    Returns:
        List of raindrop data to create
    """
    body_array = []
    
    for doc in documents:
        # Check if document ID already exists
        doc_id = doc.get("id", "")
        if doc_id in existing_ids:
            continue
        
        url = doc.get("url", "")
        if url and "http" in url:
            body = {
                "pleaseParse": {},
                "collection": {
                    "$ref": "collections",
                    "$id": 27339374,
                    "$db": "",
                },
                "link": url,
                "title": doc.get("title", ""),
                "excerpt": doc.get("summary", ""),
                "tags": [tag for tag in doc.get("tags", []) if tag != "raindrop"] if doc.get("tags") else [],
            }
            body_array.append(body)
    
    return body_array


async def send_documents_to_raindrop(documents: List[Dict[str, Any]], existing_ids: List[str]) -> None:
    """
    Send documents to Raindrop.io.
    
    Args:
        documents: List of documents to send
        existing_ids: List of existing document IDs to filter out
    """
    raindrop_data = parse_documents_for_raindrop(documents, existing_ids)
    
    if not raindrop_data:
        logger.info("No new documents to send to Raindrop.io")
        return
    
    logger.info("Sending %d documents to Raindrop.io", len(raindrop_data))
    
    async with RaindropClient() as client:
        for data in raindrop_data:
            await client.create_raindrop(data)