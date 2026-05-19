"""
Validation utilities
"""

import re
from typing import Optional

def validate_github_url(url: str) -> bool:
    """
    Validate GitHub repository URL
    
    Args:
        url: GitHub URL to validate
        
    Returns:
        True if valid, False otherwise
    """
    if not url or not isinstance(url, str):
        return False
    
    patterns = [
        r'^https?://github\.com/[\w.-]+/[\w.-]+/?$',
        r'^https?://github\.com/[\w.-]+/[\w.-]+\.git$',
        r'^git@github\.com:[\w.-]+/[\w.-]+\.git$'
    ]
    
    for pattern in patterns:
        if re.match(pattern, url.strip()):
            return True
    
    return False

def validate_api_key(key: str, provider: str = 'mistral') -> bool:
    """
    Validate API key format
    
    Args:
        key: API key to validate
        provider: API provider (mistral, openai, etc.)
        
    Returns:
        True if format looks valid, False otherwise
    """
    if not key or not isinstance(key, str):
        return False
    
    key = key.strip()
    
    if provider == 'mistral':
        # Mistral keys typically have a certain length
        return len(key) > 20 and not key.isspace()
    
    return len(key) > 10

def extract_repo_info(repo_url: str) -> Optional[tuple]:
    """
    Extract owner and repo name from GitHub URL
    
    Args:
        repo_url: GitHub repository URL
        
    Returns:
        Tuple of (owner, repo_name) or None if invalid
    """
    if not validate_github_url(repo_url):
        return None
    
    patterns = [
        r'github\.com/([^/]+)/([^/]+)/?',
        r'github\.com/([^/]+)/([^/]+)\.git',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, repo_url)
        if match:
            owner = match.group(1)
            repo_name = match.group(2)
            return (owner, repo_name)
    
    return None