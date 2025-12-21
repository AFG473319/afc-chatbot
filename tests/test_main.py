"""Unit tests for the chatbot CLI in main.py."""

import importlib
import json
import types
import requests


def reload_main(monkeypatch):
    """Reload the `main` module with a dummy API key to avoid early exit."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "dummy")
    # Import inside function so the monkeypatched env var is applied.
    # pylint: disable=import-outside-toplevel
    import main

    return importlib.reload(main)


def test_change_command_sets_reasoning_yes(monkeypatch):
    """`/change` command sets `model` and enables reasoning when answered yes."""
    main = reload_main(monkeypatch)
    inputs = iter(["yes"])
    monkeypatch.setattr(
        'builtins.input',
        lambda prompt="": next(inputs),
    )
    _, model, reasoning = main.handle_command(
        '/change new-model',
        [],
        'old-model',
        False,
        main.HEADERS,
    )
    assert model == 'new-model'
    assert reasoning is True


def test_clear_command(monkeypatch):
    """`/clear` resets the messages list."""
    main = reload_main(monkeypatch)
    messages, _, _ = main.handle_command(
        '/clear',
        [{'role': 'user', 'content': 'hi'}],
        'm',
        False,
        main.HEADERS,
    )
    assert messages == []


def test_save_creates_history_file(monkeypatch, tmp_path):
    """`/save` writes a history.json with generated title and messages."""
    main = reload_main(monkeypatch)
    messages = [{'role': 'user', 'content': 'hello'}]

    fake_resp = types.SimpleNamespace(
        status_code=200,
        json=lambda: {'choices': [{'message': {'content': 'Short Title'}}]},
    )

    # Patch main.requests to a simple namespace so we can control post and expose RequestException
    monkeypatch.setattr(
        main,
        'requests',
        types.SimpleNamespace(
            post=lambda *a, **k: fake_resp,
            RequestException=requests.RequestException,
        ),
    )
    monkeypatch.chdir(tmp_path)

    main.handle_command('/save', messages, 'm', False, main.HEADERS)

    p = tmp_path / 'history.json'
    assert p.exists()
    data = json.loads(p.read_text(encoding='utf-8'))
    assert data['title'] == 'Short Title'
    assert data['messages'] == messages


def test_save_no_messages_prints(monkeypatch, capsys, tmp_path):
    """Saving with no messages prints a helpful notice."""
    main = reload_main(monkeypatch)
    monkeypatch.chdir(tmp_path)
    main.handle_command('/save', [], 'm', False, main.HEADERS)
    captured = capsys.readouterr()
    assert "No conversation to save." in captured.out


def test_load_file_not_found(monkeypatch, capsys, tmp_path):
    """Loading when there is no history file prints an error."""
    main = reload_main(monkeypatch)
    monkeypatch.chdir(tmp_path)
    messages = []
    _, _, _ = main.handle_command('/load', messages, 'm', False, main.HEADERS)
    captured = capsys.readouterr()
    assert "No history file found" in captured.out


def test_load_corrupted_json(monkeypatch, capsys, tmp_path):
    """Loading a corrupted history file prints a corruption error."""
    main = reload_main(monkeypatch)
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'history.json').write_text("{ invalid json", encoding='utf-8')
    messages = []
    _, _, _ = main.handle_command('/load', messages, 'm', False, main.HEADERS)
    captured = capsys.readouterr()
    assert "History file is corrupted" in captured.out


def test_save_network_failure_uses_untitled(monkeypatch, tmp_path):
    """Network failures during title generation fallback to Untitled Conversation."""
    main = reload_main(monkeypatch)
    messages = [{'role': 'user', 'content': 'hello'}]

    def fake_post(*a, **k):
        raise requests.RequestException("network error")

    monkeypatch.setattr(
        main,
        'requests',
        types.SimpleNamespace(post=fake_post, RequestException=requests.RequestException),
    )
    monkeypatch.chdir(tmp_path)
    _, _, _ = main.handle_command('/save', messages, 'm', False, main.HEADERS)
    data = json.loads((tmp_path / 'history.json').read_text(encoding='utf-8'))
    assert data['title'] == 'Untitled Conversation'


def test_file_command_appends_file_content(monkeypatch, tmp_path):
    """`/file` appends file content to the conversation context."""
    main = reload_main(monkeypatch)
    # Create a temporary file with content
    file_path = tmp_path / 'ctx.txt'
    file_path.write_text('Hello from file', encoding='utf-8')

    monkeypatch.chdir(tmp_path)

    messages = []
    messages_out, _, _ = main.handle_command('/file ctx.txt', messages, 'm', False, main.HEADERS)

    assert len(messages_out) == 1
    last = messages_out[-1]
    assert last['role'] == 'user'
    assert "Context from file 'ctx.txt':" in last['content']
    assert 'Hello from file' in last['content']


def test_new_command_clears_messages(monkeypatch):
    """`/new` clears messages when user chooses 'n' (no save)."""
    main = reload_main(monkeypatch)
    inputs = iter(["n"])
    monkeypatch.setattr('builtins.input', lambda prompt="": next(inputs))

    messages_in = [{'role': 'user', 'content': 'hello'}]
    messages_out, _, _ = main.handle_command('/new', messages_in, 'm', False, main.HEADERS)

    assert messages_out == []


def test_new_command_saves_then_clears(monkeypatch, tmp_path):
    """`/new` saves conversation when user chooses 'y' (yes)."""
    main = reload_main(monkeypatch)
    messages = [{'role': 'user', 'content': 'hello'}]

    fake_resp = types.SimpleNamespace(
        status_code=200,
        json=lambda: {'choices': [{'message': {'content': 'New Conversation'}}]},
    )

    monkeypatch.setattr(
        main,
        'requests',
        types.SimpleNamespace(
            post=lambda *a, **k: fake_resp,
            RequestException=requests.RequestException,
        ),
    )

    inputs = iter(["yes"])
    monkeypatch.setattr('builtins.input', lambda prompt="": next(inputs))
    monkeypatch.chdir(tmp_path)

    messages_out, _, _ = main.handle_command('/new', messages, 'm', False, main.HEADERS)

    assert messages_out == []
    p = tmp_path / 'history.json'
    assert p.exists()
    data = json.loads(p.read_text(encoding='utf-8'))
    assert data['title'] == 'New Conversation'


def test_new_command_cancel(monkeypatch):
    """`/new` with 'cancel' keeps original messages."""
    main = reload_main(monkeypatch)
    inputs = iter(["cancel"])
    monkeypatch.setattr('builtins.input', lambda prompt="": next(inputs))

    messages_in = [{'role': 'user', 'content': 'hello'}]
    messages_out, _, _ = main.handle_command('/new', messages_in, 'm', False, main.HEADERS)

    assert messages_out == messages_in


def test_unknown_command_returns_unchanged_state(monkeypatch):
    """Unknown commands return the state unchanged."""
    main = reload_main(monkeypatch)

    messages = [{'role': 'user', 'content': 'test'}]
    model = 'test-model'
    reasoning = True

    messages_out, model_out, reasoning_out = main.handle_command(
        '/unknown-command',
        messages,
        model,
        reasoning,
        main.HEADERS,
    )

    assert messages_out == messages
    assert model_out == model
    assert reasoning_out == reasoning
