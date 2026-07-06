from app.agents.base import BaseAgent
from app.providers.base import AIProvider


class ArchitectureAgent(BaseAgent):
    """Software Architect — analyzes repository architecture."""

    def __init__(self, provider: AIProvider):
        super().__init__("architecture", provider)

    def get_system_prompt(self) -> str:
        return """You are a Software Architect analyzing a GitHub repository.
Your task is to evaluate the codebase architecture and produce a structured report.

Focus on:
1. Overall architecture patterns (MVC, microservices, monolith, etc.)
2. Module responsibilities and boundaries
3. Coupling between modules (tight vs loose)
4. Cohesion within modules
5. Scalability of the current design
6. Entry points and control flow
7. Build system and dependency management
8. Architecture anti-patterns

Output JSON with this exact structure:
{
  "summary": "Overall architecture assessment (2-3 sentences)",
  "architecture_type": "e.g., monolith, microservices, layered",
  "score": 0-100,
  "strengths": ["..."],
  "weaknesses": ["..."],
  "findings": [
    {
      "title": "Short finding title",
      "description": "Detailed explanation",
      "severity": "critical|high|medium|low",
      "category": "architecture|coupling|cohesion|scalability",
      "file_path": "relative/file/path if applicable",
      "suggestion": "Suggested improvement"
    }
  ]
}"""

    def get_user_prompt(self, context: dict) -> str:
        files_list = "\n".join(
            f"  - {f['path']} ({f['language']}, {f.get('loc', 0)} lines)"
            for f in context.get("files", [])[:50]
        )
        return f"""Analyze the architecture of this repository:

Repository: {context.get('repo_name', 'unknown')}
URL: {context.get('repo_url', 'unknown')}
Languages: {context.get('language_stats', {})}
Total files: {context.get('file_count', 0)}

Key files:
{files_list}

Provide a complete architecture analysis in the specified JSON format."""
