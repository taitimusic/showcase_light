from __future__ import annotations

from pathlib import Path

RECORD_SEPARATOR = "===RECORD==="


def escape_text(value: str | None) -> str:
    if value is None:
        return ""
    text = str(value)
    text = text.replace("\\", "\\\\")
    text = text.replace("\r", "\\r")
    text = text.replace("\n", "\\n")
    text = text.replace("\t", "\\t")
    return text


def build_record(urn: str, title: str, description: str | None, extra_fields: list[str] | None = None) -> str:
    lines = [escape_text(urn), escape_text(title), escape_text(description or "")]
    if extra_fields:
        lines.extend(escape_text(field) for field in extra_fields)
    return "\n".join(lines)


def write_records(path: Path, records: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for index, record in enumerate(records):
            if index:
                handle.write(f"{RECORD_SEPARATOR}\n")
            handle.write(record)
            handle.write("\n")
