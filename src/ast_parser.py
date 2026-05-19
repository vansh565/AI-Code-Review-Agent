"""
AST Parser - Parses code files using Abstract Syntax Trees
"""

import ast
import re
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
import asyncio

from utils.logger import setup_logger

logger = setup_logger(__name__)

class ASTParser:
    """Parser for extracting code structure using AST"""
    
    def __init__(self):
        self.supported_languages = {
            '.py': self._parse_python,
            '.js': self._parse_javascript,
            '.ts': self._parse_typescript,
            '.go': self._parse_go,
            '.java': self._parse_java
        }
    
    async def parse_file(self, file_path: str) -> Optional[Dict[str, Any]]:
        """
        Parse a code file and extract structure
        
        Args:
            file_path: Path to the file
            
        Returns:
            Dictionary containing parsed information
        """
        try:
            # Get file extension
            ext = Path(file_path).suffix.lower()
            
            if ext not in self.supported_languages:
                logger.debug(f"Unsupported file type: {ext}")
                return None
            
            # Read file content
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check file size (max 100KB)
            if len(content) > 100 * 1024:
                logger.warning(f"File too large: {file_path} ({len(content)} bytes)")
                return None
            
            # Parse based on language
            parser = self.supported_languages[ext]
            
            # Run parser in thread pool
            loop = asyncio.get_event_loop()
            parsed_info = await loop.run_in_executor(
                None,
                lambda: parser(content, file_path)
            )
            
            if parsed_info:
                parsed_info['file_path'] = file_path
                parsed_info['language'] = self._get_language_from_ext(ext)
                parsed_info['size'] = len(content)
                parsed_info['lines'] = content.count('\n') + 1
            
            return parsed_info
            
        except Exception as e:
            logger.error(f"Error parsing {file_path}: {e}")
            return None
    
    def _parse_python(self, content: str, file_path: str) -> Dict[str, Any]:
        """Parse Python file using built-in ast module"""
        try:
            tree = ast.parse(content)
            
            functions = []
            classes = []
            imports = []
            complexity = 0
            
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    functions.append(node.name)
                    # Calculate cyclomatic complexity
                    complexity += sum(1 for _ in ast.walk(node) if isinstance(_, (ast.If, ast.While, ast.For, ast.ExceptHandler)))
                elif isinstance(node, ast.ClassDef):
                    classes.append(node.name)
                elif isinstance(node, ast.Import):
                    imports.extend([alias.name for alias in node.names])
                elif isinstance(node, ast.ImportFrom):
                    imports.append(f"{node.module}.{node.names[0].name}")
            
            return {
                'ast_info': {
                    'functions': functions[:20],
                    'classes': classes[:20],
                    'imports': imports[:20],
                    'complexity': complexity,
                    'total_functions': len(functions),
                    'total_classes': len(classes)
                }
            }
        except SyntaxError as e:
            logger.error(f"Syntax error in {file_path}: {e}")
            return {'ast_info': {'error': str(e)}}
    
    def _parse_javascript(self, content: str, file_path: str) -> Dict[str, Any]:
        """Parse JavaScript file using regex patterns"""
        functions = re.findall(r'function\s+(\w+)\s*\(', content)
        classes = re.findall(r'class\s+(\w+)', content)
        imports = re.findall(r'import\s+.*?from\s+[\'"](.+?)[\'"]', content)
        
        return {
            'ast_info': {
                'functions': functions[:20],
                'classes': classes[:20],
                'imports': imports[:20],
                'complexity': len(re.findall(r'\bif\b|\bfor\b|\bwhile\b', content))
            }
        }
    
    def _parse_typescript(self, content: str, file_path: str) -> Dict[str, Any]:
        """Parse TypeScript file using regex patterns"""
        functions = re.findall(r'(?:function|const)\s+(\w+)\s*[=:(]', content)
        classes = re.findall(r'class\s+(\w+)', content)
        interfaces = re.findall(r'interface\s+(\w+)', content)
        imports = re.findall(r'import\s+.*?from\s+[\'"](.+?)[\'"]', content)
        
        return {
            'ast_info': {
                'functions': functions[:20],
                'classes': classes[:20],
                'interfaces': interfaces[:20],
                'imports': imports[:20],
                'complexity': len(re.findall(r'\bif\b|\bfor\b|\bwhile\b|\bswitch\b', content))
            }
        }
    
    def _parse_go(self, content: str, file_path: str) -> Dict[str, Any]:
        """Parse Go file using regex patterns"""
        functions = re.findall(r'func\s+(\w+)\s*\(', content)
        structs = re.findall(r'type\s+(\w+)\s+struct', content)
        imports = re.findall(r'import\s+[\'"](.+?)[\'"]', content)
        
        return {
            'ast_info': {
                'functions': functions[:20],
                'structs': structs[:20],
                'imports': imports[:20],
                'complexity': len(re.findall(r'\bif\b|\bfor\b|\brange\b', content))
            }
        }
    
    def _parse_java(self, content: str, file_path: str) -> Dict[str, Any]:
        """Parse Java file using regex patterns"""
        classes = re.findall(r'(?:public|private|protected)?\s*class\s+(\w+)', content)
        methods = re.findall(r'(?:public|private|protected)?\s*\w+\s+(\w+)\s*\(', content)
        imports = re.findall(r'import\s+(.+?);', content)
        
        return {
            'ast_info': {
                'classes': classes[:20],
                'methods': methods[:20],
                'imports': imports[:20],
                'complexity': len(re.findall(r'\bif\b|\bfor\b|\bwhile\b|\bswitch\b', content))
            }
        }
    
    def _get_language_from_ext(self, ext: str) -> str:
        """Get language name from file extension"""
        mapping = {
            '.py': 'Python',
            '.js': 'JavaScript',
            '.jsx': 'JavaScript',
            '.ts': 'TypeScript',
            '.tsx': 'TypeScript',
            '.go': 'Go',
            '.java': 'Java'
        }
        return mapping.get(ext, 'Unknown')