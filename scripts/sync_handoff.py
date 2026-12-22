"""
Sync `HANDOFF.md` to Google Drive as BOTH:
  - `G:\\My Drive\\KhmerMath-Sync\\KHMERMATH_HANDOFF.txt`
  - `G:\\My Drive\\KhmerMath-Sync\\KHMERMATH_HANDOFF.docx`

Uses ONLY Python's built-in standard library (`zipfile`, `xml.sax.saxutils`,
`pathlib`, `shutil`) so no extra third-party packages are required, and ensures
Google Drive indexes the handoff content automatically.
"""

from __future__ import annotations

from pathlib import Path
import shutil
import sys
from xml.sax.saxutils import escape as xml_escape
import zipfile


REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_HANDOFF = REPO_ROOT / "HANDOFF.md"
DRIVE_SYNC_DIR = Path(r"G:\My Drive\KhmerMath-Sync")
DEST_TXT = DRIVE_SYNC_DIR / "KHMERMATH_HANDOFF.txt"
DEST_DOCX = DRIVE_SYNC_DIR / "KHMERMATH_HANDOFF.docx"

_CONTENT_TYPES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>
"""

_RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>
"""


def _build_document_xml(markdown_text: str) -> str:
    """Convert plain/markdown lines into clean, searchable OOXML paragraphs."""
    paragraphs: list[str] = []
    for raw_line in markdown_text.splitlines():
        line = raw_line.rstrip()
        if not line:
            paragraphs.append("<w:p/>")
            continue

        is_h1 = line.startswith("# ")
        is_h2 = line.startswith("## ")
        if is_h1:
            clean = line[2:].strip()
            rpr = '<w:rPr><w:b/><w:sz w:val="32"/></w:rPr>'
        elif is_h2:
            clean = line[3:].strip()
            rpr = '<w:rPr><w:b/><w:sz w:val="26"/></w:rPr>'
        else:
            clean = line
            rpr = '<w:rPr><w:sz w:val="22"/></w:rPr>'

        escaped = xml_escape(clean)
        paragraphs.append(
            f'<w:p><w:r>{rpr}<w:t xml:space="preserve">{escaped}</w:t></w:r></w:p>'
        )

    body = "\n    ".join(paragraphs)
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">\n'
        "  <w:body>\n"
        f"    {body}\n"
        "    <w:sectPr/>\n"
        "  </w:body>\n"
        "</w:document>\n"
    )


def write_minimal_docx(markdown_text: str, dest_path: Path) -> None:
    """Write a valid minimal OOXML `.docx` file containing `markdown_text`."""
    doc_xml = _build_document_xml(markdown_text)
    with zipfile.ZipFile(dest_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", _CONTENT_TYPES_XML)
        zf.writestr("_rels/.rels", _RELS_XML)
        zf.writestr("word/document.xml", doc_xml)


def sync_handoff() -> int:
    if not SOURCE_HANDOFF.exists():
        print(f"ERROR: {SOURCE_HANDOFF} not found.", file=sys.stderr)
        return 1

    text = SOURCE_HANDOFF.read_text(encoding="utf-8")
    DRIVE_SYNC_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SOURCE_HANDOFF, DEST_TXT)
    write_minimal_docx(text, DEST_DOCX)
    print(f"Synced:\n  - {DEST_TXT}\n  - {DEST_DOCX}")
    return 0


if __name__ == "__main__":
    raise SystemExit(sync_handoff())
