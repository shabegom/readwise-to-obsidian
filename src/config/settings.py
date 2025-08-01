"""
Configuration management using environment variables.
"""

import os
from typing import Optional


class Settings:
    """Application settings loaded from environment variables."""
    
    def __init__(self) -> None:
        # API Keys and Tokens
        self.RW_COOKIE: Optional[str] = os.getenv("RW_COOKIE")
        self.RAINDROP_TOKEN: Optional[str] = os.getenv("RAINDROP_TOKEN")
        self.READWISE_TOKEN: Optional[str] = os.getenv("READWISE_TOKEN")
        self.LINKDING_TOKEN: Optional[str] = os.getenv("LINKDING_TOKEN")
        self.OPENROUTER_API_KEY: Optional[str] = os.getenv("OPENROUTER_API_KEY")
        self.VOYAGEAI_API_KEY: Optional[str] = os.getenv("VOYAGEAI_API_KEY")
        self.QDRANT_API_KEY: Optional[str] = os.getenv("QDRANT_API_KEY")
        
        # API URLs
        self.OPENROUTER_BASE_URL: str = os.getenv(
            "OPENROUTER_BASE_URL", 
            "https://openrouter.ai/api/v1"
        )
        self.QDRANT_URL: str = os.getenv(
            "QDRANT_URL", 
            "http://localhost:6333"
        )
        
        # Application Settings
        self.PRODUCTION: str = os.getenv("PRODUCTION", "FALSE")
        
        # Obsidian Settings
        self.OBSIDIAN_VAULT_URL: str = os.getenv(
            "OBSIDIAN_VAULT_URL", 
            "http://100.68.185.38:27123"
        )
        
        # Linkding Settings
        self.LINKDING_URL: str = os.getenv(
            "LINKDING_URL", 
            "http://100.125.14.59:9090"
        )


# Global settings instance
settings = Settings()