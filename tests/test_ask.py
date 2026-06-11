import sys
import pytest
from unittest.mock import patch, MagicMock

from src import ask


class StubProvider:
    def answer(self, question):
        return f"Answer to: {question}", ["https://example.com/101"]


def test_ask_prints_answer(capsys, monkeypatch):
    monkeypatch.setattr("src.ask.get_provider", lambda: StubProvider())
    ask.ask("How do I add a YouTube video?")
    captured = capsys.readouterr()
    assert "Answer to: How do I add a YouTube video?" in captured.out
    assert "https://example.com/101" in captured.out


def test_ask_prints_headers(capsys, monkeypatch):
    monkeypatch.setattr("src.ask.get_provider", lambda: StubProvider())
    ask.ask("test question")
    captured = capsys.readouterr()
    assert "OptiBot answer" in captured.out
    assert "Cited Article URLs" in captured.out
