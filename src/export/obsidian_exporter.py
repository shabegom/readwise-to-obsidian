"""
Obsidian exporter for processed documents.
"""

import logging
from typing import Dict, Any, List, Optional

import aiohttp

from config.settings import settings
from core.utils import sanitize_filename

logger = logging.getLogger(__name__)


def sanitize_text(text: str) -> str:
    """
    Sanitize text for markdown.
    
    Args:
        text: Text to sanitize
        
    Returns:
        Sanitized text
    """
    if not text:
        return ""
    return (text.replace("[", "(")
                .replace("]", ")")
                .replace("\n", " ")
                .strip())


async def send_to_obsidian(
    doc: Dict[str, Any],
    today: str,
    summary: str,
    blurb: str,
    improved_metadata: Dict[str, Any]
) -> None:
    """
    Send processed document to Obsidian.
    
    Args:
        doc: Original document
        today: Today's date string
        summary: Document summary
        blurb: Document blurb
        improved_metadata: Enhanced metadata
    """
    logger.info("Sending document to Obsidian: %s", doc.get("title", "Unknown"))
    
    try:
        # Combine tags from document and improved metadata
        tags = []
        if improved_metadata.get("tags"):
            tags.extend(improved_metadata["tags"])
        if doc.get("tags"):
            tags.extend([tag for tag in doc["tags"] if tag != "readwise"])
        
        # Remove duplicates
        tags = list(set(tags))
        
        logger.info("Document tags: %s", tags)
        
        # Create markdown content
        markdown = f"""---
title: {sanitize_filename(doc.get("title", ""))}
blurb: {sanitize_text(blurb)}
url: {improved_metadata.get("url", doc.get("url", ""))}
source: {improved_metadata.get("publication", doc.get("site_name", ""))}
tags: 
{chr(10).join([f"  -  {tag}" for tag in tags]) if tags else ""}
added: {today}
published: {improved_metadata.get("date", "")}
---
## Summary
{summary}
"""
        
        # Sanitize title for filename
        sanitized_title = sanitize_filename(doc.get("title", "untitled"))
        if not sanitized_title:
            sanitized_title = "untitled"
        
        # Send to Obsidian
        vault_url = settings.OBSIDIAN_VAULT_URL
        url = f"{vault_url}/vault/Articles/{sanitized_title}.md"
        
        logger.info("Sending to Obsidian at %s", url)
        
        async with aiohttp.ClientSession() as session:
            async with session.put(
                url,
                data=markdown,
                headers={
                    "Authorization": "Bearer 62db5f22e79103721bade9802c6b70137e42dca893cee6e9ee4baac4a85b060a",
                    "Content-Type": "text/markdown",
                }
            ) as response:
                if response.ok:
                    logger.info("Document successfully sent to Obsidian")
                else:
                    logger.error("Failed to send document to Obsidian: %s", response.status)
    
    except Exception as e:
        logger.error("Error sending document to Obsidian: %s", e)