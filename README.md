# AFC Chatbot

A lightweight CLI chatbot that integrates with OpenRouter API. Features conversation management, model switching, reasoning display, and real-time markdown rendering in the terminal.

**Supported Python:** 3.10+

**Status:** ✅ All tests passing (12/12) | Code quality: 9.97/10 (main.py) / 9.55/10 (tests)

## Features

- **Customizable AI Models:** Easily switch between different AI models provided by OpenRouter.
- **Reasoning Display:** For models that support it, view the AI's reasoning process alongside its response.
- **Conversation Management:**
  - Save conversations with AI-generated titles.
  - Load previous conversations to continue where you left off.
  - Start fresh conversations with optional auto-save.
- **Multi-line Input:** Type longer messages by ending a line with `\` and pressing Enter on an empty line to finish.
- **Rich Console Output:** Visually enhanced terminal experience with real-time markdown rendering.
- **File Context:** Append file contents to conversations via the `/file` command.

## Quick Start

### Prerequisites

- Python 3.10 or newer
- An API Key from [OpenRouter.ai](https://openrouter.ai/)

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/AFG473319/afc-chatbot.git
   cd afc-chatbot
   ```

2. Create and activate a virtual environment:
   
   **Windows:**
   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   ```
   
   **macOS/Linux:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   python -m pip install -r requirements.txt
   ```

4. Create a `.env` file at the project root with your OpenRouter API key:
   ```text
   OPENROUTER_API_KEY=your_api_key_here
   ```

### Run the Chatbot

```bash
python main.py
```

Type messages and use the slash commands below. Type `exit` to quit.

## Commands

- **`/change <model>`** — Switch to another model. The program asks if the model supports reasoning (yes/no).
- **`/clear`** — Clear the conversation history in memory.
- **`/new`** — Start a new conversation (prompts to save current one first).
- **`/save`** — Save the conversation to `history.json` (title is AI-generated).
- **`/load`** — Load `history.json` into memory if present.
- **`/file <path>`** — Append a file's contents to the conversation as a user message.
- **`/summarize`** — Generate and display a summary of the conversation.

## Architecture

The code uses small, focused helper functions to improve readability, testability, and maintainability:

- **`_make_payload()`** — Builds the request payload for the chat completion endpoint.
- **`_send_stream_request()`** — Sends a streaming POST request to OpenRouter API.
- **`_process_stream_response()`** — Parses streaming Server-Sent Events and renders with `rich.Markdown`.
- **`_generate_title()`** — Generates conversation titles via the API with graceful fallback to "Untitled Conversation".
- **`handle_command()`** — Dispatches slash commands to appropriate handlers.

## Testing

Run the unit test suite:
```bash
pytest tests/test_main.py -v
```

**Test Coverage:**
- All 12 tests passing
- Isolated tests using `monkeypatch` and `tmp_path`
- Network calls mocked—tests run offline
- Tests cover: model switching, conversation clearing, save/load, file operations, `/new` flow, and error handling

## Code Quality

**Linting:**
```bash
python -m pylint main.py tests/test_main.py
python -m pylint tests/test_main.py  # run separately if desired
```

Current score: **9.97/10** (main.py) | **9.55/10** (tests) ✅

> Note: Pylint may report an import warning for `main` in the test file due to dynamic imports used by the tests; this is expected.

## Project Files

- `main.py` — Main chatbot CLI implementation
- `tests/test_main.py` — Unit tests for all features
- `requirements.txt` — Python dependencies
- `history.json` — Auto-generated conversation history file
- `.env` — Environment variables (API key)

## Technical Notes

- `HEADERS` is a module-level dict that gets augmented at runtime with `Authorization` when `OPENROUTER_API_KEY` is present.
- Streaming responses are parsed line-by-line expecting Server-Sent Events prefixed with `data: ` and JSON payloads containing `choices[].delta`.
- The display uses `rich.Markdown` for incremental real-time rendering of responses.
- Reasoning content and response content are displayed separately when the model supports reasoning.

## Contributing

Issues and pull requests are welcome! If adding features that involve API behavior, please add tests that mock `main.requests.post` to keep the test suite offline-safe.