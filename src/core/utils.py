"""
Utility functions for the application.
"""

import re
from typing import List, Dict, Any


def clean_string(text: str) -> str:
    """
    Clean a string by removing problematic characters.
    
    Args:
        text: String to clean
        
    Returns:
        Cleaned string
    """
    return (text.replace('\r\n', ' ')  # Replace Windows newlines
            .replace('\n', ' ')        # Replace Unix newlines
            .replace('\r', ' ')        # Replace old Mac newlines
            .replace('-', '')          # Remove dashes
            .replace('–', '')          # Remove en-dashes
            .replace('—', '')          # Remove em-dashes
            .replace('\0', ''))         # Remove null unicode characters


def list_to_array(markdown: str) -> List[Dict[str, str]]:
    """
    Convert markdown list to array of dictionaries.
    
    Args:
        markdown: Markdown list text
        
    Returns:
        List of dictionaries with 'name' keys
    """
    # Regex to match list items (supports *, -, and numbered lists)
    list_item_regex = r'^(?:\* |- |\d+\. )?(.+)$'
    
    # Split by newlines, process each line, and filter out None matches
    matches = [
        re.match(list_item_regex, line) 
        for line in markdown.split('\n')
    ]
    
    # Filter out None matches and extract groups
    valid_matches = [match for match in matches if match is not None]
    
    # Create result array
    return [
        {'name': clean_string(match.group(1).strip())} 
        for match in valid_matches
    ]


def sanitize_filename(text: str) -> str:
    """
    Sanitize text for use as a filename.
    
    Args:
        text: Text to sanitize
        
    Returns:
        Sanitized filename
    """
    # Replace problematic characters with underscores
    return re.sub(r'[\\/:*?"<>|\[\]#^]', '_', text)