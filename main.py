import requests
import os
import json
from dotenv import load_dotenv
from colorama import Fore, Style, init
from rich.console import Console
from rich.markdown import Markdown
from rich.live import Live


# Module-level default headers (safe to import)
headers = {
    "Content-Type": "application/json",
    "HTTP-Referer": "https://github.com/AFG473319/afc-chatbot",
    "X-Title": "afc-chatbot"
}
api_key = os.getenv("OPENROUTER_API_KEY")
if api_key:
    headers["Authorization"] = f"Bearer {api_key}"


def handle_command(user_input, messages, model, reasoning, headers):
    """
    Handle slash commands. Returns (messages, model, reasoning).
    """
    user_input = user_input[1:].strip()

    if user_input.startswith('change'):
        parts = user_input.split(None, 1)
        if len(parts) > 1 and parts[1].strip():
            model = parts[1].strip()
            while True:
                is_reasoning = input(f"Is {model} a reasoning model?(yes/no): ").strip().lower()
                if is_reasoning in ('yes', 'y'):
                    reasoning = True
                    break
                elif is_reasoning in ('no', 'n'):
                    reasoning = False
                    break
                elif is_reasoning == 'exit':
                    exit(1)
                else:
                    print("Enter yes or no please.")
        else:
            print("Enter a model name please.")

    elif user_input == 'clear':
        messages = []

    elif user_input == 'save':
        if not messages:
            print("No conversation to save.")
        else:
            conversation_text = "\n".join(f"{m['role']}: {m['content']}" for m in messages)
            title_prompt = [
                {"role": "system", "content": "You are an assistant that creates titles for conversations. Given the conversation history, provide a concise, descriptive title in a maximum of six words."},
                {"role": "user", "content": f"Conversation:\n{conversation_text}\n\nPlease provide only the title, nothing else."}
            ]
            try:
                title_response = requests.post(
                    url="https://openrouter.ai/api/v1/chat/completions",
                    headers=headers,
                    json={
                        "model": model,
                        "messages": title_prompt,
                        "stream": False
                    },
                    timeout=15
                )
                if title_response.status_code == 200:
                    try:
                        result = title_response.json()
                        ai_title = result.get('choices', [{}])[0].get('message', {}).get('content', '').strip() or "Untitled Conversation"
                    except Exception:
                        ai_title = "Untitled Conversation"
                else:
                    print(f"Title generation failed: {title_response.status_code}")
                    ai_title = "Untitled Conversation"
            except requests.RequestException as e:
                print(f"Network error generating title: {e}")
                ai_title = "Untitled Conversation"

            chat = {"title": ai_title, "messages": messages}
            try:
                with open('history.json', 'w', encoding='utf-8') as file:
                    json.dump(chat, file, indent=4)
                print(f"\nConversation saved as: {ai_title}")
            except OSError as e:
                print(f"Failed to save conversation: {e}")

    elif user_input == 'load':
        try:
            with open('history.json', 'r', encoding='utf-8') as file:
                data = json.load(file)
                

                if isinstance(data, dict) and 'messages' in data:
                    messages = data['messages']
                    
            print("\n[System] Conversation history loaded successfully.")
        except FileNotFoundError:
            print("\n[Error] No history file found.")
        except json.JSONDecodeError:
            print("\n[Error] History file is corrupted.")
        except OSError as e:
            print(f"\n[Error] Failed to load history: {e}")

    return messages, model, reasoning


def run_chat():
    """Start the interactive chat loop. Separated into a function so importing
    this module in tests won't trigger interactive prompts."""
    init()
    load_dotenv()
    console = Console()
    messages = []
    api_key = os.getenv("OPENROUTER_API_KEY")

    if not api_key:
        print("ERROR: OPENROUTER_API_KEY environment variable is not set!")
        return 1

    # Using gpt-oss-120b free model with reasoning enabled as default
    model = "gpt-oss-120b:free"
    reasoning = True

    # Use module-level headers; Authorization (if any) is set at import time
    global headers

    print("="*80)
    print(Fore.YELLOW + "AFC CHATBOT" + Style.RESET_ALL)

    while True:
        user_input = input('='*80 + '\nYou: ')
        if user_input.lower() == "exit":
            break

        if user_input.startswith('/'):
            messages, model, reasoning = handle_command(user_input, messages, model, reasoning, headers)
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

        messages.append({
            "role": "user",
            "content": user_input
        })
        # Make a streaming request
        payload ={
                "model": model,
                "messages": messages,
                "stream": True  # Enable streaming
            }
        if reasoning:
            payload['reasoning'] = {'effort': "high"}
        response = requests.post(
            url="https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=payload,
            stream=True  # Enable streaming in requests
        )

        if response.status_code != 200:
            print(f"Error: Status Code {response.status_code}")
            print("Response:", response.text)
            exit(1)

        # Process streaming response - parse line by line
        reasoning_text = ""
        message_text = ""
        has_reasoning = False

        # Use Live for real-time markdown rendering
        with Live(console=console, refresh_per_second=10, auto_refresh=True) as live:
            for line in response.iter_lines():
                if line:
                    line = line.decode('utf-8')
                    if line.startswith('data: '):
                        data_str = line[6:]  # Remove 'data: ' prefix
                        if data_str.strip() == '[DONE]':
                            break

                        try:
                            chunk = json.loads(data_str)

                            if "choices" in chunk and len(chunk["choices"]) > 0:
                                delta = chunk["choices"][0].get("delta", {})
                                updated = False

                                # Check for reasoning (can appear alongside content)
                                if "reasoning" in delta and delta.get("reasoning"):
                                    reasoning_text += delta["reasoning"]
                                    has_reasoning = True
                                    updated = True

                                if "reasoning_content" in delta and delta.get("reasoning_content"):
                                    reasoning_text += delta["reasoning_content"]
                                    has_reasoning = True
                                    updated = True

                                # Check for content (can appear alongside reasoning)
                                if "content" in delta and delta.get("content"):
                                    message_text += delta["content"]
                                    updated = True

                                # Update display if we got any new content
                                if updated:
                                    if has_reasoning and message_text:
                                        # Show both reasoning and response when both exist
                                        display_text = f"**REASONING:**\n\n{reasoning_text}\n\n---\n\n**RESPONSE:**\n\n{message_text}"
                                    elif has_reasoning:
                                        # Only show reasoning if response hasn't started yet
                                        display_text = f"**REASONING:**\n\n{reasoning_text}"
                                    else:
                                        # Only show response (no reasoning)
                                        display_text = f"**RESPONSE:**\n\n{message_text}"
                                    live.update(Markdown(display_text))
                        except json.JSONDecodeError as e:
                            # Log the error for debugging but continue processing
                            continue

        # Add assistant's response to conversation history
        if message_text:
            messages.append({
                "role": "assistant",
                "content": message_text
            })


    if __name__ == "__main__":
        run_chat()