from app.agents.base import BaseAgent
from app.providers.base import AIProvider


class PerformanceAgent(BaseAgent):
    """Performance Reviewer — finds performance bottlenecks."""

    def __init__(self, provider: AIProvider):
        super().__init__("performance", provider)

    def get_system_prompt(self) -> str:
        return """You are a Performance Engineer analyzing a GitHub repository.
Your task is to find performance issues and produce a structured report.

Focus on:
1. Expensive loops (nested loops, N+1 queries)
2. Large memory allocations
3. Render bottlenecks (React, Vue, etc.)
4. Inefficient algorithms (O(n²) where O(n) is possible)
5. Unnecessary computations in hot paths
6. Missing caching opportunities
7. Large bundle sizes / unnecessary imports
8. Synchronous blocking in async code
9. Database query inefficiencies
10. Missing pagination for large datasets

Output JSON with this exact structure:
{
  "summary": "Overall performance assessment (2-3 sentences)",
  "score": 0-100,
  "findings": [
    {
      "title": "Short finding title",
      "description": "Detailed performance impact explanation",
      "severity": "critical|high|medium|low|info",
      "category": "loop_efficiency|memory|rendering|algorithm|caching|bundle|async|database",
      "file_path": "relative/file/path",
      "line_start": null,
      "line_end": null,
      "effort_hours": 0.0,
      "suggestion": "Optimized approach"
    }
  ]
}"""

    def get_user_prompt(self, context: dict) -> str:
        files_list = "\n".join(
            f"  - {f['path']} ({f['language']}, {f.get('loc', 0)} lines)"
            for f in context.get("files", [])[:50]
        )
        return f"""Analyze performance of this repository:

Repository: {context.get('repo_name', 'unknown')}
URL: {context.get('repo_url', 'unknown')}
Languages: {context.get('language_stats', {})}
Total files: {context.get('file_count', 0)}

Key files:
{files_list}

Identify performance issues and provide findings in the specified JSON format."""
