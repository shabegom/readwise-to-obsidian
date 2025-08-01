"""
Cache management for storing processed document IDs.
"""

import json
import logging
from typing import List

logger = logging.getLogger(__name__)

# In-memory cache for document IDs
_ids_cache: List[str] = []


def initialize_cache(json_file: str) -> None:
    """
    Initialize the cache from a JSON file.
    
    Args:
        json_file: Path to the JSON file containing cached IDs
    """
    global _ids_cache
    logger.info("Initializing cache from %s", json_file)
    
    try:
        with open(json_file, 'r', encoding='utf-8') as file:
            _ids_cache = json.load(file)
        logger.info("Cache initialized with %d entries", len(_ids_cache))
    except FileNotFoundError:
        logger.warning("Cache file not found, starting with empty cache")
        _ids_cache = []
    except json.JSONDecodeError as e:
        logger.error("Error decoding cache file: %s", e)
        _ids_cache = []
    except Exception as e:
        logger.error("Error initializing cache from file: %s", e)
        _ids_cache = []


def fetch_cache() -> List[str]:
    """
    Fetch the current cache contents.
    
    Returns:
        List of cached document IDs
    """
    return _ids_cache.copy()


def update_cache(ids: List[str]) -> None:
    """
    Update the cache with new IDs.
    
    Args:
        ids: List of new document IDs to add to cache
    """
    global _ids_cache
    _ids_cache.extend(ids)
    logger.debug("Updated cache with %d new entries", len(ids))


def write_cache() -> None:
    """Write the current cache to disk."""
    json_file = "./readerIds.json"
    logger.info("Writing cache to disk")
    
    try:
        with open(json_file, 'w', encoding='utf-8') as file:
            json.dump(_ids_cache, file)
        logger.info("Cache written successfully")
    except Exception as e:
        logger.error("Error writing cache to file: %s", e)


def backup_cache_to_file(interval_ms: int) -> None:
    """
    Set up periodic cache backup.
    
    Args:
        interval_ms: Backup interval in milliseconds
    """
    import asyncio
    
    async def _backup_periodically() -> None:
        while True:
            await asyncio.sleep(interval_ms / 1000.0)
            write_cache()
            logger.info("Periodic cache backup completed")
    
    # Start the backup task
    asyncio.create_task(_backup_periodically())