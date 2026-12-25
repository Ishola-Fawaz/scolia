"""Where uploaded files live: a private bucket on any S3-compatible service (Backblaze B2,
Cloudflare R2, Amazon S3, MinIO), or a folder in development and tests.

Nothing is public. The API hands out download links that expire after five minutes, signed
with AWS Signature Version 4, which every S3-compatible service accepts. Requests use the
standard library, so there's no SDK to install (docs/adr/0005-resource-library.md).
"""

import hashlib
import hmac
import re
import shutil
import urllib.error
import urllib.request
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Protocol
from urllib.parse import quote, urlsplit

from app.core.config import get_settings

LINK_SECONDS = 300
_KEY = re.compile(r"files/[0-9a-f]{32}")


class StorageError(Exception):
    """The storage service failed or couldn't be reached. Worth trying again later."""


class Storage(Protocol):
    def put(self, key: str, source: Path, content_type: str) -> None: ...

    def fetch(self, key: str, target: Path, max_bytes: int) -> None: ...

    def delete(self, key: str) -> None: ...

    def link(self, key: str, *, filename: str, content_type: str, inline: bool) -> str | None:
        """A short-lived URL for the browser, or None when the API serves the file itself."""
        ...


def _checked(key: str) -> str:
    if not _KEY.fullmatch(key):  # keys are made by the API, never from what someone typed
        raise ValueError(f"Not a storage key: {key!r}")
    return key


def disposition(filename: str, inline: bool) -> str:
    """Content-Disposition with a plain fallback name and the real one in UTF-8."""
    fallback = re.sub(r"[^A-Za-z0-9._-]+", "_", filename).strip("_.")
    if "." not in fallback.rstrip("."):  # nothing left of the name, or only its extension
        fallback = "file" + (f".{fallback}" if fallback else "")
    kind = "inline" if inline else "attachment"
    return f"{kind}; filename=\"{fallback}\"; filename*=UTF-8''{quote(filename, safe='')}"


class LocalStorage:
    """A folder on disk, for development and tests. Render's disk is wiped on every deploy,
    so staging and production refuse this."""

    def __init__(self, root: str) -> None:
        self.root = Path(root).resolve()

    def path(self, key: str) -> Path:
        return self.root / _checked(key)

    def put(self, key: str, source: Path, content_type: str) -> None:
        target = self.path(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)

    def fetch(self, key: str, target: Path, max_bytes: int) -> None:
        source = self.path(key)
        if not source.is_file():
            raise StorageError("missing")
        if source.stat().st_size > max_bytes:
            raise StorageError("too big")
        shutil.copyfile(source, target)

    def delete(self, key: str) -> None:
        self.path(key).unlink(missing_ok=True)

    def link(self, key: str, *, filename: str, content_type: str, inline: bool) -> str | None:
        return None


def _encode(value: str) -> str:
    return quote(value, safe="-_.~")


def _hmac(key: bytes, message: str) -> bytes:
    return hmac.new(key, message.encode(), hashlib.sha256).digest()


def sign(
    *,
    method: str,
    host: str,
    path: str,
    region: str,
    access_key: str,
    secret_key: str,
    now: datetime,
    expires: int,
    query: dict[str, str] | None = None,
) -> str:
    """The query string of a presigned request (AWS Signature Version 4), signature included."""
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    scope = f"{stamp[:8]}/{region}/s3/aws4_request"
    params = {
        "X-Amz-Algorithm": "AWS4-HMAC-SHA256",
        "X-Amz-Credential": f"{access_key}/{scope}",
        "X-Amz-Date": stamp,
        "X-Amz-Expires": str(expires),
        "X-Amz-SignedHeaders": "host",
        **(query or {}),
    }
    canonical_query = "&".join(
        f"{_encode(k)}={_encode(v)}" for k, v in sorted(params.items(), key=lambda kv: kv[0])
    )
    canonical = "\n".join(
        [method, path, canonical_query, f"host:{host}", "", "host", "UNSIGNED-PAYLOAD"]
    )
    to_sign = "\n".join(
        ["AWS4-HMAC-SHA256", stamp, scope, hashlib.sha256(canonical.encode()).hexdigest()]
    )
    key = _hmac(("AWS4" + secret_key).encode(), stamp[:8])
    for part in (region, "s3", "aws4_request"):
        key = _hmac(key, part)
    signature = hmac.new(key, to_sign.encode(), hashlib.sha256).hexdigest()
    return f"{canonical_query}&X-Amz-Signature={signature}"


class S3Storage:
    """A private bucket, addressed path-style (https://endpoint/bucket/key)."""

    def __init__(
        self, endpoint: str, region: str, bucket: str, access_key: str, secret_key: str
    ) -> None:
        parts = urlsplit(endpoint.rstrip("/"))
        self.scheme, self.host, self.base = parts.scheme, parts.netloc, parts.path
        self.region, self.bucket = region, bucket
        self.access_key, self.secret_key = access_key, secret_key

    def url(
        self, method: str, key: str, *, expires: int = LINK_SECONDS, query: dict | None = None
    ) -> str:
        path = f"{self.base}/{quote(self.bucket)}/{quote(_checked(key), safe='/')}"
        signed = sign(
            method=method,
            host=self.host,
            path=path,
            region=self.region,
            access_key=self.access_key,
            secret_key=self.secret_key,
            now=datetime.now(UTC),
            expires=expires,
            query=query,
        )
        return f"{self.scheme}://{self.host}{path}?{signed}"

    def _open(self, request: urllib.request.Request, *, allow: tuple[int, ...] = ()):
        try:
            return urllib.request.urlopen(request, timeout=60)  # noqa: S310  (https from settings)
        except urllib.error.HTTPError as exc:
            if exc.code in allow:
                return None
            raise StorageError(f"HTTP {exc.code}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise StorageError(type(exc).__name__) from exc

    def put(self, key: str, source: Path, content_type: str) -> None:
        with source.open("rb") as body:
            request = urllib.request.Request(  # noqa: S310
                self.url("PUT", key, expires=900),
                data=body,
                method="PUT",
                headers={
                    "Content-Type": content_type,
                    "Content-Length": str(source.stat().st_size),
                },
            )
            response = self._open(request)
            if response is not None:
                response.close()

    def fetch(self, key: str, target: Path, max_bytes: int) -> None:
        response = self._open(urllib.request.Request(self.url("GET", key)))  # noqa: S310
        with response, target.open("wb") as out:
            received = 0
            while chunk := response.read(1024 * 1024):
                received += len(chunk)
                if received > max_bytes:
                    raise StorageError("too big")
                out.write(chunk)

    def delete(self, key: str) -> None:
        request = urllib.request.Request(self.url("DELETE", key), method="DELETE")  # noqa: S310
        response = self._open(request, allow=(404,))
        if response is not None:
            response.close()

    def link(self, key: str, *, filename: str, content_type: str, inline: bool) -> str | None:
        return self.url(
            "GET",
            key,
            query={
                "response-content-disposition": disposition(filename, inline),
                "response-content-type": content_type,
                "response-cache-control": "private, no-store",
            },
        )


@lru_cache
def get_storage() -> Storage | None:
    """The configured storage, or None when uploads are switched off."""
    settings = get_settings()
    if settings.storage_backend == "local":
        return LocalStorage(settings.storage_path)
    if settings.storage_backend == "s3":
        return S3Storage(
            settings.storage_endpoint,
            settings.storage_region,
            settings.storage_bucket,
            settings.storage_access_key_id,
            settings.storage_secret_access_key.get_secret_value(),
        )
    return None
