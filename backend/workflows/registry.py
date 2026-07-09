from __future__ import annotations

from pydantic import BaseModel, Field


class WorkflowTemplate(BaseModel):
    name: str
    description: str
    keywords: list[str]
    preferred_tools: list[str]
    expected_outputs: list[str] = Field(default_factory=list)


class WorkflowRegistry:
    def __init__(self) -> None:
        self._templates = {
            template.name: template
            for template in [
                WorkflowTemplate(
                    name="repository_analysis",
                    description="Inspect repository state and summarize codebase signals.",
                    keywords=["repo", "repository", "codebase", "git", "analyze"],
                    preferred_tools=["filesystem", "git", "document"],
                    expected_outputs=["repository summary", "git status", "notable files"],
                ),
                WorkflowTemplate(
                    name="document_summarization",
                    description="Find and summarize documents, then optionally create a report.",
                    keywords=["summarize", "pdf", "document", "report", "research"],
                    preferred_tools=["filesystem", "document"],
                    expected_outputs=["document summaries", "markdown report"],
                ),
                WorkflowTemplate(
                    name="research",
                    description="Use browser and document tools to collect public information.",
                    keywords=["research", "search", "web", "google"],
                    preferred_tools=["browser", "document"],
                    expected_outputs=["research notes", "sources"],
                ),
                WorkflowTemplate(
                    name="file_organization",
                    description="List, inspect, and organize files through filesystem operations.",
                    keywords=["organize", "files", "folder", "move", "rename"],
                    preferred_tools=["filesystem"],
                    expected_outputs=["organized files", "operation summary"],
                ),
                WorkflowTemplate(
                    name="python_execution",
                    description="Run approved Python scripts and inspect the result.",
                    keywords=["python", "script", "run", "execute"],
                    preferred_tools=["python"],
                    expected_outputs=["stdout", "stderr", "exit code"],
                ),
                WorkflowTemplate(
                    name="git_operations",
                    description="Inspect or perform git operations through the tool runtime.",
                    keywords=["git", "commit", "branch", "pull", "push", "diff"],
                    preferred_tools=["git"],
                    expected_outputs=["git result"],
                ),
            ]
        }

    def list(self) -> list[WorkflowTemplate]:
        return list(self._templates.values())

    def get(self, name: str) -> WorkflowTemplate:
        return self._templates[name]

    def match(self, goal: str) -> WorkflowTemplate:
        lowered = goal.lower()
        if any(
            keyword in lowered for keyword in ["git", "commit", "branch", "pull", "push", "diff"]
        ):
            return self._templates["git_operations"]
        scored = [
            (sum(1 for keyword in template.keywords if keyword in lowered), template)
            for template in self._templates.values()
        ]
        scored.sort(key=lambda item: item[0], reverse=True)
        return scored[0][1] if scored and scored[0][0] > 0 else self._templates["file_organization"]
