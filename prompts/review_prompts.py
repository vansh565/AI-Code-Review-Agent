"""
Prompt Templates for Mistral AI Code Review
"""

from typing import Optional, Dict, Any


def get_review_prompt(
    code: str,
    file_path: str,
    language: str,
    ast_info: Optional[Dict[str, Any]] = None
) -> str:
    """
    Generate review prompt for Mistral AI

    Args:
        code: Source code to review
        file_path: Path to the file
        language: Programming language
        ast_info: AST information (optional)

    Returns:
        Formatted prompt string
    """

    # Prepare AST context if available
    ast_context = ""

    if ast_info and not ast_info.get('error'):
        functions = ast_info.get('functions', [])[:10]
        classes = ast_info.get('classes', [])[:10]
        imports = ast_info.get('imports', [])[:10]

        if functions or classes or imports:
            ast_context = f"""
## Code Structure Analysis:
- Functions defined: {', '.join(functions) if functions else 'None detected'}
- Classes defined: {', '.join(classes) if classes else 'None detected'}
- Imports/Libraries: {', '.join(imports) if imports else 'None detected'}
- Complexity score: {ast_info.get('complexity', 'unknown')}
"""

    # Truncate code if too long
    code_preview = code

    if len(code) > 3000:
        code_preview = code[:3000] + "\n... (truncated for brevity)"

    prompt = f"""
You are a senior software engineer and security reviewer.

Review the following {language} code from file: `{file_path}`

{ast_context}

## Code to Review:

```{language.lower()}
{code_preview}
Analyze the code for:

Bugs

Security vulnerabilities

Performance issues

Bad coding practices

Maintainability problems

Return ONLY valid JSON.

Schema:
{{
"comments": [
{{
"line": 0,
"category": "bug_risk",
"severity": "high",
"confidence": 90,
"comment": "Issue description",
"suggestion": "Suggested fix"
}}
]
}}

Severity Definitions:

critical = severe security issue or crash risk

high = major bug or vulnerability

medium = maintainability or performance issue

low = style or minor improvement

Confidence Guidelines:

90-100 = very certain

70-89 = likely correct

50-69 = uncertain

0-49 = requires human verification

Rules:

Only report real issues visible in the code

Do not hallucinate missing context

Use lower confidence if uncertain

Maximum 5 issues

Keep comments concise and actionable

Return JSON only

Do not include markdown explanations

"""


    return prompt.strip()