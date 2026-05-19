"""
Configuration Management
"""

import os
from dotenv import load_dotenv
from typing import Dict, Any

load_dotenv()

class Config:
    """Configuration manager for the application"""
    
    def __init__(self):
        self.mistral_api_key = os.getenv('MISTRAL_API_KEY')
        self.mistral_model = os.getenv('MISTRAL_MODEL', 'mistral-large-latest')
        self.github_token = os.getenv('GITHUB_TOKEN')
        self.max_file_size_kb = int(os.getenv('MAX_FILE_SIZE_KB', 100))
        self.max_files_per_repo = int(os.getenv('MAX_FILES_PER_REPO', 50))
        self.temperature = float(os.getenv('TEMPERATURE', 0.3))
        self.max_tokens = int(os.getenv('MAX_TOKENS', 4096))
        
    @classmethod
    def from_dict(cls, config_dict: Dict[str, Any]):
        """Create config from dictionary (for Streamlit session)"""
        config = cls()
        config.mistral_api_key = config_dict.get('mistral_api_key', config.mistral_api_key)
        config.mistral_model = config_dict.get('mistral_model', config.mistral_model)
        config.github_token = config_dict.get('github_token', config.github_token)
        config.temperature = config_dict.get('temperature', config.temperature)
        return config
    
    def validate(self) -> bool:
        """Validate required configuration"""
        if not self.mistral_api_key:
            raise ValueError("MISTRAL_API_KEY is required")
        return True