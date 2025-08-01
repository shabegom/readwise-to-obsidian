"""
PDF content processor.
"""

import logging
from typing import Dict, Any, List

import aiohttp

from config.settings import settings
from .article_parser import TurndownService

logger = logging.getLogger(__name__)


async def process_pdf_content(doc: Dict[str, Any]) -> Dict[str, Any]:
    """
    Process PDF content from Readwise document.
    
    Args:
        doc: Readwise document containing PDF information
        
    Returns:
        Dictionary containing processed content
    """
    logger.info("Processing PDF content for document: %s", doc.get("title", "Unknown"))
    
    if not settings.RW_COOKIE:
        logger.warning("RW_COOKIE not set")
        return {"content": []}
    
    try:
        pdf_url = doc.get("pdfUrl")
        if not pdf_url:
            logger.warning("No PDF URL found in document")
            return {"content": []}
        
        logger.info("Fetching PDF content from %s", pdf_url)
        
        async with aiohttp.ClientSession() as session:
            async with session.get(
                pdf_url,
                headers={"Cookie": settings.RW_COOKIE}
            ) as response:
                if not response.ok:
                    logger.error("Failed to fetch PDF content: %s", response.reason)
                    return {"content": []}
                
                response_data = await response.json()
                html_content = response_data.get("data", [{}])[0].get("html", "")
                
                if not html_content:
                    logger.warning("No HTML content found in PDF response")
                    return {"content": []}
                
                # Convert to markdown
                td = TurndownService()
                markdown = td.turndown(html_content)
                logger.info("PDF content converted to markdown")
                
                # Split into non-empty lines
                content_lines = [line for line in markdown.split("\n") if line.strip()]
                
                return {"content": content_lines}
    
    except Exception as e:
        logger.error("Error processing PDF content: %s", e)
        return {"content": []}