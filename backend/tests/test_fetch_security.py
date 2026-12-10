from unittest.mock import patch
import socket
import pytest
from app.services.scraper import _validate_url, _resolve_public, UnsafeUrlError
from app.api.routes.predict import _preview


@pytest.mark.parametrize("url", ["http://user:pass@example.com", "http://example.com:8080", "http://example.com/\n"])
def test_invalid_url(url):
    with pytest.raises(UnsafeUrlError):
        _validate_url(url)


def test_mixed_dns_rejected():
    with patch("socket.getaddrinfo", return_value=[
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 80)),
        (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", 80)),
    ]):
        with pytest.raises(UnsafeUrlError):
            _resolve_public("example.com", 80)


def test_preview_fits_database():
    assert len(_preview("x" * 200)) == 160
