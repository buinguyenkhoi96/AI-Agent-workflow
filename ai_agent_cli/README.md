# Agentic AI Coding CLI

A minimal **agentic AI coding workflow** in Python with a human-in-the-loop pipeline.

## Features

- **Planner Agent** – Analyzes goals and generates development task plans
- **Developer Agent** – Implements code using file and shell tools
- **Tester Agent** – Generates tests and runs pytest
- **Orchestrator** – Coordinates the agent pipeline with retry logic
- **CLI Interface** – Typer + Rich for interactive plan approval and editing

## Requirements

- Python 3.11+
- OpenAI-compatible API (OpenAI, Ollama, etc.)
- Set `OPENAI_API_KEY` or pass `--api-key`

## Installation

```bash
pip install -e .
# or
pip install -r requirements.txt
pip install -e .
```

## Usage

```bash
ai-agent "build a todo api using fastapi"
```

Or with options:

```bash
ai-agent "create a Python calculator" --workspace ./my_project -m gpt-4o-mini
```

## Workflow

1. **User enters goal** in the CLI
2. **Planner** generates a task list
3. **User approves, rejects, or edits** the plan
4. **Developer** executes tasks sequentially (write_file, read_file, run_shell)
5. **Tester** generates and runs pytest after each task
6. If tests fail → **Developer retries** (up to 3 times)
7. Continue until all tasks complete

## Project Structure

```
ai_agent_cli/
├── cli/main.py       # Typer CLI
├── agents/
│   ├── planner.py    # Task planning
│   ├── developer.py  # Code implementation
│   └── tester.py    # Test generation & pytest
├── core/
│   ├── orchestrator.py
│   ├── state.py
│   └── llm_client.py # Swappable LLM provider
├── tools/
│   ├── file_tools.py # write_file, read_file
│   └── shell_tools.py# run_shell
├── workspace/        # Generated code output
└── requirements.txt
```

## LLM Provider

The LLM client is OpenAI-compatible. Use `--base-url` for local models (e.g., Ollama):

```bash
ai-agent "hello" --base-url http://localhost:11434/v1 --model llama3.2
```
