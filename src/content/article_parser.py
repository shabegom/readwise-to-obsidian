"""
Article parser using BeautifulSoup and readability.
"""

import logging
import re
from typing import List, Dict, Any, Optional

import aiohttp
from bs4 import BeautifulSoup
from readability import Document

logger = logging.getLogger(__name__)


class TurndownRule:
    """Base class for turndown rules."""
    
    def filter(self, node: Any) -> bool:
        """Filter nodes for this rule."""
        return False
    
    def replacement(self, content: str, node: Any) -> str:
        """Generate replacement content."""
        return content


class ImageRule(TurndownRule):
    """Rule for converting img tags to markdown."""
    
    def filter(self, node: Any) -> bool:
        return node.name == "img"
    
    def replacement(self, content: str, node: Any) -> str:
        src = node.get("data-src") or node.get("src")
        alt = node.get("alt", "")
        
        # Clean alt text
        alt = (alt.replace("\n", "")
                  .replace("(", "")
                  .replace(")", ""))
        
        return f"![{alt}]({src})" if src else ""


class ItalicRule(TurndownRule):
    """Rule for converting em/i tags to markdown."""
    
    def filter(self, node: Any) -> bool:
        return node.name in ["i", "em"]
    
    def replacement(self, content: str, node: Any) -> str:
        return f"__{content}__"


class HeadingRule(TurndownRule):
    """Rule for converting h4 tags to markdown."""
    
    def filter(self, node: Any) -> bool:
        return node.name == "h4"
    
    def replacement(self, content: str, node: Any) -> str:
        return f"### {content}"


class LinkRule(TurndownRule):
    """Rule for converting a tags to markdown."""
    
    def filter(self, node: Any) -> bool:
        return node.name == "a" and node.get("href")
    
    def replacement(self, content: str, node: Any) -> str:
        if not content:
            return ""
        
        # If the link contains only an image, return just the content
        if (len(node.find_all()) == 1 and 
            node.find_all()[0].name == "img"):
            return content
        
        href = node.get("href")
        return f"[{content}]({href})"


class TurndownService:
    """Convert HTML to Markdown."""
    
    def __init__(self) -> None:
        self.rules: List[TurndownRule] = [
            ImageRule(),
            ItalicRule(),
            HeadingRule(),
            LinkRule()
        ]
    
    def turndown(self, html: str) -> str:
        """
        Convert HTML to Markdown.
        
        Args:
            html: HTML content to convert
            
        Returns:
            Markdown content
        """
        if not html:
            return ""
        
        # Parse HTML
        soup = BeautifulSoup(html, "html.parser")
        
        # Convert to markdown by applying rules
        markdown = self._convert_element(soup)
        
        return markdown
    
    def _convert_element(self, element: Any) -> str:
        """Convert an element to markdown."""
        if element.name is None:  # Text node
            return element.get_text() if element.get_text() else ""
        
        # Apply rules
        content = ""
        if element.contents:
            content_parts = []
            for child in element.contents:
                content_parts.append(self._convert_element(child))
            content = "".join(content_parts)
        
        # Apply applicable rules
        for rule in self.rules:
            if rule.filter(element):
                return rule.replacement(content, element)
        
        # Default behavior for elements not handled by rules
        if element.name in ["p", "div"]:
            return content
        elif element.name == "br":
            return "\n"
        elif element.name in ["h1", "h2", "h3"]:
            level = int(element.name[1])
            return f"{'#' * level} {content}\n"
        elif element.name == "strong":
            return f"**{content}**"
        elif element.name == "ul":
            return content
        elif element.name == "li":
            return f"- {content}\n"
        else:
            return content


async def parse_article(url: str) -> Dict[str, Any]:
    """
    Parse an article from a URL.
    
    Args:
        url: URL of the article to parse
        
    Returns:
        Dictionary containing parsed content
    """
    logger.info("Fetching article from %s", url)
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if not response.ok:
                    logger.error("Failed to fetch article: %s", response.reason)
                    return {"content": []}
                
                data = await response.text()
                logger.info("Article fetched successfully")
                
                # Parse with readability
                doc = Document(data)
                parsed_content = doc.summary()
                logger.info("Readability parsing completed")
                
                # Convert to markdown
                td = TurndownService()
                markdown = td.turndown(parsed_content)
                logger.info("HTML to markdown conversion completed")
                
                # Split into non-empty lines
                content_lines = [line for line in markdown.split("\n") if line.strip()]
                
                return {"content": content_lines}
    
    except Exception as e:
        logger.error("Error parsing article: %s", e)
        return {"content": []}