# AFC Chatbot

A simple yet powerful chatbot that leverages the OpenRouter API for various language models, offering features like conversation saving, model switching, and rich console output.

## Features

*   **Customizable AI Models:** Easily switch between different AI models provided by OpenRouter.
*   **Reasoning Display:** For models that support it, view the AI's reasoning process alongside its response.
*   **Conversation Management:**
    *   Save conversations with AI-generated titles.
    *   Load previous conversations to continue where you left off.
*   **Multi-line Input:** Type longer messages with multi-line input support.
*   **Rich Console Output:** Enjoy a visually enhanced chat experience with `colorama` and `rich` for markdown rendering.

## Setup

### Prerequisites

*   Python 3.x
*   An API Key from [OpenRouter.ai](https://openrouter.ai/)

### Installation

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/AFG473319/afc-chatbot.git
    cd afc-chatbot
    ```

2.  **Create a virtual environment (recommended):**
    ```bash
    python -m venv .venv
    ```

3.  **Activate the virtual environment:**
    *   **Windows:**
        ```bash
        .venv\Scripts\activate
        ```
    *   **macOS/Linux:**
        ```bash
        source .venv/bin/activate
        ```

4.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

## Testing

We include a small test suite that exercises core chatbot commands (`/change`, `/save`, `/load`, `/clear`). Tests are designed to run offline using `pytest` and pytest fixtures such as `tmp_path` and `monkeypatch`.

Run the tests locally:

```powershell
python -m pytest -q
```

Notes:
- Tests mock network calls and don't perform real API requests. They also use `tmp_path` to avoid touching your local files.
- If you add new features, please add corresponding tests under the `tests/` folder.

5.  **Set up your OpenRouter API Key:**
    Create a `.env` file in the root directory of the project and add your OpenRouter API key:
    ```
    OPENROUTER_API_KEY="YOUR_OPENROUTER_API_KEY"
    ```

## Usage

Run the chatbot from your terminal:

```bash
python main.py
```

### Commands

The chatbot responds to special commands prefixed with a `/`:

*   `/change <model_name>`: Change the current AI model. For example: `/change meta-llama/llama-3.1-405b-instruct:free`. The chatbot will then ask if the new model is a reasoning model.
*   `/clear`: Clear the current conversation history.
*   `/save`: Save the current conversation to `history.json`. The chatbot will automatically generate a title for the conversation.
*   `/load`: Load a previously saved conversation from `history.json`.
*   `exit`: Type `exit` to end the chat session.

### Multi-line Input

To enter multi-line messages, end a line with a backslash `\`. Press Enter on an empty line to finish your input.

```
You: This is the first line of my message\
> This is the second line.\
>
(Multi-line mode: Press Enter on an empty line to finish)
```

## Example Interaction

```
================================================================================
AFC CHATBOT
================================================================================
You: Hello! How are you today?
**RESPONSE:**

I'm doing well, thank you for asking! How can I assist you today?
================================================================================
You: /change meta-llama/llama-3.1-405b-instruct:free
Is meta-llama/llama-3.1-405b-instruct:free a reasoning model?(yes/no): no
================================================================================
You: What is the capital of France?
**RESPONSE:**

The capital of France is Paris.
================================================================================
You: /save

Conversation saved as: Capital of France Query
```

## Contributing

Feel free to fork the repository, open issues, or submit pull requests.