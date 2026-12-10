"""Fetch public HTML with pinned DNS destinations and bounded reads."""
import http.client
import ipaddress
import socket
import ssl
import time
from urllib.parse import urlsplit

from bs4 import BeautifulSoup
from newspaper import Article

from app.core.config import get_settings

MAX_BYTES = 2_000_000


class UnsafeUrlError(ValueError):
    pass


class ExtractionError(ValueError):
    pass


def _resolve_public(hostname, port):
    try:
        addresses = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise UnsafeUrlError("Could not resolve host") from exc
    if not addresses:
        raise UnsafeUrlError("No addresses found")
    for _, _, _, _, sockaddr in addresses:
        ip = ipaddress.ip_address(sockaddr[0])
        if not ip.is_global or ip.is_multicast or ip.is_reserved:
            raise UnsafeUrlError("Non-public destination")
    return addresses[0][4][0]


def _validate_url(url):
    try:
        parsed = urlsplit(url)
        port = parsed.port or (443 if parsed.scheme == "https" else 80)
        if (parsed.scheme not in {"http", "https"} or not parsed.hostname
                or parsed.username is not None or parsed.password is not None
                or port != (443 if parsed.scheme == "https" else 80)
                or any(ord(c) <= 32 or ord(c) == 127 for c in url)):
            raise UnsafeUrlError("Invalid or unsupported URL")
        _resolve_public(parsed.hostname, port)
    except ValueError as exc:
        raise UnsafeUrlError("Invalid or unsafe URL") from exc
    return url


def _download(url):
    parsed = urlsplit(_validate_url(url))
    port = 443 if parsed.scheme == "https" else 80
    ip = _resolve_public(parsed.hostname, port)
    timeout = get_settings().scrape_timeout_seconds
    deadline = time.monotonic() + timeout
    connection = http.client.HTTPConnection(parsed.hostname, port, timeout=timeout)
    try:
        # Connect only to the checked numeric address, retaining the original
        # hostname for TLS certificate validation and the HTTP Host header.
        connection.sock = socket.create_connection((ip, port), timeout=timeout)
        if parsed.scheme == "https":
            connection.sock = ssl.create_default_context().wrap_socket(
                connection.sock, server_hostname=parsed.hostname)
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query
        connection.request("GET", path, headers={
            "User-Agent": "FactForge/2.0", "Accept": "text/html,application/xhtml+xml",
            "Accept-Encoding": "identity", "Connection": "close",
        })
        response = connection.getresponse()
        with response:
            if response.status != 200:
                raise ExtractionError("Target did not return HTTP 200; redirects are rejected")
            if response.headers.get_content_type() not in {"text/html", "application/xhtml+xml"}:
                raise ExtractionError("Unsupported content type")
            if response.getheader("Content-Encoding", "identity").lower() != "identity":
                raise ExtractionError("Unsupported content encoding")
            content = bytearray()
            while True:
                if time.monotonic() >= deadline:
                    raise ExtractionError("Download deadline exceeded")
                chunk = response.read1(min(65536, MAX_BYTES + 1 - len(content)))
                if not chunk:
                    break
                content.extend(chunk)
                if len(content) > MAX_BYTES:
                    raise ExtractionError("Article exceeds size limit")
            return bytes(content)
    except (OSError, http.client.HTTPException, UnicodeError, ValueError) as exc:
        if isinstance(exc, ExtractionError):
            raise
        raise ExtractionError("Article download failed") from exc
    finally:
        connection.close()


def _extract_html(content):
    soup = BeautifulSoup(content, "html.parser")
    # Newspaper is supplied local HTML only; no download() call.
    try:
        article = Article("")
        article.set_html(str(soup))
        article.parse()
        if article.text.strip():
            return article.text.strip()
    except Exception:
        pass
    for element in soup(["script", "style", "nav", "footer", "header", "aside"]):
        element.decompose()
    text = " ".join(p.get_text(" ", strip=True) for p in soup.find_all("p")
                    if len(p.get_text(" ", strip=True)) > 20)
    if not text:
        raise ExtractionError("No extractable article text found")
    return text


def extract_text_from_url(url):
    return _extract_html(_download(url))
