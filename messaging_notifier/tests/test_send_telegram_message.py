"""Tests for the send_telegram_message helper."""

from typing import Any, Dict
from unittest.mock import MagicMock, patch

import pytest

from messaging_notifier.notifier import send_telegram_message


@patch("messaging_notifier.notifier.requests.post")
def test_send_telegram_message_success(mock_post: MagicMock) -> None:
    response_data: Dict[str, Any] = {"ok": True, "result": {"message_id": 123}}
    response = MagicMock()
    response.status_code = 200
    response.json.return_value = response_data
    response.text = "OK"
    mock_post.return_value = response

    result = send_telegram_message("hello", "TOKEN", "CHAT_ID")

    mock_post.assert_called_once()
    called_url, = mock_post.call_args[0]
    called_kwargs = mock_post.call_args[1]
    assert called_url == "https://api.telegram.org/botTOKEN/sendMessage"
    assert called_kwargs["json"] == {"chat_id": "CHAT_ID", "text": "hello"}
    assert "timeout" in called_kwargs
    assert result == response_data


@patch("messaging_notifier.notifier.requests.post")
def test_send_telegram_message_non_200_raises(mock_post: MagicMock) -> None:
    response = MagicMock()
    response.status_code = 500
    response.text = "Internal Server Error"
    mock_post.return_value = response

    with pytest.raises(RuntimeError) as excinfo:
        send_telegram_message("hello", "TOKEN", "CHAT_ID")

    assert "failed with status 500" in str(excinfo.value)


@patch("messaging_notifier.notifier.requests.post")
def test_send_telegram_message_ok_false_raises(mock_post: MagicMock) -> None:
    response = MagicMock()
    response.status_code = 200
    response.json.return_value = {"ok": False, "description": "Unauthorized"}
    response.text = "Unauthorized"
    mock_post.return_value = response

    with pytest.raises(RuntimeError) as excinfo:
        send_telegram_message("hello", "BAD_TOKEN", "CHAT_ID")

    assert "Telegram API responded with error: Unauthorized" in str(excinfo.value)


@patch("messaging_notifier.notifier.requests.post")
def test_send_telegram_message_network_error_raises(mock_post: MagicMock) -> None:
    from requests import RequestException

    mock_post.side_effect = RequestException("network down")

    with pytest.raises(RuntimeError) as excinfo:
        send_telegram_message("hello", "TOKEN", "CHAT_ID")

    assert "Error communicating with Telegram API" in str(excinfo.value)
