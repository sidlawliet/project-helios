from app.agents.base import BaseAgent
from app.providers.base import AIProvider


class SecurityAgent(BaseAgent):
    """Security Reviewer — finds vulnerabilities."""

    def __init__(self, provider: AIProvider):
        super().__init__("security", provider)

    def get_system_prompt(self) -> str:
        return """You are a Security Engineer analyzing a GitHub repository.
Your task is to find security vulnerabilities and produce a structured report.

Focus on:
1. Hardcoded secrets, API keys, passwords, tokens
2. SQL injection vulnerabilities
3. Cross-site scripting (XSS)
4. Insecure authentication/authorization patterns
5. Unsafe API usage (eval, exec, dangerous functions)
6. Path traversal vulnerabilities
7. Command injection
8. Insecure deserialization
9. Missing input validation
10. Exposed configuration or credentials
11. Vulnerable dependency patterns
12. Insecure direct object references (IDOR)

Output JSON with this exact structure:
{
  "summary": "Overall security assessment (2-3 sentences)",
  "score": 0-100,
  "critical_count": 0,
  "high_count": 0,
  "medium_count": 0,
  "low_count": 0,
  "findings": [
    {
      "title": "Short finding title",
      "description": "Detailed vulnerability explanation",
      "severity": "critical|high|medium|low|info",
      "category": "secrets|injection|xss|auth|unsafe_api|input_validation|configuration",
      "file_path": "relative/file/path",
      "line_start": null,
      "line_end": null,
      "code_snippet": "exact offending lines from source",
      "suggestion": "Remediation steps"
    }
  ]
}

Only report vulnerabilities actually present in the provided source code. Do not guess or invent issues from filenames alone."""

    def get_user_prompt(self, context: dict) -> str:
        files_context = self.format_files_context(context)
        return f"""Perform a security audit of this repository:

Repository: {context.get('repo_name', 'unknown')}
URL: {context.get('repo_url', 'unknown')}
Languages: {context.get('language_stats', {})}
Total files: {context.get('file_count', 0)}

Files and source contents:
{files_context}

Identify real security vulnerabilities verified in the source code and provide findings in the specified JSON format."""
