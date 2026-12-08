from unittest.mock import MagicMock, patch
import pytest
from app.services.scraper import _download, ExtractionError, MAX_BYTES


def response_mock(status=200, content_type="text/html", chunks=()):
    response = MagicMock()
    response.status = status
    response.headers.get_content_type.return_value = content_type
    response.getheader.return_value = "identity"
    response.read1.side_effect = list(chunks) + [b""]
    response.__enter__.return_value = response
    return response


@pytest.mark.parametrize("status,kind", [(302,"text/html"), (200,"application/pdf")])
def test_reject_response(status, kind):
    with patch("app.services.scraper._resolve_public", return_value="8.8.8.8"), patch("app.services.scraper.socket.create_connection"), patch("app.services.scraper.http.client.HTTPConnection") as conn:
        conn.return_value.getresponse.return_value = response_mock(status, kind)
        with pytest.raises(ExtractionError):
            _download("http://example.com")


def test_pinned_connection():
    with patch("app.services.scraper._resolve_public", return_value="8.8.8.8"), patch("app.services.scraper.socket.create_connection") as connect, patch("app.services.scraper.http.client.HTTPConnection") as conn:
        conn.return_value.getresponse.return_value = response_mock(chunks=[b"<p>article</p>"])
        assert _download("http://example.com") == b"<p>article</p>"
        assert connect.call_args.args[0] == ("8.8.8.8", 80)


def test_size_limit():
    with patch("app.services.scraper._resolve_public", return_value="8.8.8.8"), patch("app.services.scraper.socket.create_connection"), patch("app.services.scraper.http.client.HTTPConnection") as conn:
        conn.return_value.getresponse.return_value = response_mock(chunks=[b"x" * (MAX_BYTES + 1)])
        with pytest.raises(ExtractionError):
            _download("http://example.com")
