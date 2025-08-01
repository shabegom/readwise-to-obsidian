#!/usr/bin/env python3
"""
Main entry point for the Readwise to Obsidian integration tool.
"""

import asyncio
import logging
from typing import NoReturn

from config.settings import Settings
from core.cache import initialize_cache, backup_cache_to_file
from core.processor import reader_to_raindrop

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def sleep(ms: int) -> None:
    """Async sleep function."""
    await asyncio.sleep(ms / 1000.0)


async def main() -> NoReturn:
    """Main application loop."""
    logger.info("Initializing Readwise to Obsidian integration")
    
    # Initialize cache
    settings = Settings()
    initialize_cache('./readerIds.json')
    
    # Run initial processing
    await reader_to_raindrop()
    backup_cache_to_file(3600000)  # 1 hour in milliseconds
    
    # Main processing loop
    while True:
        await sleep(12000)  # 12 seconds
        await reader_to_raindrop()


if __name__ == "__main__":
    asyncio.run(main())