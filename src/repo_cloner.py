# """
# Repository Cloner - Handles GitHub repository cloning
# """

# import os
# import asyncio
# from typing import Optional
# from git import Repo
# from git.exc import GitCommandError
# import shutil

# from utils.logger import setup_logger

# logger = setup_logger(__name__)

# class RepoCloner:
#     """Handles cloning of GitHub repositories"""
    
#     def __init__(self):
#         self.repo = None
#         self.repo_path = None
    
#     async def clone(self, repo_url: str, destination: str) -> str:
#         """
#         Clone a GitHub repository
        
#         Args:
#             repo_url: GitHub repository URL
#             destination: Destination directory path
            
#         Returns:
#             Path to cloned repository
#         """
#         try:
#             # Validate URL format
#             if not repo_url.startswith(('https://github.com/', 'git@github.com:')):
#                 raise ValueError(f"Invalid GitHub URL: {repo_url}")
            
#             # Clean URL
#             repo_url = repo_url.rstrip('/')
#             if not repo_url.endswith('.git'):
#                 repo_url += '.git'
            
#             logger.info(f"Cloning {repo_url} to {destination}")
            
#             # Run clone in thread pool to avoid blocking
#             loop = asyncio.get_event_loop()
#             self.repo = await loop.run_in_executor(
#                 None,
#                 lambda: Repo.clone_from(repo_url, destination, depth=1)
#             )
            
#             self.repo_path = destination
#             logger.info(f"Successfully cloned repository to {self.repo_path}")
            
#             return self.repo_path
            
#         except GitCommandError as e:
#             logger.error(f"Git command error: {e}")
#             raise Exception(f"Failed to clone repository: {str(e)}")
#         except Exception as e:
#             logger.error(f"Unexpected error during clone: {e}")
#             raise
    
#     def get_repo_info(self) -> dict:
#         """Get repository information"""
#         if not self.repo:
#             return {}
        
#         try:
#             info = {
#                 'active_branch': str(self.repo.active_branch),
#                 'head_commit': str(self.repo.head.commit.hexsha),
#                 'commit_message': str(self.repo.head.commit.message),
#                 'commit_author': str(self.repo.head.commit.author),
#                 'commit_date': str(self.repo.head.commit.committed_datetime),
#                 'is_dirty': self.repo.is_dirty(),
#                 'untracked_files': self.repo.untracked_files
#             }
#             return info
#         except Exception as e:
#             logger.error(f"Error getting repo info: {e}")
#             return {}
    
#     def cleanup(self):
#         """Remove cloned repository"""
#         if self.repo_path and os.path.exists(self.repo_path):
#             shutil.rmtree(self.repo_path)
#             logger.info(f"Cleaned up repository at {self.repo_path}")
"""
Repository Cloner - Handles GitHub repository cloning
"""

import os
import asyncio
from typing import Optional
from git import Repo
from git.exc import GitCommandError
import shutil
import time

from utils.logger import setup_logger

logger = setup_logger(__name__)

class RepoCloner:
    """Handles cloning of GitHub repositories"""
    
    def __init__(self):
        self.repo = None
        self.repo_path = None
    
    async def clone(self, repo_url: str, destination: str) -> str:
        """
        Clone a GitHub repository
        
        Args:
            repo_url: GitHub repository URL
            destination: Destination directory path
            
        Returns:
            Path to cloned repository
        """
        try:
            # Validate URL format
            if not repo_url.startswith(('https://github.com/', 'git@github.com:')):
                raise ValueError(f"Invalid GitHub URL: {repo_url}")
            
            # Clean URL
            repo_url = repo_url.rstrip('/')
            if not repo_url.endswith('.git'):
                repo_url += '.git'
            
            logger.info(f"Cloning {repo_url} to {destination}")
            
            # Run clone in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            self.repo = await loop.run_in_executor(
                None,
                lambda: Repo.clone_from(repo_url, destination, depth=1)
            )
            
            self.repo_path = destination
            logger.info(f"Successfully cloned repository to {self.repo_path}")
            
            return self.repo_path
            
        except GitCommandError as e:
            logger.error(f"Git command error: {e}")
            raise Exception(f"Failed to clone repository: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error during clone: {e}")
            raise
    
    def get_repo_info(self) -> dict:
        """Get repository information"""
        if not self.repo:
            return {}
        
        try:
            info = {
                'active_branch': str(self.repo.active_branch),
                'head_commit': str(self.repo.head.commit.hexsha),
                'commit_message': str(self.repo.head.commit.message),
                'commit_author': str(self.repo.head.commit.author),
                'commit_date': str(self.repo.head.commit.committed_datetime),
                'is_dirty': self.repo.is_dirty(),
                'untracked_files': self.repo.untracked_files
            }
            return info
        except Exception as e:
            logger.error(f"Error getting repo info: {e}")
            return {}
    
    def cleanup(self):
        """Remove cloned repository with retry"""
        if self.repo_path and os.path.exists(self.repo_path):
            logger.info(f"Cleaning up repository at {self.repo_path}")
            
            for attempt in range(3):
                try:
                    # Close the repo object first
                    if self.repo:
                        try:
                            self.repo.close()
                        except:
                            pass
                    
                    # On Windows, make files writable
                    if os.name == 'nt':
                        for root, dirs, files in os.walk(self.repo_path):
                            for file in files:
                                try:
                                    os.chmod(os.path.join(root, file), 0o777)
                                except:
                                    pass
                    
                    shutil.rmtree(self.repo_path, ignore_errors=True)
                    
                    if not os.path.exists(self.repo_path):
                        logger.info(f"Cleaned up repository")
                        break
                except Exception as e:
                    logger.warning(f"Cleanup attempt {attempt + 1} failed: {e}")
                    time.sleep(1)