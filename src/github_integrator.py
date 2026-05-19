"""
GitHub Integrator - Handles GitHub API interactions
"""

import os
from typing import List, Dict, Any, Optional
from github import Github, GithubException
from github.PullRequest import PullRequest

from utils.logger import setup_logger

logger = setup_logger(__name__)

class GitHubIntegrator:
    """Handles GitHub API operations for posting reviews"""
    
    def __init__(self, token: Optional[str] = None):
        """
        Initialize GitHub client
        
        Args:
            token: GitHub personal access token
        """
        self.token = token or os.getenv('GITHUB_TOKEN')
        
        if self.token:
            self.github = Github(self.token)
            logger.info("GitHub client initialized")
        else:
            self.github = None
            logger.warning("GitHub token not provided")
    
    def extract_repo_info(self, repo_url: str) -> tuple:
        """Extract owner and repo name from URL"""
        # Remove .git suffix if present
        repo_url = repo_url.rstrip('/')
        if repo_url.endswith('.git'):
            repo_url = repo_url[:-4]
        
        # Extract owner/repo
        parts = repo_url.split('/')
        if 'github.com' in repo_url:
            owner = parts[-2]
            repo_name = parts[-1]
        else:
            # Assume format is owner/repo
            owner, repo_name = parts[-2], parts[-1]
        
        return owner, repo_name
    
    async def post_pr_comments(self, pr_number: int, comments: List[Dict[str, Any]], repo_url: str) -> bool:
        """
        Post review comments to a pull request
        
        Args:
            pr_number: Pull request number
            comments: List of review comments
            repo_url: Repository URL
            
        Returns:
            Success status
        """
        if not self.github:
            logger.error("GitHub client not initialized")
            return False
        
        try:
            owner, repo_name = self.extract_repo_info(repo_url)
            repo = self.github.get_repo(f"{owner}/{repo_name}")
            pr = repo.get_pull(pr_number)
            
            # Filter high-confidence comments
            high_conf_comments = [c for c in comments if c.get('confidence', 0) >= 70]
            
            if not high_conf_comments:
                logger.info("No high-confidence comments to post")
                return True
            
            # Group comments by file
            comments_by_file = {}
            for comment in high_conf_comments:
                file_path = comment.get('file', '')
                if file_path not in comments_by_file:
                    comments_by_file[file_path] = []
                comments_by_file[file_path].append(comment)
            
            # Post comments
            posted_count = 0
            for file_path, file_comments in comments_by_file.items():
                for comment in file_comments:
                    try:
                        # Create comment body
                        body = self._format_pr_comment(comment)
                        
                        # Try to get commit for this file
                        commits = list(pr.get_commits())
                        if commits:
                            # Post review comment
                            pr.create_review_comment(
                                body=body,
                                commit=commits[-1],
                                path=file_path,
                                line=comment.get('line', 1)
                            )
                            posted_count += 1
                    except GithubException as e:
                        logger.error(f"Failed to post comment for {file_path}: {e}")
            
            logger.info(f"Posted {posted_count} comments to PR #{pr_number}")
            return posted_count > 0
            
        except Exception as e:
            logger.error(f"Error posting PR comments: {e}")
            return False
    
    async def create_issue(self, summary: Dict[str, Any], repo_url: str) -> bool:
        """
        Create an issue with review summary
        
        Args:
            summary: Review summary
            repo_url: Repository URL
            
        Returns:
            Success status
        """
        if not self.github:
            logger.error("GitHub client not initialized")
            return False
        
        try:
            owner, repo_name = self.extract_repo_info(repo_url)
            repo = self.github.get_repo(f"{owner}/{repo_name}")
            
            # Create issue title
            title = f"AI Code Review: {summary.get('total_issues', 0)} issues found"
            
            # Create issue body
            body = self._format_issue_body(summary)
            
            # Create issue
            issue = repo.create_issue(title=title, body=body)
            logger.info(f"Created issue #{issue.number}")
            return True
            
        except Exception as e:
            logger.error(f"Error creating issue: {e}")
            return False
    
    def _format_pr_comment(self, comment: Dict[str, Any]) -> str:
        """Format a comment for PR review"""
        severity_emoji = {
            'critical': '🔴',
            'high': '🟠',
            'medium': '🟡',
            'low': '🟢'
        }
        emoji = severity_emoji.get(comment.get('severity', 'medium'), '⚪')
        
        confidence = comment.get('confidence', 0)
        confidence_indicator = "🔴" if confidence < 50 else "🟡" if confidence < 80 else "🟢"
        
        return f"""### 🤖 AI Code Review {emoji}

**Issue:** {comment.get('comment')}

**Suggestion:** {comment.get('suggestion')}

---
*Severity: {comment.get('severity', 'medium').upper()}* | 
*Category: {comment.get('category', 'general')}* | 
*Confidence: {confidence}% {confidence_indicator}*

*Powered by Mistral AI*"""
    
    def _format_issue_body(self, summary: Dict[str, Any]) -> str:
        """Format issue body from summary"""
        body = f"""## 🤖 AI Code Review Summary

### Statistics
- **Total Issues**: {summary.get('total_issues', 0)}
- **Average Confidence**: {summary.get('average_confidence', 0):.1f}%

### Issues by Severity
"""
        for severity, count in summary.get('by_severity', {}).items():
            body += f"- **{severity.upper()}**: {count}\n"
        
        body += "\n### Issues by Category\n"
        for category, count in summary.get('by_category', {}).items():
            body += f"- **{category}**: {count}\n"
        
        body += "\n### Top Issues\n"
        for idx, issue in enumerate(summary.get('top_issues', []), 1):
            body += f"""
#### {idx}. {issue.get('severity', 'MEDIUM').upper()} Issue
- **File**: `{issue.get('file')}`
- **Line**: {issue.get('line', 'N/A')}
- **Issue**: {issue.get('comment')}
"""
        
        body += "\n---\n*This review was automatically generated by AI Code Review Agent powered by Mistral AI*"
        
        return body