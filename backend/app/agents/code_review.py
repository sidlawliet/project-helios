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
      "code_snippet": "exact offending lines from source",
      "effort_hours": 0.0,
      "suggestion": "Suggested fix"
    }
  ]
}

Only report issues actually observed in the provided source code. Do not guess from filenames alone."""

    def get_user_prompt(self, context: dict) -> str:
        files_context = self.format_files_context(context)
        return f"""Review the code quality of this repository:

Repository: {context.get('repo_name', 'unknown')}
URL: {context.get('repo_url', 'unknown')}
Languages: {context.get('language_stats', {})}
Total files: {context.get('file_count', 0)}

Files and source contents:
{files_context}

Identify real code quality issues verified in the source code and provide findings in the specified JSON format."""
