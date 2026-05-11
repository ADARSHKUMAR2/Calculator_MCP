# MCP Calculator Agent

A simple calculator assistant that combines:

- A local MCP tool server (`FastMCP`) that exposes a `calculate` tool
- A Python client that connects to the MCP server over `stdio`
- A Gradio chat UI
- An LLM call (via OpenRouter-compatible OpenAI client) that decides when to use the calculator tool

## Project Structure

- `src/calculator_server.py` - MCP server with the `calculate` tool
- `src/calculator_client.py` - Gradio chat app + MCP client + LLM integration
- `requirements.txt` - Python dependencies
- `.env` - environment variables (API keys)

## Prerequisites

- Python 3.10+ (recommended)
- `pip`
- An OpenRouter API key (used by `AsyncOpenAI` with `base_url=https://openrouter.ai/api/v1`)

## Setup

1. Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Configure environment variables in `.env`:

```env
OPENROUTER_API_KEY=your_openrouter_key_here
```

## Run

Start the chat interface:

```bash
python src/calculator_client.py
```

This launches a Gradio app in your browser.  
When you ask a math question, the assistant can call the local MCP calculator tool to compute the answer.

## How It Works

1. `calculator_client.py` starts and creates an MCP client session.
2. It launches `calculator_server.py` as a subprocess using `stdio`.
3. Available MCP tools are translated into OpenAI function-calling schema.
4. The model decides whether to call `calculate`.
5. Tool result is sent back to the model for the final response.

## Supported Operations

The `calculate` tool supports:

- `add`
- `subtract`
- `multiply`
- `divide` (returns an error string on division by zero)

## Notes

- Keep `.env` private and never commit real API keys.
- The server is local and communicates through standard input/output (`transport='stdio'`).
