"""Split notes on Markdown headings, then on paragraph boundaries."""
import re
from dataclasses import dataclass
from .vault import Note, strip_wikilinks

HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")


@dataclass
class Chunk:
    id: str
    path: str
    title: str
    heading: str
    ordinal: int
    text: str
    embed_text: str


def split_sections(body: str) -> list[tuple[str, str]]:
    sections = []
    stack: list[tuple[int, str]] = []
    lines: list[str] = []
    fence = None

    def flush():
        text = "\n".join(lines).strip()
        if text:
            sections.append((" > ".join(t for _, t in stack), text))
        lines.clear()

    for line in body.splitlines():
        marker = re.match(r"^\s*(`{3,}|~{3,})", line)
        if marker:
            if fence is None:
                fence = marker.group(1)
            elif marker.group(1)[0] == fence[0] and len(marker.group(1)) >= len(fence):
                fence = None
            lines.append(line)
            continue
        match = HEADING.match(line) if fence is None else None
        if match:
            flush()
            level = len(match.group(1))
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, match.group(2).strip()))
        else:
            lines.append(line)
    flush()
    return sections


def _pack(paragraphs: list[str], max_chars: int) -> list[str]:
    parts, current = [], ""
    for para in paragraphs:
        while len(para) > max_chars:
            cut = para.rfind(" ", 0, max_chars + 1)
            if cut <= 0:
                cut = max_chars
            if current:
                parts.append(current)
                current = ""
            parts.append(para[:cut].strip())
            para = para[cut:].strip()
        if current and len(current) + len(para) + 2 > max_chars:
            parts.append(current)
            current = para
        elif para:
            current = f"{current}\n\n{para}" if current else para
    if current:
        parts.append(current)
    return parts


def chunk_note(note: Note, max_chars: int = 400) -> list[Chunk]:
    if max_chars < 1:
        raise ValueError("max_chars must be positive")
    chunks = []
    for heading, text in split_sections(note.body):
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        for part in _pack(paragraphs, max_chars):
            n = len(chunks)
            context = f"Нотатка: {note.title}\nРозділ: {heading or note.title}\n"
            if note.tags:
                context += f"Теги: {', '.join(note.tags)}\n"
            chunks.append(Chunk(f"{note.path}::{n}", note.path, note.title,
                                heading or note.title, n, part, context + "\n" + strip_wikilinks(part)))
    return chunks