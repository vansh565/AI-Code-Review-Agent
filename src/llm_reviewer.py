"""
LLM Reviewer - Uses Mistral AI for code review
"""

import json
import asyncio
from typing import List, Dict, Any, Optional
from tenacity import retry, stop_after_attempt, wait_exponential
from mistralai.client import MistralClient
from mistralai.models.chat_completion import ChatMessage

from utils.logger import setup_logger
from prompts.review_prompts import get_review_prompt

logger = setup_logger(__name__)

class LLMReviewer:
    """Handles code review using Mistral AI models"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize Mistral client
        
        Args:
            config: Configuration with Mistral API key and settings
        """
        self.api_key = config.get('mistral_api_key')
        self.model = config.get('mistral_model', 'mistral-large-latest')
        self.temperature = config.get('temperature', 0.3)
        self.max_tokens = config.get('max_tokens', 4096)
        
        if not self.api_key:
            raise ValueError("Mistral API key is required")
        
        # Initialize Mistral client
        self.client = MistralClient(api_key=self.api_key)
        
        # Code review system prompt
        self.system_prompt = """You are an expert code reviewer. Analyze code for:
1. Bug risks and logical errors
2. Security vulnerabilities
3. Performance issues
4. Style violations
5. Missing documentation
6. Best practice violations

Always provide:
- Confidence score (0-100%)
- Severity (critical/high/medium/low)
- Category (bug_risk/security/performance/style/documentation/best_practice)
- Specific line numbers if possible
- Actionable suggestions

Return valid JSON only, no additional text."""
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10)
    )
    async def review_code(
        self, 
        code: str, 
        file_path: str, 
        language: str,
        ast_info: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Review a piece of code using Mistral AI
        
        Args:
            code: Source code to review
            file_path: Path to the file
            language: Programming language
            ast_info: AST information about the code structure
            
        Returns:
            List of review comments
        """
        try:
            # Prepare the prompt
            prompt = get_review_prompt(code, file_path, language, ast_info)
            
            # Create messages
            messages = [
                ChatMessage(role="system", content=self.system_prompt),
                ChatMessage(role="user", content=prompt)
            ]
            
            # Make API call
            logger.info(f"Reviewing {file_path} with Mistral {self.model}")
            
            # Run in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: self.client.chat(
                    model=self.model,
                    messages=messages,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens
                )
            )
            
            # Parse response
            response_text = response.choices[0].message.content
            logger.debug(f"Response received for {file_path}")
            
            # Extract JSON from response
            comments = self._parse_response(response_text)
            
            # Add metadata
            for comment in comments:
                comment['language'] = language
                comment['file'] = file_path
                comment['model'] = self.model
            
            logger.info(f"Generated {len(comments)} comments for {file_path}")
            return comments
            
        except Exception as e:
            logger.error(f"Error reviewing code with Mistral: {e}")
            return [self._get_error_comment(str(e), file_path)]
    
    def _parse_response(self, response_text: str) -> List[Dict[str, Any]]:
        """
        Parse Mistral response and extract JSON
        
        Args:
            response_text: Raw response from Mistral
            
        Returns:
            Parsed list of comments
        """
        try:
            # Clean response text
            response_text = response_text.strip()
            
            # Remove markdown code blocks if present
            if response_text.startswith('```json'):
                response_text = response_text[7:]
            if response_text.startswith('```'):
                response_text = response_text[3:]
            if response_text.endswith('```'):
                response_text = response_text[:-3]
            
            response_text = response_text.strip()
            
            # Try to parse as JSON directly
            data = json.loads(response_text)
            
            # Handle different response formats
            if isinstance(data, list):
                comments = data
            elif isinstance(data, dict):
                if 'comments' in data:
                    comments = data['comments']
                elif 'review' in data:
                    comments = data['review']
                elif 'issues' in data:
                    comments = data['issues']
                else:
                    comments = [data]
            else:
                comments = []
            
            # Validate and clean comments
            validated_comments = []
            for comment in comments:
                validated = self._validate_comment(comment)
                if validated:
                    validated_comments.append(validated)
            
            return validated_comments
            
        except json.JSONDecodeError as e:
            logger.warning(f"JSON parse error: {e}")
            # Try to extract JSON from text using regex
            import re
            # Look for array pattern
            array_pattern = r'\[[\s\S]*\]'
            match = re.search(array_pattern, response_text)
            if match:
                try:
                    data = json.loads(match.group())
                    if isinstance(data, list):
                        return [self._validate_comment(c) for c in data if self._validate_comment(c)]
                except:
                    pass
            
            # Look for object pattern
            object_pattern = r'\{[\s\S]*\}'
            matches = re.findall(object_pattern, response_text)
            comments = []
            for match in matches:
                try:
                    data = json.loads(match)
                    if isinstance(data, dict):
                        validated = self._validate_comment(data)
                        if validated:
                            comments.append(validated)
                except:
                    continue
            
            return comments
    
    def _validate_comment(self, comment: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Validate and normalize a comment
        
        Args:
            comment: Raw comment dictionary
            
        Returns:
            Validated comment or None
        """
        if not isinstance(comment, dict):
            return None
        
        # Required field
        if 'comment' not in comment:
            return None
        
        # Set defaults for missing fields
        comment.setdefault('line', 0)
        comment.setdefault('severity', 'medium')
        comment.setdefault('category', 'best_practice')
        comment.setdefault('suggestion', comment.get('comment', ''))
        
        # Validate and set confidence score
        if 'confidence' in comment:
            try:
                confidence = float(comment['confidence'])
                if 0 <= confidence <= 100:
                    comment['confidence'] = confidence
                else:
                    comment['confidence'] = 50
            except (ValueError, TypeError):
                comment['confidence'] = 50
        else:
            comment['confidence'] = 50
        
        # Validate severity
        valid_severities = ['critical', 'high', 'medium', 'low']
        if comment['severity'] not in valid_severities:
            comment['severity'] = 'medium'
        
        # Validate category
        valid_categories = ['bug_risk', 'security', 'performance', 'style', 'documentation', 'best_practice']
        if comment['category'] not in valid_categories:
            comment['category'] = 'best_practice'
        
        # Ensure comment is not too long
        if len(comment['comment']) > 500:
            comment['comment'] = comment['comment'][:497] + "..."
        
        if len(comment['suggestion']) > 500:
            comment['suggestion'] = comment['suggestion'][:497] + "..."
        
        return comment
    
    def _get_error_comment(self, error_msg: str, file_path: str) -> Dict[str, Any]:
        """Generate error comment when review fails"""
        return {
            'file': file_path,
            'line': 0,
            'comment': f"Error during review: {error_msg[:200]}",
            'suggestion': "Please check the file and try again. Make sure the code is valid.",
            'severity': 'low',
            'confidence': 0,
            'category': 'best_practice',
            'language': 'unknown',
            'model': self.model,
            'error': True
        }
    
    async def review_multiple_files(
        self, 
        files: List[Dict[str, Any]], 
        max_concurrent: int = 3
    ) -> List[Dict[str, Any]]:
        """
        Review multiple files concurrently
        
        Args:
            files: List of file dictionaries with 'content', 'path', 'language'
            max_concurrent: Maximum concurrent reviews
            
        Returns:
            Combined list of comments
        """
        all_comments = []
        
        # Create semaphore for rate limiting
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def review_with_semaphore(file_data):
            async with semaphore:
                return await self.review_code(
                    code=file_data['content'],
                    file_path=file_data['path'],
                    language=file_data['language'],
                    ast_info=file_data.get('ast_info')
                )
        
        # Create tasks
        tasks = [review_with_semaphore(file_data) for file_data in files]
        
        # Execute all tasks
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Collect results
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Error in concurrent review: {result}")
            else:
                all_comments.extend(result)
        
        return all_comments