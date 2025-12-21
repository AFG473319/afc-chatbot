"""A minimal chatbot CLI using OpenRouter for demo purposes.

This module provides `run_chat()` and `handle_command()` for interactive
use. Authorization headers are configured at runtime from the environment.
"""

import os
import sys
import json

import requests
from dotenv import load_dotenv
from colorama import Fore, Style, init
from rich.console import Console
from rich.markdown import Markdown
from rich.live import Live


# Module-level default headers (safe to import)
HEADERS = {
    "Content-Type": "application/json",
    "HTTP-Referer": "https://github.com/AFG473319/afc-chatbot",
    "X-Title": "afc-chatbot",
}


def handle_command(user_input: str, messages: list, model: str, reasoning: bool, hdrs: dict, counts: dict):
    """Handle slash commands. Returns (messages, model, reasoning)."""
    user_input = user_input[1:].strip()

    if user_input.startswith('change'):
        return _handle_change(user_input, messages, model, reasoning, counts)
    if user_input == 'clear':
        return _handle_clear(messages, model, reasoning, counts)
    if user_input == 'save':
        return _handle_save(messages, model, reasoning, hdrs, counts)
    if user_input == 'load':
        return _handle_load(messages, model, reasoning, counts)
    if user_input.startswith('file'):
        return _handle_file(user_input, messages, model, reasoning, counts)
    if user_input == 'new':
        return new(messages, model, reasoning, counts)
    if user_input == 'summarize':
        print(f"\n{Fore.CYAN}Conversation Summary:{Style.RESET_ALL}\n")
        return _summarize_conversation(model, messages, reasoning, counts)
    return messages, model, reasoning, counts


def _handle_change(user_input: str, messages: list, model: str, reasoning: bool, counts: dict):
    """Handle the `/change` command and prompt for reasoning status."""
    parts = user_input.split(None, 1)
    if len(parts) > 1 and parts[1].strip():
        model = parts[1].strip()
        while True:
            answer = input(f"Is {model} a reasoning model?(yes/no): ").strip().lower()
            if answer in ('yes', 'y'):
                reasoning = True
                break
            if answer in ('no', 'n'):
                reasoning = False
                break
            if answer == 'exit':
                sys.exit(1)
            print("Enter yes or no please.")
    else:
        print("Enter a model name please.")

    return messages, model, reasoning, counts


def _handle_clear(_messages: list, model: str, reasoning: bool, counts: dict):
    """Handle the `/clear` command."""
    return [], model, reasoning, counts


def _make_payload(model: str, messages: list, reasoning: bool) -> dict:
    """Build the request payload for the chat completion endpoint."""
    payload = {
        "model": model,
        "messages": messages,
        "stream": True,
    }
    if reasoning:
        payload["reasoning"] = {"effort": "high"}
    return payload


def _send_stream_request(payload: dict, headers: dict, timeout: int = 60):
    """Send a streaming POST request and return the response object."""
    return requests.post(
        url="https://openrouter.ai/api/v1/chat/completions",
        headers=headers,
        json=payload,
        stream=True,
        timeout=timeout,
    )


def _process_stream_response(response, console: Console) -> str:
    """Process a streaming `requests` response and render with `rich`.

    Returns the assembled assistant message text.
    """
    reasoning_text = ""
    message_text = ""
    has_reasoning = False

    with Live(console=console, refresh_per_second=10, auto_refresh=True) as live:
        for line in response.iter_lines():
            if not line:
                continue
            line = line.decode("utf-8")
            if not line.startswith("data: "):
                continue
            data_str = line[6:]
            if data_str.strip() == "[DONE]":
                break

            try:
                chunk = json.loads(data_str)
            except json.JSONDecodeError:
                continue

            if "choices" in chunk and len(chunk["choices"]) > 0:
                delta = chunk["choices"][0].get("delta", {})
                updated = False

                # Combine reasoning pieces if present
                reasoning_piece = delta.get("reasoning") or delta.get("reasoning_content")
                if reasoning_piece:
                    reasoning_text += reasoning_piece
                    has_reasoning = True
                    updated = True

                content_piece = delta.get("content")
                if content_piece:
                    message_text += content_piece
                    updated = True

                if updated:
                    if has_reasoning and message_text:
                        display_text = (
                            "**REASONING:**\n\n"
                            f"{reasoning_text}\n\n---\n\n"
                            "**RESPONSE:**\n\n"
                            f"{message_text}"
                        )
                    elif has_reasoning:
                        display_text = "**REASONING:**\n\n" + f"{reasoning_text}"
                    else:
                        display_text = "**RESPONSE:**\n\n" + f"{message_text}"
                    live.update(Markdown(display_text))

    return message_text


def _handle_save(messages: list, model: str, reasoning: bool, hdrs: dict, counts: dict):
    """Handle the `/save` command: generate a title and write history.json."""
    if not messages:
        print("No conversation to save.")
        return messages, model, reasoning, counts

    conversation_lines = [f"{m['role']}: {m['content']}" for m in messages]
    conversation_text = "\n".join(conversation_lines)
    ai_title = _generate_title(conversation_text, model, hdrs)

    chat = {"title": ai_title, "messages": messages, 'counts': counts}
    try:
        with open('history.json', 'w', encoding='utf-8') as fh:
            json.dump(chat, fh, indent=4)
        print(f"\nConversation saved as: {ai_title}")
    except OSError as err:
        print(f"Failed to save conversation: {err}")

    return messages, model, reasoning, counts


def _handle_load(messages: list, model: str, reasoning: bool, counts: dict):
    """Handle the `/load` command: load history.json if present."""
    count = 1
    try:
        with open('history.json', 'r', encoding='utf-8') as fh:
            data = json.load(fh)
        if isinstance(data, dict) and 'messages' in data:
            messages = data.get('messages', [])
        elif isinstance(data, list):
            for history in data:
                print(f"\nConversation {count}: {history['title']}\n")
                count += 1
            _to_load = input("Which conversation to load from?")
            if _to_load.isdigit() and 1 <= int(_to_load) < count:
                selected = data[int(_to_load) - 1]
                messages = selected.get('messages', [])
                counts = selected.get('counts', {'input_count': 0, 'output_count': 0})
        print("\n[System] Conversation history loaded successfully.")
    except FileNotFoundError:
        print("\n[Error] No history file found.")
    except json.JSONDecodeError:
        print("\n[Error] History file is corrupted.")
    except OSError as err:
        print(f"\n[Error] Failed to load history: {err}")

    return messages, model, reasoning, counts


def _handle_file(user_input: str, messages: list, model: str, reasoning: bool, counts: dict):
    """Handle the `/file <path>` command and append file contents to messages."""
    parts = user_input.split(None, 1)
    if len(parts) > 1:
        filepath = parts[1].strip()
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r', encoding='utf-8') as fh:
                    content = fh.read()
                messages.append(
                    {
                        "role": "user",
                        "content": f"Context from file '{filepath}':\n\n```\n{content}\n```",
                    }
                )
                print(f"{Fore.GREEN}Added {filepath}{Style.RESET_ALL}")
            except OSError as err:
                print(f"{Fore.RED}Could not read {filepath}: {err}{Style.RESET_ALL}")
        else:
            print(f"{Fore.RED}File not found: {filepath}{Style.RESET_ALL}")
    else:
        print(f"{Fore.YELLOW}Usage: /file <path_to_file>{Style.RESET_ALL}")

    return messages, model, reasoning, counts


def _summarize_conversation(model: str, messages: list, reasoning: bool, counts: dict):
    """Create a summarized text representation of the conversation."""
    summary_messages = messages.copy()
    summary_messages.append({
        "role": "user",
        "content": (
            "You are an assistant that summarizes conversations. "
            "Provide a concise summary highlighting key points discussed."
        )
    })
    payload = _make_payload(model, summary_messages, reasoning)
    response = _send_stream_request(
        payload=payload,
        headers=HEADERS,
    )
    _process_stream_response(response, Console())
    return messages, model, reasoning, counts


def new(messages: list, model: str, reasoning: bool, counts: dict) -> list:
    """Clear the conversation and start a new one"""
    should_save = input(
        Fore.RED + "Would you like to save the conversation first? (y/n/cancel)" + Style.RESET_ALL
    )
    while True:
        if should_save.lower().strip() in ('y', 'yes'):
            _handle_save(messages, model, reasoning, HEADERS, counts)
            print(Fore.GREEN + "Conversation saved." + Style.RESET_ALL)
            return [], model, reasoning, counts
        if should_save.lower().strip() in ('cancel', 'c'):
            print(Fore.YELLOW + "Operation cancelled." + Style.RESET_ALL)
            return messages, model, reasoning, counts
        if should_save.lower().strip() in ('n', 'no'):
            return [], model, reasoning, counts
        print("Please enter 'y', 'n', or 'cancel'.")


def _generate_title(conversation_text: str, model: str, hdrs: dict) -> str:
    """Generate a short title for the conversation using the API.

    This helper centralizes network handling and returns a safe title
    even on failures.
    """
    title_prompt = [
        {
            "role": "system",
            "content": (
                "You are an assistant that creates titles for conversations. "
                "Given the conversation history, provide a concise, "
                "descriptive title in a maximum of six words."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Conversation:\n{conversation_text}\n\n"
                "Please provide only the title, nothing else."
            ),
        },
    ]

    try:
        title_response = requests.post(
            url="https://openrouter.ai/api/v1/chat/completions",
            headers=hdrs,
            json={"model": model, "messages": title_prompt, "stream": False},
            timeout=15,
        )
    except requests.RequestException:
        return "Untitled Conversation"

    if title_response.status_code != 200:
        return "Untitled Conversation"

    try:
        result = title_response.json()
        return (
            result.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
            .strip() or "Untitled Conversation"
        )
    except (ValueError, KeyError, TypeError):
        return "Untitled Conversation"


def run_chat():
    """Start the interactive chat loop. Separated into a function so importing
    this module in tests won't trigger interactive prompts."""
    init()
    console = Console()
    messages = []
    load_dotenv()
    counts = {"input_count": 0, "output_count": 0}
    api_key = os.getenv("OPENROUTER_API_KEY")
    if api_key:
        HEADERS["Authorization"] = f"Bearer {api_key}"

    if not api_key:
        print("ERROR: OPENROUTER_API_KEY environment variable is not set!")
        return

    # Using gpt-oss-120b free model with reasoning enabled as default
    model = "gpt-oss-120b:free"
    reasoning = True

    # Use module-level headers; Authorization (if any) is set at runtime

    print("="*80)
    print(f"{Fore.YELLOW}AFC CHATBOT{Style.RESET_ALL}")

    while True:
        user_input = input('='*80 + '\nYou: ')
        if user_input.lower() == "exit":
            break

        if user_input.startswith('/'):
            messages, model, reasoning, counts = handle_command(
                user_input,
                messages,
                model,
                reasoning,
                HEADERS,
                counts
            )
            continue

        # Support multi-line input: type additional lines, press Enter on an empty line to finish
        if user_input.endswith("\\"):
            user_input = user_input[:-1].strip()
            lines = [user_input]
            print("(Multi-line mode: Press Enter on an empty line to finish)")
            while True:
                next_line = input("> ")
                if next_line.strip() == "":
                    break
                lines.append(next_line)
            user_input = "\n".join(lines).strip()
        if not user_input:  # Skip empty inputs
            continue
        counts["input_count"] += 1
        messages.append({
            "role": "user",
            "content": user_input
        })
        # Make a streaming request and process it via helpers
        payload = _make_payload(model, messages, reasoning)
        response = _send_stream_request(payload, HEADERS, timeout=60)

        if response.status_code != 200:
            print(f"Error: Status Code {response.status_code}")
            print("Response:", response.text)
            sys.exit(1)

        message_text = _process_stream_response(response, console)

        if message_text:
            counts["output_count"] += 1
            messages.append({"role": "assistant", "content": message_text})


if __name__ == "__main__":
    run_chat()
