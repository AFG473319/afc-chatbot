"""Unit tests for the chatbot CLI in main.py."""

import importlib
import json
import types
import requests

# Helper to create a dummy counts dict
def get_counts():
    return {"input_count": 0, "output_count": 0}

def reload_main(monkeypatch):
    """Reload the `main` module with a dummy API key to avoid early exit."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "dummy")
    # pylint: disable=import-outside-toplevel
    import main
    return importlib.reload(main)

def test_change_command_sets_reasoning_yes(monkeypatch):
    """`/change` command sets `model` and enables reasoning when answered yes."""
    main = reload_main(monkeypatch)
    inputs = iter(["yes"])
    monkeypatch.setattr('builtins.input', lambda prompt="": next(inputs))
    
    _, model, reasoning, _ = main.handle_command(
        '/change new-model', [], 'old-model', False, main.HEADERS, get_counts()
    )
    assert model == 'new-model'
    assert reasoning is True

def test_change_command_sets_reasoning_no(monkeypatch):
    """`/change` command sets reasoning to False when answered no."""
    main = reload_main(monkeypatch)
    inputs = iter(["no"])
    monkeypatch.setattr('builtins.input', lambda prompt="": next(inputs))
    
    _, model, reasoning, _ = main.handle_command(
        '/change other-model', [], 'old-model', True, main.HEADERS, get_counts()
    )
    assert model == 'other-model'
    assert reasoning is False

def test_clear_command(monkeypatch):
    """`/clear` resets the messages list."""
    main = reload_main(monkeypatch)
    messages, _, _, _ = main.handle_command(
        '/clear', [{'role': 'user', 'content': 'hi'}], 'm', False, main.HEADERS, get_counts()
    )
    assert messages == []

def test_save_creates_history_file(monkeypatch, tmp_path):
    """`/save` writes a history.json with generated title and messages."""
    main = reload_main(monkeypatch)
    messages = [{'role': 'user', 'content': 'hello'}]
    counts = {"input_count": 10, "output_count": 20}

    # Mock successful title generation
    fake_resp = types.SimpleNamespace(
        status_code=200,
        json=lambda: {'choices': [{'message': {'content': 'Short Title'}}]},
    )
    
    monkeypatch.setattr(
        main, 'requests',
        types.SimpleNamespace(
            post=lambda *a, **k: fake_resp,
            RequestException=requests.RequestException,
        ),
    )
    monkeypatch.chdir(tmp_path)

    main.handle_command('/save', messages, 'm', False, main.HEADERS, counts)

    p = tmp_path / 'history.json'
    assert p.exists()
    data = json.loads(p.read_text(encoding='utf-8'))
    assert data['title'] == 'Short Title'
    assert data['messages'] == messages
    assert data['counts'] == counts

def test_save_no_messages_prints(monkeypatch, capsys, tmp_path):
    """Saving with no messages prints a helpful notice."""
    main = reload_main(monkeypatch)
    monkeypatch.chdir(tmp_path)
    main.handle_command('/save', [], 'm', False, main.HEADERS, get_counts())
    captured = capsys.readouterr()
    assert "No conversation to save." in captured.out

def test_load_file_not_found(monkeypatch, capsys, tmp_path):
    """Loading when there is no history file prints an error."""
    main = reload_main(monkeypatch)
    monkeypatch.chdir(tmp_path)
    _, _, _, _ = main.handle_command('/load', [], 'm', False, main.HEADERS, get_counts())
    captured = capsys.readouterr()
    assert "No history file found" in captured.out

def test_load_corrupted_json(monkeypatch, capsys, tmp_path):
    """Loading a corrupted history file prints a corruption error."""
    main = reload_main(monkeypatch)
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'history.json').write_text("{ invalid json", encoding='utf-8')
    _, _, _, _ = main.handle_command('/load', [], 'm', False, main.HEADERS, get_counts())
    captured = capsys.readouterr()
    assert "History file is corrupted" in captured.out

def test_save_network_failure_uses_untitled(monkeypatch, tmp_path):
    """Network failures during title generation fallback to Untitled Conversation."""
    main = reload_main(monkeypatch)
    messages = [{'role': 'user', 'content': 'hello'}]

    def fake_post(*a, **k):
        raise requests.RequestException("network error")

    monkeypatch.setattr(
        main, 'requests',
        types.SimpleNamespace(post=fake_post, RequestException=requests.RequestException),
    )
    monkeypatch.chdir(tmp_path)
    _, _, _, _ = main.handle_command('/save', messages, 'm', False, main.HEADERS, get_counts())
    
    data = json.loads((tmp_path / 'history.json').read_text(encoding='utf-8'))
    assert data['title'] == 'Untitled Conversation'

def test_file_command_appends_file_content(monkeypatch, tmp_path):
    """`/file` appends file content to the conversation context."""
    main = reload_main(monkeypatch)
    file_path = tmp_path / 'ctx.txt'
    file_path.write_text('Hello from file', encoding='utf-8')
    monkeypatch.chdir(tmp_path)

    messages_out, _, _, _ = main.handle_command(
        '/file ctx.txt', [], 'm', False, main.HEADERS, get_counts()
    )

    assert len(messages_out) == 1
    last = messages_out[-1]
    assert "Context from file 'ctx.txt':" in last['content']
    assert 'Hello from file' in last['content']

def test_new_command_clears_messages_no_save(monkeypatch):
    """`/new` clears messages when user chooses 'n' (no save)."""
    main = reload_main(monkeypatch)
    inputs = iter(["n"])
    monkeypatch.setattr('builtins.input', lambda prompt="": next(inputs))

    messages_in = [{'role': 'user', 'content': 'hello'}]
    messages_out, _, _, _ = main.handle_command(
        '/new', messages_in, 'm', False, main.HEADERS, get_counts()
    )
    assert messages_out == []

def test_new_command_saves_then_clears(monkeypatch, tmp_path):
    """`/new` saves conversation when user chooses 'y' (yes)."""
    main = reload_main(monkeypatch)
    messages = [{'role': 'user', 'content': 'hello'}]

    # Mock API for title generation
    fake_resp = types.SimpleNamespace(
        status_code=200,
        json=lambda: {'choices': [{'message': {'content': 'New Conversation'}}]},
    )
    monkeypatch.setattr(
        main, 'requests',
        types.SimpleNamespace(
            post=lambda *a, **k: fake_resp,
            RequestException=requests.RequestException,
        ),
    )

    inputs = iter(["yes"])
    monkeypatch.setattr('builtins.input', lambda prompt="": next(inputs))
    monkeypatch.chdir(tmp_path)

    messages_out, _, _, _ = main.handle_command(
        '/new', messages, 'm', False, main.HEADERS, get_counts()
    )

    assert messages_out == []
    p = tmp_path / 'history.json'
    assert p.exists()
    assert "New Conversation" in p.read_text(encoding='utf-8')

def test_summarize_command(monkeypatch, capsys):
    """`/summarize` triggers a streaming request using the summarize prompt."""
    main = reload_main(monkeypatch)
    messages = [{'role': 'user', 'content': 'long story'}]
    
    # Mock _send_stream_request to avoid actual network call
    # We return a dummy response object that has iter_lines
    class DummyResponse:
        status_code = 200
        def iter_lines(self):
            yield b'data: {"choices": [{"delta": {"content": "Summary"}}]}'
            yield b'data: [DONE]'

    monkeypatch.setattr(main, '_send_stream_request', lambda *a, **k: DummyResponse())
    
    main.handle_command('/summarize', messages, 'm', False, main.HEADERS, get_counts())
    
    captured = capsys.readouterr()
    assert "Conversation Summary:" in captured.out

def test_unknown_command_returns_unchanged_state(monkeypatch):
    """Unknown commands return the state unchanged."""
    main = reload_main(monkeypatch)
    messages = [{'role': 'user', 'content': 'test'}]
    
    m_out, mod_out, r_out, c_out = main.handle_command(
        '/unknown', messages, 'test-model', True, main.HEADERS, get_counts()
    )

    assert m_out == messages
    assert mod_out == 'test-model'
    assert r_out is True
    assert c_out == get_counts()