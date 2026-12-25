"""Checking uploaded files, storing them, and scanning them. No database needed."""

import socket
import struct
import threading
from datetime import UTC, datetime

import pytest

from app.core.config import get_settings
from app.integrations import clamav
from app.integrations.storage import LocalStorage, StorageError, disposition, sign
from app.modules.files.service import run_inspector
from app.sandbox.inspect import inspect
from tests import samples


def problem(data: bytes, name: str) -> str | None:
    return inspect(data, name)[0].problem


def test_a_pdf_gets_its_page_count_and_first_words() -> None:
    result, changed = inspect(samples.pdf(), "Week 6 notes.pdf")
    assert result.problem is None and changed is None
    assert (result.kind, result.pages) == ("pdf", 1)
    assert result.excerpt == "Entropy always increases"


@pytest.mark.parametrize(
    "catalog",
    [
        "/OpenAction << /S /JavaScript /JS (app.alert(1)) >>",
        "/OpenAction << /S /J#61vaScript /J#53 (app.alert(1)) >>",  # names written in hex
        "/OpenAction << /S /Launch /F (cmd.exe) >>",
        "/Names << /EmbeddedFiles << /Names [] >> >>",
        "/AcroForm << /Fields [] /XFA [] >>",
    ],
)
def test_pdfs_that_run_code_or_carry_files_are_refused(catalog: str) -> None:
    assert problem(samples.pdf(catalog), "x.pdf") == "active_content"


def test_damaged_and_password_protected_pdfs_are_refused() -> None:
    assert problem(b"%PDF-1.4\nthis is not a pdf", "x.pdf") == "damaged"
    from pypdf import PdfWriter

    writer = PdfWriter()
    writer.add_blank_page(100, 100)
    writer.encrypt("secret", algorithm="RC4-128")
    import io

    out = io.BytesIO()
    writer.write(out)
    assert problem(out.getvalue(), "x.pdf") == "encrypted"


def test_office_documents_are_checked_for_macros_objects_and_remote_content() -> None:
    result, _ = inspect(samples.docx(), "notes.docx")
    assert result.problem is None
    assert (result.kind, result.pages) == ("docx", 3)
    assert result.excerpt == "Week 6: thermodynamics\nThe second law."
    slides, _ = inspect(samples.pptx(3), "lecture.pptx")
    assert (slides.kind, slides.pages, slides.excerpt) == ("pptx", 3, "Slide 1")

    assert problem(samples.docx(extra={"word/vbaProject.bin": b"x"}), "m.docx") == "macros"
    ole = {"word/embeddings/oleObject1.bin": b"\xd0\xcf\x11\xe0"}
    assert problem(samples.docx(extra=ole), "e.docx") == "embedded_objects"
    chart = {"word/embeddings/Microsoft_Excel_Worksheet.xlsx": samples.pptx(1)}
    assert problem(samples.docx(extra=chart), "c.docx") is None  # charts keep data like this
    template = (
        b'<Relationships><Relationship Id="r1" Type="http://schemas.openxmlformats.org/'
        b'officeDocument/2006/relationships/attachedTemplate" '
        b'Target="https://evil.example/t.dotm" TargetMode="External"/></Relationships>'
    )
    remote = {"word/_rels/settings.xml.rels": template}
    assert problem(samples.docx(extra=remote), "r.docx") == "external_links"
    link = template.replace(b"attachedTemplate", b"hyperlink")
    assert problem(samples.docx(extra={"word/_rels/document.xml.rels": link}), "l.docx") is None
    dde = samples.docx(paragraphs=("<w:instrText> DDEAUTO c:\\\\cmd.exe </w:instrText>",))
    assert problem(dde, "d.docx") == "active_content"


def test_zip_bombs_are_refused() -> None:
    bomb = samples.docx(extra={"word/media/huge.bin": bytes(20 * 1024 * 1024)})
    assert problem(bomb, "bomb.docx") == "too_complex"


def test_photos_lose_their_metadata_but_stay_the_right_way_up() -> None:
    original = samples.jpeg(orientation=6)
    result, changed = inspect(original, "board.jpg")
    assert result.problem is None and (result.width, result.height) == (4, 3)
    assert changed is not None
    assert b"GPS" not in changed and b"Taken by Ada" not in changed
    assert b"motion photo" not in changed and changed.endswith(b"\xff\xd9")
    assert b"\x12\x34\xff\x00\x56\xff\xd0\x78" in changed  # the image itself is untouched
    assert b"JFIF" in changed
    # A fresh EXIF block holds only the orientation.
    assert changed.count(b"Exif\x00\x00") == 1
    assert struct.pack(">HHIHH", 0x0112, 3, 1, 6, 0) in changed

    upright, kept = inspect(samples.jpeg(orientation=1), "board.jpeg")
    assert upright.problem is None and b"Exif" not in kept

    image, stripped = inspect(samples.png(), "diagram.png")
    assert (image.kind, image.width, image.height) == ("png", 2, 2)
    assert b"Ada Lovelace" not in stripped and b"hidden after" not in stripped
    assert stripped.endswith(b"IEND\xaeB`\x82")


def test_huge_and_broken_images_are_refused() -> None:
    assert problem(samples.png(width=40_000, height=10), "wide.png") == "too_complex"
    assert problem(samples.png()[:40], "cut.png") == "damaged"
    assert problem(samples.jpeg()[:60], "cut.jpg") == "damaged"


def test_text_files_and_names() -> None:
    result, _ = inspect("# Formulae\n\nE = mc²\n".encode(), "formulae.md")
    assert (result.kind, result.excerpt) == ("markdown", "# Formulae\n\nE = mc²")
    assert inspect(b"a,b\n1,2\n", "data.csv")[0].kind == "csv"
    assert problem(b"MZ\x90\x00\x03\x00", "notes.txt") == "unsupported_type"  # a program
    assert problem(samples.png(), "notes.pdf") == "name_mismatch"
    assert problem(samples.pdf(), "notes.exe") == "unsupported_type"
    assert problem(samples.pdf(), "notes") == "unsupported_type"


def test_the_real_child_process_gives_the_same_answer(monkeypatch) -> None:
    monkeypatch.setattr(get_settings(), "file_checks", "process")
    result, changed = run_inspector(samples.png(), "diagram.png")
    assert (result.problem, result.kind, result.width) == (None, "png", 2)
    assert changed == inspect(samples.png(), "diagram.png")[1]
    refused, _ = run_inspector(samples.docx(extra={"word/vbaProject.bin": b"x"}), "m.docx")
    assert refused.problem == "macros"


# Storage


def test_signatures_match_amazons_published_example() -> None:
    """The example in AWS's guide to presigned URLs (Signature Version 4)."""
    query = sign(
        method="GET",
        host="examplebucket.s3.amazonaws.com",
        path="/test.txt",
        region="us-east-1",
        access_key="AKIAIOSFODNN7EXAMPLE",
        secret_key="wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",  # noqa: S106
        now=datetime(2013, 5, 24, tzinfo=UTC),
        expires=86400,
    )
    assert query.endswith(
        "X-Amz-Signature=aeeed9bbccd4d02ee5c0109b86d86835f995330da4c265957d157751f604d404"
    )
    credential = "AKIAIOSFODNN7EXAMPLE%2F20130524%2Fus-east-1%2Fs3%2Faws4_request"
    assert f"X-Amz-Credential={credential}" in query


def test_the_local_folder_stores_fetches_and_deletes(tmp_path) -> None:
    store = LocalStorage(str(tmp_path / "files"))
    source = tmp_path / "in"
    source.write_bytes(b"hello")
    key = "files/" + "a" * 32
    store.put(key, source, "text/plain")
    store.fetch(key, tmp_path / "out", max_bytes=5)
    assert (tmp_path / "out").read_bytes() == b"hello"
    with pytest.raises(StorageError):
        store.fetch(key, tmp_path / "out", max_bytes=4)
    store.delete(key)
    store.delete(key)  # already gone is fine
    with pytest.raises(ValueError):
        store.put("../../etc/passwd", source, "text/plain")


def test_downloads_keep_their_names_safely() -> None:
    assert disposition("Notes week 6.pdf", inline=False) == (
        "attachment; filename=\"Notes_week_6.pdf\"; filename*=UTF-8''Notes%20week%206.pdf"
    )
    assert disposition('é".png', inline=True).startswith('inline; filename="file.png"')


# Virus scanning


def _fake_clamd(reply: bytes) -> tuple[str, list[bytes]]:
    server = socket.create_server(("127.0.0.1", 0))
    received: list[bytes] = []

    def serve() -> None:
        conn, _ = server.accept()
        with conn, server:
            data = b""
            while not data.endswith(b"\x00\x00\x00\x00"):
                data += conn.recv(65536)
            received.append(data)
            conn.sendall(reply)

    threading.Thread(target=serve, daemon=True).start()
    return f"127.0.0.1:{server.getsockname()[1]}", received


def test_clamd_reports_clean_and_infected_files(tmp_path) -> None:
    path = tmp_path / "f"
    path.write_bytes(b"x" * 70_000)
    address, received = _fake_clamd(b"stream: OK\x00")
    assert clamav.scan(path, address) is None
    assert received[0].startswith(b"zINSTREAM\x00") and received[0].endswith(bytes(4))
    address, _ = _fake_clamd(b"stream: Eicar-Signature FOUND\x00")
    assert clamav.scan(path, address) == "Eicar-Signature"
    with pytest.raises(clamav.ScannerUnavailable):
        clamav.scan(path, "127.0.0.1:1")
