# Configs

## Responsibility

Configuration files define local runtime behavior, model metadata, prompts, memory storage, embeddings, and knowledge indexing.

## Important Files

- `runtime.yaml`: selected model, Ollama base URL, session path
- `models.yaml`: model registry
- `memory.yaml`: memory and ChromaDB paths
- `embeddings.yaml`: embedding behavior
- `knowledge.yaml`: index and graph settings
- `prompts/`: system, developer, chat, and summarizer prompts

## Request Flow

Backend managers load these files at startup or on demand to avoid hardcoding operational behavior in Python modules.

## Extension Points

Add models in `models.yaml`, prompts in `prompts/`, and memory/indexing settings in the relevant YAML files.
