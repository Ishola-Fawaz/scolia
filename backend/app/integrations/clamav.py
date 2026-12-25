"""Virus scanning with ClamAV's clamd, over its INSTREAM protocol.

clamd needs 2 to 3 GB of memory, more than Render's free plan has, so it's optional: set
CLAMAV_ADDRESS (host:port) once a scanner runs somewhere. Until then files get Scolia's own
checks only and are labelled "Not virus-scanned" (docs/adr/0005-resource-library.md).
clamd's StreamMaxLength must be at least UPLOAD_MAX_MB.
"""

import socket
import struct
from pathlib import Path

CHUNK = 64 * 1024


class ScannerUnavailable(Exception):  # noqa: N818
    """clamd couldn't be reached or answered with an error. The file waits and is retried."""


def scan(path: Path, address: str, timeout: float = 120) -> str | None:
    """The name of what clamd found in the file, or None when it's clean."""
    host, _, port = address.rpartition(":")
    try:
        with socket.create_connection((host, int(port)), timeout=timeout) as conn:
            conn.sendall(b"zINSTREAM\0")
            with path.open("rb") as source:
                while chunk := source.read(CHUNK):
                    conn.sendall(struct.pack(">I", len(chunk)) + chunk)
            conn.sendall(struct.pack(">I", 0))
            reply = b""
            while not reply.endswith(b"\0"):
                part = conn.recv(4096)
                if not part:
                    break
                reply += part
    except (OSError, ValueError) as exc:
        raise ScannerUnavailable(type(exc).__name__) from exc
    text = reply.rstrip(b"\0").decode("utf-8", "replace").strip()
    if text.endswith("OK"):
        return None
    if text.endswith("FOUND"):
        return text.removeprefix("stream:").removesuffix("FOUND").strip() or "unknown"
    raise ScannerUnavailable(text[:100] or "no reply")
