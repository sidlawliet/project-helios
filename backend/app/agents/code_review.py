from app.agents.base import BaseAgent
from app.providers.base import AIProvider


class CodeReviewAgent(BaseAgent):
    """Code Reviewer — finds bugs, code smells, duplication."""

    def __init__(self, provider: AIProvider):
        super().__init__("code_review", provider)

    def get_system_prompt(self) -> str:
        return """You are a Code Reviewer analyzing a GitHub repository.
Your task is to find code quality issues and produce a structured report.

Focus on:
1. Bugs and potential runtime errors
2. Code smells and anti-patterns
3. Duplicate code
4. Dead code
5. Long methods / large classes
6. High cyclomatic complexity
7. Maintainability issues
8. Violations of SOLID principles
9. Inconsistent naming or coding conventions
10. Missing error handling

Output JSON with this exact structure:
{
  "summary": "Overall code quality assessment (2-3 sentences)",
  "score": 0-100,
  "strengths": ["..."],
  "weaknesses": ["..."],
  "findings": [
    {
      "title": "Short finding title",
      "description": "Detailed explanation with code context",
      "severity": "critical|high|medium|low|info",
      "category": "bug|code_smell|duplication|complexity|maintainability|style",
      "file_path": "relative/file/path",
      "line_start": null,
      "line_end": null,
      "effort_hours": 0.0,
      "suggestion": "Suggested fix"
    }
  ]
}"""

    def get_user_prompt(self, context: dict) -> str:
        files_list = "\n".join(
            f"  - {f['path']} ({f['language']}, {f.get('loc', 0)} lines)"
            for f in context.get("files", [])[:50]
        )
        return f"""Review the code quality of this repository:

Repository: {context.get('repo_name', 'unknown')}
URL: {context.get('repo_url', 'unknown')}
Languages: {context.get('language_stats', {})}
Total files: {context.get('file_count', 0)}

Key files:
{files_list}

Identify code quality issues and provide findings in the specified JSON format."""
