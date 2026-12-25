"""Looks inside an uploaded file: its real type, anything unsafe in it, and a short preview.

It runs in a child process (app/sandbox/__main__.py) that holds no secrets and, on Linux,
has limits on memory, CPU time and file writes (docs/adr/0005-resource-library.md). It uses
only the standard library and pypdf: never the app's settings, database or storage.

Photos lose their metadata here (the place they were taken, the camera, the owner's name),
keeping only which way up they go.
"""

import html
import io
import re
import struct
import zipfile
from dataclasses import asdict, dataclass

# kind: (content type, extension used for downloads)
KINDS = {
    "pdf": ("application/pdf", ".pdf"),
    "docx": (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".docx",
    ),
    "pptx": (
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        ".pptx",
    ),
    "xlsx": ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", ".xlsx"),
    "png": ("image/png", ".png"),
    "jpeg": ("image/jpeg", ".jpg"),
    "text": ("text/plain; charset=utf-8", ".txt"),
    "markdown": ("text/markdown; charset=utf-8", ".md"),
    "csv": ("text/csv; charset=utf-8", ".csv"),
}
EXTENSIONS = {
    ".pdf": "pdf",
    ".docx": "docx",
    ".pptx": "pptx",
    ".xlsx": "xlsx",
    ".png": "png",
    ".jpg": "jpeg",
    ".jpeg": "jpeg",
    ".txt": "text",
    ".md": "markdown",
    ".markdown": "markdown",
    ".csv": "csv",
}
TEXT_KINDS = ("text", "markdown", "csv")
EXCERPT_CHARS = 600

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_PIXELS = 100_000_000  # bigger images can freeze the browsers that show them
MAX_SIDE = 30_000

# Office files are zip archives: limits that stop "zip bombs" from exhausting memory.
MAX_ENTRIES = 3_000
MAX_UNPACKED = 300 * 1024 * 1024
MAX_RATIO = 200
READ_CAP = 30 * 1024 * 1024
# Embedded files that are safe in Office documents: charts keep their data in a workbook.
SAFE_EMBEDS = (".xlsx", ".docx", ".pptx", ".png", ".jpg", ".jpeg", ".gif", ".emf", ".wmf")

# PDF features that run code, open other programs, or carry other files.
PDF_KEYS = {"/JS", "/JavaScript", "/Launch", "/EmbeddedFile", "/EmbeddedFiles", "/RichMedia"}
PDF_ACTIONS = {"/JavaScript", "/Launch", "/ImportData", "/SubmitForm", "/RichMediaExecute"}
PDF_RAW_NAMES = {
    b"JavaScript",
    b"JS",
    b"Launch",
    b"EmbeddedFile",
    b"EmbeddedFiles",
    b"RichMedia",
    b"XFA",
}
PDF_NAME = re.compile(rb"/((?:[^\s/<>\[\]()%{}#]|#[0-9A-Fa-f]{2})+)")
MAX_PDF_OBJECTS = 200_000


class Problem(Exception):  # noqa: N818  (it carries a reason code, not a bug)
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass
class Inspection:
    kind: str | None = None
    problem: str | None = None
    pages: int | None = None  # pages, slides or sheets
    width: int | None = None
    height: int | None = None
    excerpt: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def extension(filename: str) -> str:
    name = filename.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    return "." + name.rsplit(".", 1)[-1].lower() if "." in name else ""


def inspect(data: bytes, filename: str) -> tuple[Inspection, bytes | None]:
    """The file's kind and preview, or a problem. Also returns new bytes when the file was
    changed (an image without its metadata), else None."""
    try:
        return _inspect(data, filename)
    except Problem as exc:
        return Inspection(problem=exc.code), None


def _inspect(data: bytes, filename: str) -> tuple[Inspection, bytes | None]:
    claimed = EXTENSIONS.get(extension(filename))
    if claimed is None or not data:
        raise Problem("unsupported_type")
    kind = detect(data, claimed)
    if kind is None:
        raise Problem("unsupported_type")
    if kind != claimed:
        raise Problem("name_mismatch")
    result = Inspection(kind=kind)
    changed = None
    if kind == "pdf":
        _pdf(data, result)
    elif kind in ("docx", "pptx", "xlsx"):
        _office(data, result)
    elif kind == "png":
        changed = _png(data, result)
    elif kind == "jpeg":
        changed = _jpeg(data, result)
    else:
        text = data.decode("utf-8-sig")
        result.excerpt = _clip(text, 1000)
    return result, (changed if changed is not None and changed != data else None)


def detect(data: bytes, claimed: str | None = None) -> str | None:
    """The kind from the bytes themselves; the name only picks between kinds of text."""
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data.startswith(PNG_SIGNATURE):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith(b"PK\x03\x04"):
        return _office_kind(data)
    if _is_text(data):
        return claimed if claimed in TEXT_KINDS else "text"
    return None


def _is_text(data: bytes) -> bool:
    if b"\x00" in data:
        return False
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return False
    controls = sum(1 for ch in text[:20_000] if ord(ch) < 32 and ch not in "\t\n\r\f")
    return controls <= len(text[:20_000]) // 100


def _clip(text: str, length: int = EXCERPT_CHARS) -> str | None:
    text = re.sub(r"[ \t\f\v]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text).strip()
    if not text:
        return None
    return text if len(text) <= length else text[: length - 1].rstrip() + "…"


# Office documents


def _office_kind(data: bytes) -> str | None:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = set(archive.namelist())
    except (zipfile.BadZipFile, ValueError, OSError):
        return None
    if "[Content_Types].xml" not in names:
        return None
    for part, kind in (
        ("word/document.xml", "docx"),
        ("ppt/presentation.xml", "pptx"),
        ("xl/workbook.xml", "xlsx"),
    ):
        if part in names:
            return kind
    return None


def _read(archive: zipfile.ZipFile, name: str, cap: int = 1024 * 1024) -> bytes:
    with archive.open(name) as handle:
        return handle.read(cap)


_ATTRIBUTE = re.compile(rb"""([\w:]+)\s*=\s*(?:"([^"]*)"|'([^']*)')""")


def _office(data: bytes, result: Inspection) -> None:
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except (zipfile.BadZipFile, ValueError, OSError) as exc:
        raise Problem("damaged") from exc
    with archive:
        entries = archive.infolist()
        if len(entries) > MAX_ENTRIES or sum(e.file_size for e in entries) > MAX_UNPACKED:
            raise Problem("too_complex")
        for entry in entries:
            if entry.flag_bits & 0x1:
                raise Problem("encrypted")
            if entry.file_size > 10 * 1024 * 1024 and (
                entry.file_size > MAX_RATIO * max(entry.compress_size, 1)
            ):
                raise Problem("too_complex")
        names = [e.filename for e in entries]
        lowered = [n.lower() for n in names]
        try:
            content_types = _read(archive, "[Content_Types].xml").lower()
            if any(n.endswith(("vbaproject.bin", "vbadata.xml")) for n in lowered) or (
                b"macroenabled" in content_types or b"vbaproject" in content_types
            ):
                raise Problem("macros")
            for name in lowered:
                if "/activex/" in name or (
                    "/embeddings/" in name and not name.endswith(SAFE_EMBEDS)
                ):
                    raise Problem("embedded_objects")
            for name in names:
                if name.lower().endswith(".rels") and _external(_read(archive, name)):
                    raise Problem("external_links")
            _office_preview(archive, set(names), result)
        except (zipfile.BadZipFile, KeyError, OSError, EOFError) as exc:
            raise Problem("damaged") from exc


def _external(rels: bytes) -> bool:
    """A relationship that fetches something from the internet when the file opens, such
    as a template that can carry macros. Plain hyperlinks are fine."""
    for tag in re.findall(rb"<(?:\w+:)?Relationship\b[^>]*>", rels):
        attributes = {
            m.group(1).split(b":")[-1].lower(): (m.group(2) or m.group(3) or b"")
            for m in _ATTRIBUTE.finditer(tag)
        }
        if attributes.get(b"targetmode", b"").lower() == b"external" and not attributes.get(
            b"type", b""
        ).lower().endswith(b"/hyperlink"):
            return True
    return False


def _texts(xml: bytes, tag: bytes, paragraph: bytes) -> str:
    """The words in an Office XML part, a line per paragraph."""
    lines = []
    for block in xml.split(paragraph):
        words = re.findall(rb"<" + tag + rb"(?:\s[^>]*)?>([^<]*)</" + tag + rb">", block)
        line = "".join(html.unescape(w.decode("utf-8", "replace")) for w in words).strip()
        if line:
            lines.append(line)
    return "\n".join(lines)


def _office_preview(archive: zipfile.ZipFile, names: set[str], result: Inspection) -> None:
    kind = result.kind
    if kind == "docx":
        document = _read(archive, "word/document.xml", READ_CAP)
        if re.search(rb"<w:instrText[^>]*>\s*DDE", document) or re.search(
            rb"w:instr=\"\s*DDE", document
        ):
            raise Problem("active_content")  # fields that run other programs
        if "docProps/app.xml" in names:
            pages = re.search(rb"<Pages>(\d+)</Pages>", _read(archive, "docProps/app.xml"))
            result.pages = int(pages.group(1)) if pages else None
        result.excerpt = _clip(_texts(document, b"w:t", b"</w:p>"))
    elif kind == "pptx":
        slides = [n for n in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)]
        result.pages = len(slides) or None
        if "ppt/slides/slide1.xml" in names:
            first = _read(archive, "ppt/slides/slide1.xml", READ_CAP)
            result.excerpt = _clip(_texts(first, b"a:t", b"</a:p>"))
    else:
        sheets = [n for n in names if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n)]
        result.pages = len(sheets) or None


# PDF


def _pdf(data: bytes, result: Inspection) -> None:
    # Names written with #xx escapes (/J#61vaScript) are decoded before they're compared.
    for match in PDF_NAME.finditer(data):
        name = re.sub(rb"#([0-9A-Fa-f]{2})", lambda m: bytes([int(m.group(1), 16)]), match[1])
        if name in PDF_RAW_NAMES:
            raise Problem("active_content")
    try:
        from pypdf import PdfReader  # noqa: PLC0415  (only the sandbox needs it)
        from pypdf.errors import DependencyError, PdfReadError  # noqa: PLC0415
    except ImportError as exc:  # pragma: no cover
        raise Problem("damaged") from exc
    try:
        reader = PdfReader(io.BytesIO(data), strict=False)
        if reader.is_encrypted:
            try:
                if not reader.decrypt(""):
                    raise Problem("encrypted")
            except (DependencyError, NotImplementedError) as exc:
                raise Problem("encrypted") from exc
        # Compressed object streams hide names from the scan above: read every object.
        size = int(reader.trailer.get("/Size", 0))
        for number in range(1, min(size, MAX_PDF_OBJECTS)):
            try:
                obj = reader.get_object(number)
            except Exception:  # noqa: BLE001, S112  (a missing object isn't a threat)
                continue
            if _pdf_unsafe(obj):
                raise Problem("active_content")
        root = reader.trailer["/Root"].get_object()
        acroform = root.get("/AcroForm")
        if acroform is not None and "/XFA" in acroform.get_object():
            raise Problem("active_content")
        result.pages = len(reader.pages)
        try:
            result.excerpt = _clip(reader.pages[0].extract_text() or "") if result.pages else None
        except Exception:  # noqa: BLE001  (the preview is optional)
            result.excerpt = None
    except Problem:
        raise
    except (PdfReadError, ValueError, KeyError, TypeError, AttributeError, RecursionError) as exc:
        raise Problem("damaged") from exc


def _pdf_unsafe(obj, depth: int = 0) -> bool:
    """Whether a dictionary, or one written inside it, runs code or carries a file."""
    from pypdf.generic import ArrayObject, DictionaryObject  # noqa: PLC0415

    if depth > 20:
        return False
    if isinstance(obj, DictionaryObject):
        if PDF_KEYS.intersection(str(key) for key in obj):
            return True
        if str(obj.get("/S", "")) in PDF_ACTIONS or str(obj.get("/Type", "")) == "/EmbeddedFile":
            return True
        values = obj.values()
    elif isinstance(obj, ArrayObject):
        values = obj
    else:
        return False
    # Only objects written inline: referenced ones are read in their own turn.
    return any(_pdf_unsafe(value, depth + 1) for value in values)


# Images


def _png(data: bytes, result: Inspection) -> bytes:
    """Drop text, time and EXIF chunks, and anything after the end of the image."""
    dropped = {b"tEXt", b"zTXt", b"iTXt", b"eXIf", b"tIME"}
    out = [PNG_SIGNATURE]
    pos = len(PNG_SIGNATURE)
    first = True
    while True:
        if pos + 8 > len(data):
            raise Problem("damaged")
        (length,) = struct.unpack(">I", data[pos : pos + 4])
        chunk_type = data[pos + 4 : pos + 8]
        end = pos + 12 + length
        if end > len(data) or not chunk_type.isalpha():
            raise Problem("damaged")
        if first:
            if chunk_type != b"IHDR" or length != 13:
                raise Problem("damaged")
            result.width, result.height = struct.unpack(">II", data[pos + 8 : pos + 16])
            first = False
        if chunk_type not in dropped:
            out.append(data[pos:end])
        pos = end
        if chunk_type == b"IEND":
            break
    _check_size(result)
    return b"".join(out)


_SOF = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def _jpeg(data: bytes, result: Inspection) -> bytes:
    """Drop EXIF, XMP, IPTC and comments, and anything after the end of the image. The
    orientation is written back, so photos stay the right way up."""
    out = [b"\xff\xd8"]
    orientation = 1
    pos = 2
    while True:
        if pos >= len(data) or data[pos] != 0xFF:
            raise Problem("damaged")
        while pos < len(data) and data[pos] == 0xFF:
            pos += 1
        if pos >= len(data):
            raise Problem("damaged")
        marker = data[pos]
        pos += 1
        if marker == 0xD9:  # end of image
            out.append(b"\xff\xd9")
            break
        if 0xD0 <= marker <= 0xD7 or marker == 0x01:
            out.append(bytes((0xFF, marker)))
            continue
        if pos + 2 > len(data):
            raise Problem("damaged")
        (length,) = struct.unpack(">H", data[pos : pos + 2])
        if length < 2 or pos + length > len(data):
            raise Problem("damaged")
        payload = data[pos + 2 : pos + length]
        if marker == 0xE1 and payload.startswith(b"Exif\x00\x00"):
            orientation = _orientation(payload[6:])
        if marker in _SOF and len(payload) >= 5:
            result.height, result.width = struct.unpack(">HH", payload[1:5])
        metadata = 0xE0 <= marker <= 0xEF or marker == 0xFE
        keep = marker in (0xE0, 0xEE) or (marker == 0xE2 and payload.startswith(b"ICC_PROFILE"))
        if keep or not metadata:
            out.append(bytes((0xFF, marker)) + data[pos : pos + length])
        pos += length
        if marker == 0xDA:  # start of scan: compressed image data runs to the next marker
            start = pos
            while True:
                i = data.find(b"\xff", pos)
                if i < 0 or i + 1 >= len(data):
                    raise Problem("damaged")
                following = data[i + 1]
                if following == 0x00 or 0xD0 <= following <= 0xD7:
                    pos = i + 2
                elif following == 0xFF:
                    pos = i + 1
                else:
                    out.append(data[start:i])
                    pos = i
                    break
    if result.width is None:
        raise Problem("damaged")
    _check_size(result)
    if orientation != 1:
        at = 2 if len(out) > 1 and out[1].startswith(b"\xff\xe0") else 1
        out.insert(at, _exif_orientation(orientation))
    return b"".join(out)


def _orientation(tiff: bytes) -> int:
    if len(tiff) < 8 or tiff[:2] not in (b"II", b"MM"):
        return 1
    order = "<" if tiff[:2] == b"II" else ">"
    (offset,) = struct.unpack(order + "I", tiff[4:8])
    if offset + 2 > len(tiff):
        return 1
    (count,) = struct.unpack(order + "H", tiff[offset : offset + 2])
    for index in range(min(count, 500)):
        entry = offset + 2 + 12 * index
        if entry + 12 > len(tiff):
            break
        tag, value_type = struct.unpack(order + "HH", tiff[entry : entry + 4])
        if tag == 0x0112 and value_type == 3:
            (value,) = struct.unpack(order + "H", tiff[entry + 8 : entry + 10])
            return value if 1 <= value <= 8 else 1
    return 1


def _exif_orientation(value: int) -> bytes:
    """An EXIF block holding nothing but the orientation."""
    tiff = b"MM\x00\x2a\x00\x00\x00\x08\x00\x01"
    tiff += struct.pack(">HHIHH", 0x0112, 3, 1, value, 0) + b"\x00\x00\x00\x00"
    payload = b"Exif\x00\x00" + tiff
    return b"\xff\xe1" + struct.pack(">H", len(payload) + 2) + payload


def _check_size(result: Inspection) -> None:
    width, height = result.width or 0, result.height or 0
    if not width or not height:
        raise Problem("damaged")
    if width > MAX_SIDE or height > MAX_SIDE or width * height > MAX_PIXELS:
        raise Problem("too_complex")
