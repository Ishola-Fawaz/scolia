"""The file inspector's child process: python -I -B -m app.sandbox <file name>

Reads the file from stdin and writes one line of JSON to stdout, followed by the file's new
bytes when it changed. Before reading anything it limits itself, on Linux, to 400 MB of
memory, 30 seconds of CPU and no file writes, so a file built to crash or exhaust a parser
can't take the worker down with it. It's started with an empty environment, so it holds no
database, storage or email credentials.
"""

import json
import sys

LIMITS = {"RLIMIT_AS": 400 * 1024 * 1024, "RLIMIT_CPU": 30, "RLIMIT_FSIZE": 0, "RLIMIT_NOFILE": 64}


def _limit() -> None:
    try:
        import resource  # noqa: PLC0415  (Linux and macOS only)
    except ImportError:  # Windows, in development
        return
    for name, value in LIMITS.items():
        kind = getattr(resource, name, None)
        if kind is None:
            continue
        try:
            resource.setrlimit(kind, (value, value))
        except (ValueError, OSError):  # macOS refuses some address-space limits
            pass


def main() -> None:
    _limit()
    from app.sandbox.inspect import inspect  # noqa: PLC0415  (after the limits)

    filename = sys.argv[1] if len(sys.argv) > 1 else ""
    data = sys.stdin.buffer.read()
    result, changed = inspect(data, filename)
    header = result.to_dict() | {"changed": len(changed) if changed is not None else None}
    sys.stdout.buffer.write(json.dumps(header).encode() + b"\n")
    if changed is not None:
        sys.stdout.buffer.write(changed)
    sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
