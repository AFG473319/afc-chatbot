import importlib
import json
import types
import requests
import builtins
import pytest


def reload_main(monkeypatch):
    """Reload the main module with a dummy API key to avoid early exit."""
    monkeypatch.setenv("OPENROUTER_API_KEY", "dummy")
    import main
    return importlib.reload(main)


def test_change_command_sets_reasoning_yes(monkeypatch):
    main = reload_main(monkeypatch)
    inputs = iter(["yes"])
    monkeypatch.setattr('builtins.input', lambda prompt="": next(inputs))
    messages, model, reasoning = main.handle_command('/change new-model', [], 'old-model', False, main.headers)
    assert model == 'new-model'
    assert reasoning is True


def test_clear_command(monkeypatch):
    main = reload_main(monkeypatch)
    messages, model, reasoning = main.handle_command('/clear', [{'role': 'user', 'content': 'hi'}], 'm', False, main.headers)
    assert messages == []


def test_save_creates_history_file(monkeypatch, tmp_path):
    main = reload_main(monkeypatch)
    messages = [{'role': 'user', 'content': 'hello'}]

    class FakeResp:
        status_code = 200

        def json(self):
            return {'choices': [{'message': {'content': 'Short Title'}}]}

    # Patch main.requests to a simple namespace so we can control post and expose RequestException
    monkeypatch.setattr(main, 'requests', types.SimpleNamespace(post=lambda *a, **k: FakeResp(), RequestException=requests.RequestException))
    monkeypatch.chdir(tmp_path)

    main.handle_command('/save', messages, 'm', False, main.headers)

    p = tmp_path / 'history.json'
    assert p.exists()
    data = json.loads(p.read_text(encoding='utf-8'))
    assert data['title'] == 'Short Title'
    assert data['messages'] == messages


def test_save_no_messages_prints(monkeypatch, capsys, tmp_path):
    main = reload_main(monkeypatch)
    monkeypatch.chdir(tmp_path)
    main.handle_command('/save', [], 'm', False, main.headers)
    captured = capsys.readouterr()
    assert "No conversation to save." in captured.out


def test_load_file_not_found(monkeypatch, capsys, tmp_path):
    main = reload_main(monkeypatch)
    monkeypatch.chdir(tmp_path)
    messages = []
    messages_out, model, reasoning = main.handle_command('/load', messages, 'm', False, main.headers)
    captured = capsys.readouterr()
    assert "No history file found" in captured.out


def test_load_corrupted_json(monkeypatch, capsys, tmp_path):
    main = reload_main(monkeypatch)
    monkeypatch.chdir(tmp_path)
    (tmp_path / 'history.json').write_text("{ invalid json", encoding='utf-8')
    messages = []
    messages_out, model, reasoning = main.handle_command('/load', messages, 'm', False, main.headers)
    captured = capsys.readouterr()
    assert "History file is corrupted" in captured.out


def test_save_network_failure_uses_untitled(monkeypatch, tmp_path):
    main = reload_main(monkeypatch)
    messages = [{'role': 'user', 'content': 'hello'}]

    def fake_post(*a, **k):
        raise requests.RequestException("network error")

    monkeypatch.setattr(main, 'requests', types.SimpleNamespace(post=fake_post, RequestException=requests.RequestException))
    monkeypatch.chdir(tmp_path)

    main.handle_command('/save', messages, 'm', False, main.headers)
    data = json.loads((tmp_path / 'history.json').read_text(encoding='utf-8'))
    assert data['title'] == 'Untitled Conversation'
