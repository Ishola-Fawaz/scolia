"""Small files built in memory for upload tests: real enough for Scolia's checks."""

import io
import struct
import zipfile
import zlib


def pdf(catalog_extra: str = "", text: str = "Entropy always increases") -> bytes:
    """A one-page PDF with a line of text. catalog_extra goes into the document catalog."""
    stream = f"BT /F1 12 Tf 20 100 Td ({text}) Tj ET".encode()
    objects = [
        f"<< /Type /Catalog /Pages 2 0 R {catalog_extra}>>".encode(),
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(b"%d 0 obj\n" % number + body + b"\nendobj\n")
    xref = out.tell()
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1))
    for offset in offsets:
        out.write(b"%010d 00000 n \n" % offset)
    size = len(objects) + 1
    out.write(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (size, xref))
    return out.getvalue()


CONTENT_TYPES = (
    b'<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/'
    b'content-types"><Default Extension="xml" ContentType="application/xml"/></Types>'
)


def docx(
    paragraphs: tuple[str, ...] = ("Week 6: thermodynamics", "The second law."),
    extra: dict[str, bytes] | None = None,
    pages: int = 3,
) -> bytes:
    body = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs)
    parts = {
        "[Content_Types].xml": CONTENT_TYPES,
        "word/document.xml": f"<w:document><w:body>{body}</w:body></w:document>".encode(),
        "docProps/app.xml": f"<Properties><Pages>{pages}</Pages></Properties>".encode(),
        **(extra or {}),
    }
    return _zip(parts)


def pptx(slides: int = 2) -> bytes:
    parts = {"[Content_Types].xml": CONTENT_TYPES, "ppt/presentation.xml": b"<p:presentation/>"}
    for number in range(1, slides + 1):
        parts[f"ppt/slides/slide{number}.xml"] = (
            f"<p:sld><a:p><a:r><a:t>Slide {number}</a:t></a:r></a:p></p:sld>".encode()
        )
    return _zip(parts)


def _zip(parts: dict[str, bytes]) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in parts.items():
            archive.writestr(name, data)
    return out.getvalue()


def _chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def png(width: int = 2, height: int = 2, text: bytes = b"Author\x00Ada Lovelace") -> bytes:
    """A grey PNG carrying a text chunk, and junk after its end."""
    raw = b"".join(b"\x00" + b"\x80" * width for _ in range(height))
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
        + _chunk(b"tEXt", text)
        + _chunk(b"IDAT", zlib.compress(raw))
        + _chunk(b"IEND", b"")
        + b"hidden after the end"
    )


def jpeg(orientation: int = 6) -> bytes:
    """The structure of a JPEG (its pixels aren't real) with EXIF holding a GPS position
    and an orientation, a comment, and junk after its end."""
    tiff = b"MM\x00\x2a\x00\x00\x00\x08\x00\x02"
    tiff += struct.pack(">HHIHH", 0x0112, 3, 1, orientation, 0)
    tiff += struct.pack(">HHII", 0x8825, 4, 1, 38)  # pointer to GPS data
    tiff += b"\x00\x00\x00\x00" + b"GPS 6.5244 N 3.3792 E"
    exif = b"Exif\x00\x00" + tiff

    def segment(marker: int, payload: bytes) -> bytes:
        return bytes((0xFF, marker)) + struct.pack(">H", len(payload) + 2) + payload

    return (
        b"\xff\xd8"
        + segment(0xE0, b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00")
        + segment(0xE1, exif)
        + segment(0xFE, b"Taken by Ada")
        + segment(0xDB, b"\x00" + bytes(64))
        + segment(0xC0, b"\x08" + struct.pack(">HH", 3, 4) + b"\x01\x01\x11\x00")
        + segment(0xC4, b"\x00" + bytes(16) + b"\x00")
        + segment(0xDA, b"\x01\x01\x00\x00\x3f\x00")
        + b"\x12\x34\xff\x00\x56\xff\xd0\x78"  # image data with a stuffed byte and a restart
        + b"\xff\xd9"
        + b"motion photo after the end"
    )
