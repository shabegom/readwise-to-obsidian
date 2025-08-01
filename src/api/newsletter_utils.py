"""
Newsletter URL extraction utilities.
"""

import logging
from typing import Optional, Dict, Any

import aiohttp
from bs4 import BeautifulSoup

from config.settings import settings

logger = logging.getLogger(__name__)


async def get_newsletter_url(id: str) -> Optional[str]:
    """
    Extract the actual URL from a newsletter document.
    
    Args:
        id: Document ID
        
    Returns:
        Extracted URL or None if not found
    """
    if not settings.RW_COOKIE:
        logger.warning("RW_COOKIE not set")
        return None
    
    reader_api_url = f"https://readwise.io/reader/api/documents/content?filter%5Bid%5D={id}"
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                reader_api_url,
                headers={"Cookie": settings.RW_COOKIE}
            ) as response:
                if not response.ok:
                    logger.error("Failed to fetch newsletter: %s", response.reason)
                    return None
                
                data = await response.json()
                html_content = data.get("data", [{}])[0].get("html", "")
                
                if not html_content:
                    logger.warning("No HTML content found for newsletter %s", id)
                    return None
                
                # Parse HTML to extract links
                soup = BeautifulSoup(html_content, "html.parser")
                links = soup.find_all("a")
                
                href: Optional[str] = None
                for link in links:
                    text = link.get_text().lower() if link.get_text() else ""
                    url = link.get("href")
                    
                    if url and "substack.com/app-link/post" in url:
                        # Clean substack URL
                        substack_url = url.split("&utm_source")[0]
                        href = substack_url
                    elif text and any(keyword in text for keyword in 
                                      ["browser", "online", "read on the web"]):
                        href = url
                
                if href:
                    logger.info("Found newsletter URL: %s", href)
                    return href
                    
    except Exception as e:
        logger.error("Error extracting newsletter URL: %s", e)
    
    return None