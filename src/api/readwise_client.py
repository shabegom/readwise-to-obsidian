"""
Readwise API client with rate limiting and retry logic.
"""

import asyncio
import logging
from typing import List, Optional

import aiohttp
from pydantic import BaseModel

from config.settings import settings

logger = logging.getLogger(__name__)

# Constants
READWISE_BASE_URL = "https://readwise.io/api/v2"
MAX_CALLS_PER_MINUTE = 240  # Readwise's default rate limit
ONE_MINUTE = 60


class ReadwiseAPIResponse(BaseModel):
    """Response model for Readwise API."""
    id: int
    title: str
    author: str
    category: str
    source: str
    num_highlights: int
    last_highlight_at: str
    updated: str
    cover_image_url: str
    highlights_url: str
    source_url: Optional[str]
    modified_highlights: List[int]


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


class ReadwiseClient:
    """Readwise API client with rate limiting."""
    
    def __init__(self) -> None:
        self.api_call_timestamps: List[float] = []
        self.session: Optional[aiohttp.ClientSession] = None
    
    async def __aenter__(self) -> 'ReadwiseClient':
        """Async context manager entry."""
        self.session = aiohttp.ClientSession()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Async context manager exit."""
        if self.session:
            await self.session.close()
        # Silence unused parameter warnings
        _ = exc_type, exc_val, exc_tb
    
    async def _enforce_rate_limit(self) -> None:
        """Enforce rate limiting for API calls."""
        now = asyncio.get_event_loop().time()
        one_minute_ago = now - ONE_MINUTE
        
        # Remove timestamps older than 1 minute
        while self.api_call_timestamps and self.api_call_timestamps[0] < one_minute_ago:
            self.api_call_timestamps.pop(0)
        
        # If we've hit the rate limit, wait until we can make another request
        if len(self.api_call_timestamps) >= MAX_CALLS_PER_MINUTE:
            oldest_timestamp = self.api_call_timestamps[0]
            time_to_wait = ONE_MINUTE - (now - oldest_timestamp)
            await asyncio.sleep(time_to_wait)
        
        self.api_call_timestamps.append(now)
    
    async def _validate_token(self, token: str) -> bool:
        """
        Validate Readwise API token.
        
        Args:
            token: Readwise API token
            
        Returns:
            True if token is valid, False otherwise
        """
        if not self.session:
            raise RuntimeError("Client session not initialized")
        
        try:
            async with self.session.get(
                f"{READWISE_BASE_URL}/auth/",
                headers={'Authorization': f'Token {token}'}
            ) as response:
                return response.status == 204
        except Exception as e:
            logger.error("Error validating Readwise token: %s", e)
            return False
    
    async def create_highlights(self, highlights: List[Highlight]) -> List[ReadwiseAPIResponse]:
        """
        Create highlights in Readwise.
        
        Args:
            highlights: List of highlights to create
            
        Returns:
            List of API responses
            
        Raises:
            ValueError: If READWISE_TOKEN is not set
            Exception: For API errors
        """
        if not settings.READWISE_TOKEN:
            raise ValueError("READWISE_TOKEN environment variable is not set")
        
        if not self.session:
            raise RuntimeError("Client session not initialized")
        
        # Validate token on first use
        is_valid = await self._validate_token(settings.READWISE_TOKEN)
        if not is_valid:
            raise ValueError("Invalid Readwise API token")
        
        try:
            await self._enforce_rate_limit()
            
            payload = {
                "highlights": [highlight.model_dump() for highlight in highlights]
            }
            
            async with self.session.post(
                f"{READWISE_BASE_URL}/highlights/",
                headers={
                    'Authorization': f'Token {settings.READWISE_TOKEN}',
                    'Content-Type': 'application/json',
                },
                json=payload
            ) as response:
                if not response.ok:
                    if response.status == 429:
                        # Handle rate limiting
                        retry_after = response.headers.get('Retry-After')
                        raise Exception(f"Rate limit exceeded. Retry after {retry_after} seconds")
                    
                    error_text = await response.text()
                    raise Exception(f"Readwise API error ({response.status}): {error_text}")
                
                data = await response.json()
                return [ReadwiseAPIResponse(**item) for item in data]
        
        except Exception as e:
            logger.error("Error creating highlights in Readwise: %s", e)
            raise
    
    async def create_highlights_with_retry(
        self,
        highlights: List[Highlight],
        max_retries: int = 3,
        initial_delay_ms: int = 1000
    ) -> List[ReadwiseAPIResponse]:
        """
        Create highlights with retry logic.
        
        Args:
            highlights: List of highlights to create
            max_retries: Maximum number of retry attempts
            initial_delay_ms: Initial delay between retries in milliseconds
            
        Returns:
            List of API responses
        """
        last_error = None
        delay = initial_delay_ms / 1000.0  # Convert to seconds
        
        for attempt in range(max_retries):
            try:
                return await self.create_highlights(highlights)
            except Exception as error:
                last_error = error
                
                # Don't retry if it's an authorization error
                if "Invalid Readwise API token" in str(error):
                    raise error
                
                # If we've run out of retries, throw the error
                if attempt == max_retries - 1:
                    raise error
                
                # If it's a rate limit error, use the Retry-After header value
                if "Rate limit exceeded" in str(error):
                    # Extract retry after value from error message
                    import re
                    match = re.search(r'Retry after (\d+) seconds', str(error))
                    if match:
                        retry_after = int(match.group(1))
                        await asyncio.sleep(retry_after)
                    else:
                        await asyncio.sleep(delay)
                else:
                    # Exponential backoff for other errors
                    await asyncio.sleep(delay)
                    delay *= 2  # Double the delay for next attempt
        
        raise last_error
    
    async def check_existing_highlights(
        self,
        book_id: str,
        highlight_texts: List[str]
    ) -> List[str]:
        """
        Check which highlights already exist to avoid duplicates.
        
        Args:
            book_id: Book ID to check
            highlight_texts: List of highlight texts to check
            
        Returns:
            List of highlight texts that don't exist yet
        """
        if not settings.READWISE_TOKEN:
            raise ValueError("READWISE_TOKEN environment variable is not set")
        
        if not self.session:
            raise RuntimeError("Client session not initialized")
        
        try:
            await self._enforce_rate_limit()
            
            async with self.session.get(
                f"{READWISE_BASE_URL}/highlights/?book_id={book_id}",
                headers={'Authorization': f'Token {settings.READWISE_TOKEN}'}
            ) as response:
                if not response.ok:
                    raise Exception(f"Failed to fetch existing highlights: {response.reason}")
                
                data = await response.json()
                existing_texts = {h['text'].strip() for h in data.get('results', [])}
                
                return [text for text in highlight_texts if text.strip() not in existing_texts]
        
        except Exception as e:
            logger.error("Error checking existing highlights: %s", e)
            raise