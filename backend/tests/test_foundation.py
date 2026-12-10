import socket
from unittest.mock import patch

import pytest
from app.services.scraper import UnsafeUrlError, _validate_url
from app.schemas.prediction import TextRequest
from pydantic import ValidationError


@pytest.mark.parametrize("url", ["file:///etc/passwd", "http://127.0.0.1", "http://[::1]"])
def test_reject_unsafe_url(url):
    with pytest.raises(UnsafeUrlError):
        _validate_url(url)


def test_reject_private_dns():
    with patch("socket.getaddrinfo", return_value=[
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.1", 0))
    ]):
        with pytest.raises(UnsafeUrlError):
            _validate_url("https://example.com")


def test_short_text_rejected():
    with pytest.raises(ValidationError):
        TextRequest(text="short")
