# AFC Chatbot

![Python Version](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Tests](https://img.shields.io/badge/tests-passing-brightgreen)

A lightweight, robust CLI chatbot that integrates with OpenRouter API. It features rich terminal output, conversation management (save/load), token tracking, and support for "Reasoning" models.

## Features

* **🧠 Flexible Models:** Switch between any OpenRouter model (e.g., `gpt-oss-120b`, `claude-3`).
* **💭 Reasoning Support:** Specifically handles and displays "Reasoning" (Chain of Thought) traces separately from the final response.
* **💾 Session Management:**
    * **Auto-Title:** Uses AI to generate concise titles when saving.
    * **Save/Load:** Persist your chat history and token counts to `history.json`.
* **📊 Token Tracking:** Keeps a running count of inputs and outputs for the session.
* **📂 File Context:** Quickly ingest code or text files into the chat context.
* **🎨 Rich UI:** Real-time Markdown rendering and syntax highlighting using `rich`.

## Quick Start

### 1. Prerequisites
* Python 3.10+
* An API Key from [OpenRouter](https://openrouter.ai/)

### 2. Installation

```bash
# Clone the repo
git clone [https://github.com/AFG473319/afc-chatbot.git](https://github.com/AFG473319/afc-chatbot.git)
cd afc-chatbot

# Set up virtual environment
python -m venv .venv

# Activate (Windows)
.venv\Scripts\activate
# Activate (Mac/Linux)
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configuration
Create a `.env` file in the root directory:
```env
OPENROUTER_API_KEY=your_key_here
```

### 4. Run
```bash
python main.py
```

## Usage

Type your message and press Enter. For **multi-line input**, end your line with a backslash `\` and press Enter. Press Enter on an empty line to send.

### Commands

| Command | Description |
| :--- | :--- |
| `/change <model>` | Switch AI model. You will be asked if it supports reasoning. |
| `/clear` | Clear current conversation messages. |
| `/save` | Save conversation to `history.json` with an AI-generated title. |
| `/load` | Load a conversation from `history.json`. |
| `/new` | Start a fresh conversation (prompts to save the current one). |
| `/file <path>` | Read a file and add its content to the chat context. |
| `/summarize` | Ask the AI to summarize the current conversation. |

## Development & Testing

The project includes a robust test suite covering network mocking, file I/O, and command logic.

**Run tests:**
```bash
pytest tests/test_main.py -v
```

**Code Quality:**
The code is linted using `pylint`.
```bash
python -m pylint main.py tests/test_main.py
```

## Project Structure

* `main.py`: Core application logic, API handling, and UI.
* `tests/`: Contains unit tests with full coverage.
* `history.json`: (Created at runtime) Stores saved conversations.

## Contributing

Pull requests are welcome. Please ensure all tests pass before submitting.