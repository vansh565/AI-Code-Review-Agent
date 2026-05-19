"""
Output Formatter - Formats review results for display
"""

from typing import List, Dict, Any
from datetime import datetime

from utils.logger import setup_logger

logger = setup_logger(__name__)

class OutputFormatter:
    """Formats review output for different destinations"""
    
    def generate_summary(self, comments: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate summary statistics"""
        if not comments:
            return {
                'total_issues': 0,
                'by_severity': {},
                'by_category': {},
                'top_issues': []
            }
        
        # Count by severity
        severity_counts = {}
        for comment in comments:
            severity = comment.get('severity', 'medium')
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
        
        # Count by category
        category_counts = {}
        for comment in comments:
            category = comment.get('category', 'general')
            category_counts[category] = category_counts.get(category, 0) + 1
        
        # Get top issues (highest severity and highest confidence)
        severity_order = {'critical': 4, 'high': 3, 'medium': 2, 'low': 1}
        sorted_comments = sorted(
            comments,
            key=lambda x: (severity_order.get(x.get('severity', 'low'), 0), x.get('confidence', 0)),
            reverse=True
        )
        
        top_issues = []
        for comment in sorted_comments[:5]:
            top_issues.append({
                'file': comment.get('file', 'unknown'),
                'line': comment.get('line', 0),
                'severity': comment.get('severity', 'medium'),
                'comment': comment.get('comment', '')[:100]
            })
        
        return {
            'total_issues': len(comments),
            'by_severity': severity_counts,
            'by_category': category_counts,
            'top_issues': top_issues,
            'average_confidence': sum(c.get('confidence', 0) for c in comments) / len(comments) if comments else 0
        }
    
    def to_markdown(self, review_results: Dict[str, Any]) -> str:
        """Convert review results to markdown format"""
        metadata = review_results.get('metadata', {})
        comments = review_results.get('comments', [])
        summary = review_results.get('summary', {})
        
        markdown = f"""# AI Code Review Report

## Metadata
- **Total Files**: {metadata.get('total_files', 0)}
- **Total Comments**: {metadata.get('total_comments', 0)}
- **High Confidence**: {metadata.get('high_confidence', 0)}
- **Medium Confidence**: {metadata.get('medium_confidence', 0)}
- **Low Confidence**: {metadata.get('low_confidence', 0)}
- **Model Used**: {metadata.get('model_used', 'unknown')}
- **Generated**: {metadata.get('timestamp', datetime.now().isoformat())}

## Summary
- **Total Issues Found**: {summary.get('total_issues', 0)}
- **Average Confidence**: {summary.get('average_confidence', 0):.1f}%

### Issues by Severity
"""
        
        for severity, count in summary.get('by_severity', {}).items():
            markdown += f"- **{severity.upper()}**: {count}\n"
        
        markdown += "\n### Issues by Category\n"
        for category, count in summary.get('by_category', {}).items():
            markdown += f"- **{category}**: {count}\n"
        
        markdown += "\n## Top Issues\n"
        for idx, issue in enumerate(summary.get('top_issues', []), 1):
            markdown += f"""
### {idx}. {issue.get('severity', 'MEDIUM').upper()} Issue
- **File**: {issue.get('file')}
- **Line**: {issue.get('line', 'N/A')}
- **Issue**: {issue.get('comment')}
"""
        
        markdown += "\n## All Comments\n"
        for comment in comments:
            confidence = comment.get('confidence', 0)
            confidence_label = "🔴 Low" if confidence < 50 else "🟡 Medium" if confidence < 80 else "🟢 High"
            
            markdown += f"""
### {comment.get('file')} (Line {comment.get('line', 'N/A')})
- **Severity**: {comment.get('severity', 'medium').upper()}
- **Category**: {comment.get('category', 'general')}
- **Confidence**: {confidence}% ({confidence_label})
- **Issue**: {comment.get('comment')}
- **Suggestion**: {comment.get('suggestion')}

---
"""
        
        return markdown
    
    def to_html(self, review_results: Dict[str, Any]) -> str:
        """Convert review results to HTML format"""
        markdown = self.to_markdown(review_results)
        
        # Simple markdown to HTML conversion
        html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>AI Code Review Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; line-height: 1.6; }}
        h1 {{ color: #333; border-bottom: 2px solid #4CAF50; }}
        h2 {{ color: #555; margin-top: 30px; }}
        h3 {{ color: #666; }}
        .high-confidence {{ color: #28a745; }}
        .medium-confidence {{ color: #ffc107; }}
        .low-confidence {{ color: #dc3545; }}
        .severity-critical {{ color: #dc3545; font-weight: bold; }}
        .severity-high {{ color: #fd7e14; font-weight: bold; }}
        .comment-box {{ background: #f8f9fa; padding: 15px; margin: 10px 0; border-radius: 5px; }}
        hr {{ margin: 20px 0; }}
    </style>
</head>
<body>
{self._markdown_to_html(markdown)}
</body>
</html>
"""
        return html
    
    def _markdown_to_html(self, markdown: str) -> str:
        """Simple markdown to HTML converter"""
        import re
        
        # Headers
        html = re.sub(r'^# (.*?)$', r'<h1>\1</h1>', markdown, flags=re.MULTILINE)
        html = re.sub(r'^## (.*?)$', r'<h2>\1</h2>', html, flags=re.MULTILINE)
        html = re.sub(r'^### (.*?)$', r'<h3>\1</h3>', html, flags=re.MULTILINE)
        
        # Bold
        html = re.sub(r'\*\*(.*?)\*\*', r'<strong>\1</strong>', html)
        
        # Lists
        html = re.sub(r'^- (.*?)$', r'<li>\1</li>', html, flags=re.MULTILINE)
        html = re.sub(r'(<li>.*?</li>)', r'<ul>\1</ul>', html, flags=re.DOTALL)
        
        # Line breaks
        html = html.replace('\n', '<br>\n')
        
        return html