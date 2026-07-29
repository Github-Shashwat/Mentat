# Workflows

## Responsibility

Workflows define reusable autonomous execution patterns and the engine that runs them.

## Important Files

- `registry.py`: workflow templates
- `executor.py`: workflow engine
- `templates/`: package for future workflow template modules

## Request Flow

The engine selects a workflow, plans steps, executes them through tools, records observations, asks for critique, stores memory, and returns an updated task.

## Extension Points

Add workflow templates for new repeatable task shapes without bypassing tool permissions.
