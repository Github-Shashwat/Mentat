from __future__ import annotations

from backend.agents.reasoning import extract_folder_hint, report_path_for_goal
from backend.tasks.plan import Plan, PlanStatus
from backend.tasks.steps import Step
from backend.workflows.registry import WorkflowTemplate


class Planner:
    def create_plan(self, goal: str, workflow: WorkflowTemplate) -> Plan:
        lowered = goal.lower()
        steps: list[Step]
        if workflow.name == "document_summarization":
            folder = extract_folder_hint(goal)
            list_step = Step(
                title="Find candidate documents",
                tool="filesystem",
                tool_input={"action": "search", "directory": folder, "query": ".pdf"},
                expected_output="List of PDF files to summarize",
            )
            read_step = Step(
                title="Extract document text",
                tool="document",
                tool_input={"path": folder},
                dependencies=[list_step.id],
                expected_output="Extracted document text or metadata",
            )
            report_step = Step(
                title="Create markdown report",
                tool="filesystem",
                tool_input={
                    "action": "write",
                    "path": report_path_for_goal(goal),
                    "content": f"# Sentinel Report\n\nGoal: {goal}\n\nGenerated from observations.",
                },
                dependencies=[read_step.id],
                expected_output="Markdown report file",
            )
            steps = [list_step, read_step, report_step]
        elif workflow.name == "git_operations":
            action = "status"
            if "diff" in lowered:
                action = "diff"
            elif "log" in lowered:
                action = "log"
            elif "branch" in lowered:
                action = "branch"
            steps = [
                Step(
                    title=f"Run git {action}",
                    tool="git",
                    tool_input={"action": action, "directory": "."},
                    expected_output="Git operation result",
                )
            ]
        elif workflow.name == "python_execution":
            steps = [
                Step(
                    title="Execute approved Python code",
                    tool="python",
                    tool_input={"code": "print('Planner Python execution placeholder')"},
                    expected_output="Python stdout, stderr, and exit code",
                )
            ]
        elif workflow.name == "research":
            steps = [
                Step(
                    title="Search the web",
                    tool="browser",
                    tool_input={"action": "google_search", "query": goal},
                    expected_output="Search result text",
                )
            ]
        elif workflow.name == "repository_analysis":
            status_step = Step(
                title="Inspect repository status",
                tool="git",
                tool_input={"action": "status", "directory": "."},
                expected_output="Git status",
            )
            list_step = Step(
                title="List repository files",
                tool="filesystem",
                tool_input={"action": "list", "directory": "."},
                expected_output="Top-level repository files",
            )
            steps = [status_step, list_step]
        else:
            steps = [
                Step(
                    title="List files",
                    tool="filesystem",
                    tool_input={"action": "list", "directory": extract_folder_hint(goal)},
                    expected_output="Directory listing",
                )
            ]
        return Plan(
            goal=goal,
            workflow=workflow.name,
            steps=steps,
            status=PlanStatus.DRAFT,
            expected_outputs=workflow.expected_outputs,
        )
