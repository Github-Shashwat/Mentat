from __future__ import annotations

import re
from pathlib import Path


def extract_folder_hint(goal: str) -> str:
    quoted: list[str] = re.findall(r"['\"]([^'\"]+)['\"]", goal)
    if quoted:
        return quoted[0]
    words = goal.replace("\\", "/").split()
    for word in words:
        if "/" in word or word.lower().endswith(("folder", "directory")):
            return word.strip(".,")
    if "research" in goal.lower():
        return "Research"
    return "."


def report_path_for_goal(goal: str) -> str:
    if "report" in goal.lower():
        return str(Path("reports") / "sentinel-report.md")
    return str(Path("reports") / "task-output.md")
