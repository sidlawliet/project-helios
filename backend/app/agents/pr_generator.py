from app.agents.base import BaseAgent
from app.providers.base import AIProvider


class PRGeneratorAgent(BaseAgent):
    """Generates pull request suggestions from analysis findings."""

    def __init__(self, provider: AIProvider):
        super().__init__("pr_generator", provider)

    def get_system_prompt(self) -> str:
        return """You are a Senior Engineer generating pull requests from code analysis findings.
Given a list of findings from multiple AI agents, propose actionable pull requests.

For each PR, include:
1. A clear title
2. A description of what the PR does and why
3. The priority (critical/high/medium/low)
4. Estimated effort
5. Affected files
6. A step-by-step implementation plan

Output JSON with this exact structure:
{
  "pull_requests": [
    {
      "title": "Fix SQL injection vulnerability in user authentication",
      "description": "Detailed description of the change and its impact",
      "priority": "critical|high|medium|low",
      "effort_estimate": "e.g. 1-2 hours",
      "affected_files": ["path/to/file.py"],
      "implementation_plan": "1. Step one\n2. Step two"
    }
  ]
}"""

    def get_user_prompt(self, context: dict) -> str:
        findings = context.get("findings", [])
        findings_text = "\n".join(
            f"[{f.get('severity', 'info').upper()}] {f.get('title', '')} - {f.get('file_path', 'N/A')}: {f.get('description', '')}"
            for f in findings[:30]
        )
        return f"""Generate pull request suggestions from these code analysis findings:

Repository: {context.get('repo_name', 'unknown')}
Total findings: {len(findings)}

Findings:
{findings_text}

Propose 1-3 actionable pull requests based on the most important findings."""
