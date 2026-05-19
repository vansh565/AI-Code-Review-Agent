# """
# Orchestrator - Coordinates the entire code review pipeline
# """

# import os
# import asyncio
# from typing import List, Dict, Any, Optional
# from pathlib import Path
# import tempfile
# import shutil

# from src.repo_cloner import RepoCloner
# from src.ast_parser import ASTParser
# from src.llm_reviewer import LLMReviewer
# from src.output_formatter import OutputFormatter
# from src.github_integrator import GitHubIntegrator
# from utils.logger import setup_logger

# logger = setup_logger(__name__)

# class CodeReviewOrchestrator:
#     """Main orchestrator for code review pipeline"""
    
#     def __init__(self, config: Dict[str, Any]):
#         """
#         Initialize orchestrator with configuration
        
#         Args:
#             config: Configuration dictionary containing API keys and settings
#         """
#         self.config = config
#         self.repo_cloner = RepoCloner()
#         self.ast_parser = ASTParser()
#         self.llm_reviewer = LLMReviewer(config)
#         self.output_formatter = OutputFormatter()
        
#         # Initialize GitHub integrator only if token is provided
#         github_token = config.get('github_token')
#         if github_token and github_token not in ['your_github_token_here', 'github_pat_your_actual_token_here']:
#             self.github_integrator = GitHubIntegrator(github_token)
#         else:
#             self.github_integrator = None
        
#         self.repo_path = None
#         self.temp_dir = None
    
#     async def clone_repository(self, repo_url: str) -> str:
#         """
#         Clone GitHub repository
        
#         Args:
#             repo_url: GitHub repository URL
            
#         Returns:
#             Path to cloned repository
#         """
#         logger.info(f"Cloning repository: {repo_url}")
        
#         # Create temporary directory
#         self.temp_dir = tempfile.mkdtemp()
#         self.repo_path = await self.repo_cloner.clone(repo_url, self.temp_dir)
        
#         logger.info(f"Repository cloned to: {self.repo_path}")
#         return self.repo_path
    
#     async def parse_files(self, repo_path: str, languages: List[str]) -> List[Dict[str, Any]]:
#         """
#         Parse code files using AST
        
#         Args:
#             repo_path: Path to repository
#             languages: List of languages to parse
            
#         Returns:
#             List of parsed file structures
#         """
#         logger.info(f"Parsing files in {repo_path}")
        
#         # Define file extensions for each language
#         extensions = {
#             'Python': ['.py'],
#             'JavaScript': ['.js', '.jsx'],
#             'TypeScript': ['.ts', '.tsx'],
#             'Go': ['.go'],
#             'Java': ['.java']
#         }
        
#         # Collect files
#         files_to_parse = []
#         for language in languages:
#             exts = extensions.get(language, [])
#             for ext in exts:
#                 files_to_parse.extend(Path(repo_path).rglob(f"*{ext}"))
        
#         # Remove duplicates and limit
#         files_to_parse = list(set(files_to_parse))
#         max_files = self.config.get('max_files', 50)
#         files_to_parse = files_to_parse[:max_files]
        
#         logger.info(f"Found {len(files_to_parse)} files to parse")
        
#         # Parse files
#         parsed_files = []
#         for file_path in files_to_parse:
#             try:
#                 # Skip large files
#                 if os.path.getsize(file_path) > 100 * 1024:  # 100KB
#                     logger.warning(f"Skipping large file: {file_path}")
#                     continue
                
#                 parsed = await self.ast_parser.parse_file(str(file_path))
#                 if parsed:
#                     parsed_files.append(parsed)
#             except Exception as e:
#                 logger.error(f"Error parsing {file_path}: {e}")
#                 continue
        
#         logger.info(f"Successfully parsed {len(parsed_files)} files")
#         return parsed_files
    
#     async def review_files(self, parsed_files: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
#         """
#         Review parsed files using Mistral AI
        
#         Args:
#             parsed_files: List of parsed file structures
            
#         Returns:
#             List of review comments
#         """
#         logger.info(f"Reviewing {len(parsed_files)} files")
        
#         # Prepare file data for batch review
#         files_to_review = []
#         for file_data in parsed_files:
#             file_path = file_data.get('file_path', '')
#             try:
#                 with open(file_path, 'r', encoding='utf-8') as f:
#                     content = f.read()
                
#                 # Skip empty files
#                 if not content.strip():
#                     continue
                
#                 files_to_review.append({
#                     'content': content,
#                     'path': file_path,
#                     'language': file_data.get('language', 'unknown'),
#                     'ast_info': file_data.get('ast_info', {})
#                 })
#             except Exception as e:
#                 logger.error(f"Error reading {file_path}: {e}")
#                 continue
        
#         if not files_to_review:
#             logger.warning("No files to review")
#             return []
        
#         # Review files with concurrency limit
#         all_comments = await self.llm_reviewer.review_multiple_files(files_to_review, max_concurrent=3)
        
#         logger.info(f"Generated {len(all_comments)} review comments")
#         return all_comments
    
#     async def format_output(self, review_comments: List[Dict[str, Any]]) -> Dict[str, Any]:
#         """
#         Format review comments for display
        
#         Args:
#             review_comments: List of review comments
            
#         Returns:
#             Formatted output structure
#         """
#         logger.info("Formatting output")
        
#         # Calculate statistics
#         total_comments = len(review_comments)
#         high_confidence = sum(1 for c in review_comments if c.get('confidence', 0) >= 80)
#         medium_confidence = sum(1 for c in review_comments if 50 <= c.get('confidence', 0) < 80)
#         low_confidence = sum(1 for c in review_comments if c.get('confidence', 0) < 50)
        
#         # Get unique files
#         unique_files = set()
#         for comment in review_comments:
#             file_path = comment.get('file', '')
#             if file_path:
#                 unique_files.add(file_path)
        
#         # Group by category
#         categories = {}
#         for comment in review_comments:
#             category = comment.get('category', 'general')
#             if category not in categories:
#                 categories[category] = []
#             categories[category].append(comment)
        
#         output = {
#             'metadata': {
#                 'total_files': len(unique_files),
#                 'total_comments': total_comments,
#                 'high_confidence': high_confidence,
#                 'medium_confidence': medium_confidence,
#                 'low_confidence': low_confidence,
#                 'timestamp': __import__('datetime').datetime.now().isoformat(),
#                 'model_used': self.config.get('mistral_model', 'unknown')
#             },
#             'comments': review_comments,
#             'categories': categories,
#             'summary': self.output_formatter.generate_summary(review_comments)
#         }
        
#         return output
    
#     async def post_to_github(self, repo_url: str, pr_number: int, formatted_output: Dict[str, Any]) -> bool:
#         """
#         Post comments to GitHub pull request
        
#         Args:
#             repo_url: Repository URL
#             pr_number: Pull request number
#             formatted_output: Formatted review output
            
#         Returns:
#             Success status
#         """
#         if not self.github_integrator:
#             logger.warning("GitHub integration not configured")
#             return False
        
#         comments = formatted_output.get('comments', [])
#         # Only post high confidence comments
#         high_conf_comments = [c for c in comments if c.get('confidence', 0) >= 70]
        
#         if not high_conf_comments:
#             logger.info("No high-confidence comments to post")
#             return True
        
#         return await self.github_integrator.post_pr_comments(repo_url, pr_number, high_conf_comments)
    
#     async def create_github_issue(self, repo_url: str, formatted_output: Dict[str, Any]) -> bool:
#         """
#         Create a GitHub issue with review summary
        
#         Args:
#             repo_url: Repository URL
#             formatted_output: Formatted review output
            
#         Returns:
#             Success status
#         """
#         if not self.github_integrator:
#             logger.warning("GitHub integration not configured")
#             return False
        
#         summary = formatted_output.get('summary', {})
#         comments = formatted_output.get('comments', [])
        
#         return await self.github_integrator.create_issue(repo_url, summary, comments)
    
#     def cleanup(self):
#         """Clean up temporary files"""
#         if self.temp_dir and os.path.exists(self.temp_dir):
#             shutil.rmtree(self.temp_dir)
#             logger.info(f"Cleaned up temporary directory: {self.temp_dir}")
"""
Orchestrator - Coordinates the entire code review pipeline
"""

import os
import asyncio
from typing import List, Dict, Any, Optional
from pathlib import Path
import tempfile
import shutil
import time

from src.repo_cloner import RepoCloner
from src.ast_parser import ASTParser
from src.llm_reviewer import LLMReviewer
from src.gemini_reviewer import GeminiReviewer
from src.output_formatter import OutputFormatter
from src.github_integrator import GitHubIntegrator
from utils.logger import setup_logger

logger = setup_logger(__name__)

class CodeReviewOrchestrator:
    """Main orchestrator for code review pipeline"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize orchestrator with configuration
        
        Args:
            config: Configuration dictionary containing API keys and settings
        """
        self.config = config
        
        # Choose AI provider
        self.ai_provider = config.get('ai_provider', 'mistral')
        
        if self.ai_provider == 'gemini':
            self.llm_reviewer = GeminiReviewer(config)
        else:
            self.llm_reviewer = LLMReviewer(config)
        
        self.repo_cloner = RepoCloner()
        self.ast_parser = ASTParser()
        self.output_formatter = OutputFormatter()
        
        # Initialize GitHub integrator only if token is provided
        github_token = config.get('github_token')
        if github_token and github_token not in ['your_github_token_here', 'github_pat_your_actual_token_here']:
            self.github_integrator = GitHubIntegrator(github_token)
        else:
            self.github_integrator = None
        
        self.repo_path = None
        self.temp_dir = None
    
    async def clone_repository(self, repo_url: str) -> str:
        """Clone GitHub repository"""
        logger.info(f"Cloning repository: {repo_url}")
        
        self.temp_dir = tempfile.mkdtemp()
        self.repo_path = await self.repo_cloner.clone(repo_url, self.temp_dir)
        
        logger.info(f"Repository cloned to: {self.repo_path}")
        return self.repo_path
    
    async def parse_files(self, repo_path: str, languages: List[str]) -> List[Dict[str, Any]]:
        """Parse code files using AST"""
        logger.info(f"Parsing files in {repo_path}")
        
        extensions = {
            'Python': ['.py'],
            'JavaScript': ['.js', '.jsx'],
            'TypeScript': ['.ts', '.tsx'],
            'Go': ['.go'],
            'Java': ['.java']
        }
        
        files_to_parse = []
        for language in languages:
            exts = extensions.get(language, [])
            for ext in exts:
                files_to_parse.extend(Path(repo_path).rglob(f"*{ext}"))
        
        files_to_parse = list(set(files_to_parse))
        max_files = self.config.get('max_files', 50)
        files_to_parse = files_to_parse[:max_files]
        
        logger.info(f"Found {len(files_to_parse)} files to parse")
        
        parsed_files = []
        for file_path in files_to_parse:
            try:
                if os.path.getsize(file_path) > 100 * 1024:
                    logger.warning(f"Skipping large file: {file_path}")
                    continue
                
                parsed = await self.ast_parser.parse_file(str(file_path))
                if parsed:
                    parsed_files.append(parsed)
            except Exception as e:
                logger.error(f"Error parsing {file_path}: {e}")
                continue
        
        logger.info(f"Successfully parsed {len(parsed_files)} files")
        return parsed_files
    
    async def review_files(self, parsed_files: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Review parsed files using selected AI provider"""
        logger.info(f"Reviewing {len(parsed_files)} files with {self.ai_provider.upper()}")
        
        files_to_review = []
        for file_data in parsed_files:
            file_path = file_data.get('file_path', '')
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                if not content.strip():
                    continue
                
                files_to_review.append({
                    'content': content,
                    'path': file_path,
                    'language': file_data.get('language', 'unknown'),
                    'ast_info': file_data.get('ast_info', {})
                })
            except Exception as e:
                logger.error(f"Error reading {file_path}: {e}")
                continue
        
        if not files_to_review:
            logger.warning("No files to review")
            return []
        
        all_comments = await self.llm_reviewer.review_multiple_files(files_to_review, max_concurrent=3)
        
        logger.info(f"Generated {len(all_comments)} review comments")
        return all_comments
    
    async def format_output(self, review_comments: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Format review comments for display"""
        logger.info("Formatting output")
        
        total_comments = len(review_comments)
        high_confidence = sum(1 for c in review_comments if c.get('confidence', 0) >= 80)
        medium_confidence = sum(1 for c in review_comments if 50 <= c.get('confidence', 0) < 80)
        low_confidence = sum(1 for c in review_comments if c.get('confidence', 0) < 50)
        
        unique_files = set()
        for comment in review_comments:
            file_path = comment.get('file', '')
            if file_path:
                unique_files.add(file_path)
        
        categories = {}
        for comment in review_comments:
            category = comment.get('category', 'general')
            if category not in categories:
                categories[category] = []
            categories[category].append(comment)
        
        output = {
            'metadata': {
                'total_files': len(unique_files),
                'total_comments': total_comments,
                'high_confidence': high_confidence,
                'medium_confidence': medium_confidence,
                'low_confidence': low_confidence,
                'timestamp': __import__('datetime').datetime.now().isoformat(),
                'model_used': self.config.get('ai_provider', 'mistral'),
                'ai_provider': self.ai_provider
            },
            'comments': review_comments,
            'categories': categories,
            'summary': self.output_formatter.generate_summary(review_comments)
        }
        
        return output
    
    async def post_to_github(self, repo_url: str, pr_number: int, formatted_output: Dict[str, Any]) -> bool:
        """Post comments to GitHub pull request"""
        if not self.github_integrator:
            logger.warning("GitHub integration not configured")
            return False
        
        comments = formatted_output.get('comments', [])
        high_conf_comments = [c for c in comments if c.get('confidence', 0) >= 70]
        
        if not high_conf_comments:
            logger.info("No high-confidence comments to post")
            return True
        
        return await self.github_integrator.post_pr_comments(repo_url, pr_number, high_conf_comments)
    
    def cleanup(self):
        """Clean up temporary files with retry and permission handling"""
        if self.temp_dir and os.path.exists(self.temp_dir):
            logger.info(f"Cleaning up temporary directory: {self.temp_dir}")
            
            # Try multiple times with delays
            for attempt in range(3):
                try:
                    # On Windows, we need to make files writable before deletion
                    if os.name == 'nt':  # Windows
                        for root, dirs, files in os.walk(self.temp_dir):
                            for file in files:
                                file_path = os.path.join(root, file)
                                try:
                                    os.chmod(file_path, 0o777)  # Make writable
                                except:
                                    pass
                    
                    # Try to delete
                    shutil.rmtree(self.temp_dir, ignore_errors=True)
                    
                    # Check if deleted
                    if not os.path.exists(self.temp_dir):
                        logger.info(f"Successfully cleaned up: {self.temp_dir}")
                        break
                    else:
                        logger.warning(f"Attempt {attempt + 1}: Could not delete {self.temp_dir}")
                        time.sleep(1)  # Wait before retry
                        
                except Exception as e:
                    logger.warning(f"Attempt {attempt + 1} to cleanup failed: {e}")
                    time.sleep(1)
            
            # Final check - if still exists, schedule for deletion on next boot (Windows)
            if os.path.exists(self.temp_dir) and os.name == 'nt':
                try:
                    # Mark for deletion on reboot
                    import tempfile
                    tempfile.tempdir = None
                except:
                    pass

    def __del__(self):
        """Destructor to ensure cleanup"""
        try:
            self.cleanup()
        except:
            pass