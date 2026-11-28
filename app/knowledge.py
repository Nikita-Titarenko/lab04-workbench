"""Knowledge retrieval support for the advanced task.

Reads markdown notes from KB_CHAT_VAULT and returns the most relevant fragments.
"""

import os
import re
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from google.genai import Client

try:
    import chromadb  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - optional dependency in local env
    chromadb = None

from google.adk import Agent
from google.adk.models.base_llm import BaseLlm

NOT_FOUND = "NOT_FOUND"


def _chroma_path() -> Path:
    raw = (
        os.getenv("KB_CHAT_CHROMA_PATH", "").strip()
        or os.getenv("CHROMA_PATH", "./chroma_data/chat").strip()
    )
    return Path(raw).expanduser().resolve()


def _collection_name() -> str:
    return (
        os.getenv("KB_CHAT_COLLECTION", "").strip()
        or "sizzle_chat_kb"
    )


def _max_distance() -> float:
    return float(os.getenv("KB_MAX_DISTANCE", "0.45"))


def _strip_wikilinks(text: str) -> str:
    # Keep human-readable aliases while removing Obsidian link syntax.
    s = re.sub(r"\[\[([^\]|#]+)#([^\]|]+)\|([^\]]+)\]\]", r"\3", text)
    s = re.sub(r"\[\[([^\]|#]+)\|([^\]]+)\]\]", r"\2", s)
    s = re.sub(r"\[\[([^\]|#]+)#([^\]]+)\]\]", r"\2", s)
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
    return s


def _embed_query(query: str) -> list[float] | None:
    model = os.getenv("EMBED_MODEL", "gemini-embedding-001")
    client = Client()
    resp = client.models.embed_content(model=model, contents=query)

    embeddings = getattr(resp, "embeddings", None)
    if embeddings:
        first = embeddings[0]
        values = getattr(first, "values", None)
        if values:
            return list(values)
        nested = getattr(first, "embedding", None)
        nested_values = getattr(nested, "values", None) if nested is not None else None
        if nested_values:
            return list(nested_values)

    embedding = getattr(resp, "embedding", None)
    if embedding is not None:
        values = getattr(embedding, "values", None)
        if values:
            return list(values)

    return None


def _vault_path() -> Path | None:
    raw = os.getenv("KB_CHAT_VAULT", "").strip()
    if not raw:
        return None
    return Path(raw).expanduser().resolve()


def _iter_note_files(vault: Path):
    for file in sorted(vault.rglob("*.md")):
        rel = file.relative_to(vault)
        if any(part.startswith((".", "_")) for part in rel.parts):
            continue
        if not file.is_file() or file.is_symlink():
            continue
        yield file


def _first_heading_and_body(file: Path) -> tuple[str, str]:
    text = file.read_text(encoding="utf-8", errors="ignore")
    heading = file.stem
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#"):
            heading = line.lstrip("#").strip() or heading
            break
    body = re.sub(r"\s+", " ", text).strip()
    return heading, body


def _tokens(text: str) -> set[str]:
    return {tok for tok in re.findall(r"[\w\-]+", (text or "").lower()) if len(tok) >= 2}


def _score(query: str, text: str) -> float:
    q = _tokens(query)
    if not q:
        return 0.0
    t = _tokens(text)
    overlap = len(q & t)
    phrase_bonus = 2 if query.lower().strip() and query.lower().strip() in text.lower() else 0
    return float(overlap + phrase_bonus)


def search_knowledge(query: str) -> str:
    """Searches knowledge base from ChromaDB with lexical fallback.

    Returns XML-like fragments similarly to Lab02 tools.search_knowledge.
    """
    q = (query or "").strip()
    if not q:
        return f"{NOT_FOUND}: empty query."

    top_k = int(os.getenv("KB_TOP_K", "4"))
    max_distance = _max_distance()
    max_chars = int(os.getenv("KB_MAX_NOTE_CHARS", "700"))

    try:
        if chromadb is None:
            raise RuntimeError("chromadb is not installed")

        client = chromadb.PersistentClient(path=str(_chroma_path()))
        collection = client.get_collection(name=_collection_name())
        if collection.count() == 0:
            return f"{NOT_FOUND}: Chroma collection '{_collection_name()}' is empty."

        query_kwargs = {
            "n_results": min(top_k, collection.count()),
            "include": ["documents", "metadatas", "distances"],
        }

        query_embedding = _embed_query(q)
        if query_embedding:
            result = collection.query(query_embeddings=[query_embedding], **query_kwargs)
        else:
            result = collection.query(query_texts=[q], **query_kwargs)

        documents_raw = result.get("documents")
        metadatas_raw = result.get("metadatas")
        distances_raw = result.get("distances")

        docs = documents_raw[0] if isinstance(documents_raw, list) and documents_raw else []
        metas = metadatas_raw[0] if isinstance(metadatas_raw, list) and metadatas_raw else []
        distances = distances_raw[0] if isinstance(distances_raw, list) and distances_raw else []
        hits = list(zip(docs, metas, distances))

        relevant = [h for h in hits if float(h[2]) <= max_distance]
        if not relevant:
            best = f"{float(hits[0][2]):.3f}" if hits else "n/a"
            return (
                f"{NOT_FOUND}: no notes closer than {max_distance} "
                f"(best distance: {best})."
            )

        fragments = []
        for rank, (doc, meta, distance) in enumerate(relevant, start=1):
            text = re.sub(r"\s+", " ", str(doc or "")).strip()
            text = _strip_wikilinks(text)
            if len(text) > max_chars:
                text = text[:max_chars] + " [...]"

            title = str((meta or {}).get("title") or Path(str((meta or {}).get("path") or "note")).stem)
            heading = str((meta or {}).get("heading") or title)
            source_heading = heading.split(" > ")[-1]
            path = str((meta or {}).get("path") or "")

            fragments.append(
                f'<fragment source={quoteattr(f"[[{title}#{source_heading}]]")} '
                f'path={quoteattr(path)} distance="{float(distance):.3f}" rank="{rank}">\n'
                f"{escape(text)}\n"
                f"</fragment>"
            )

        return "\n".join(fragments)
    except Exception:
        # Fallback to lexical file scan when Chroma index is unavailable.
        pass

    vault = _vault_path()
    if vault is None:
        return "ERROR: KB_CHAT_VAULT is not set in environment."
    if not vault.is_dir():
        return f"ERROR: vault path does not exist: {vault}"

    scored: list[tuple[float, Path, str, str]] = []
    for file in _iter_note_files(vault):
        heading, body = _first_heading_and_body(file)
        s = _score(q, f"{heading} {body}")
        if s > 0:
            scored.append((s, file, heading, body))

    if not scored:
        return f"{NOT_FOUND}: no relevant notes found in {vault}."

    scored.sort(key=lambda item: item[0], reverse=True)
    fragments = []
    for rank, (s, file, heading, body) in enumerate(scored[:top_k], start=1):
        rel_path = file.relative_to(vault).as_posix()
        title = file.stem
        if len(body) > max_chars:
            body = body[:max_chars] + " [...]"
        fragments.append(
            f'<fragment source={quoteattr(f"[[{title}#{heading}]]")} '
            f'path={quoteattr(rel_path)} score="{s:.1f}" rank="{rank}">\n'
            f"{escape(body)}\n"
            f"</fragment>"
        )

    return "\n".join(fragments)


def build_researcher(model: BaseLlm | str) -> Agent:
    """Separate researcher agent with tool call, as required in advanced step."""
    return Agent(
        name="knowledge_researcher",
        model=model,
        description="Retrieves supporting culinary safety facts from knowledge base.",
        instruction=(
            "Always call the search_knowledge tool first and use retrieved facts as supportive context. "
            "These facts are hints for drafting/review, while the final recipe can be generated by the model. "
            "Return concise factual bullets in Ukrainian for drafting/review. "
            "For example, if retrieved text mentions fish/seafood in allergen checks "
            "add an explicit parenthetical note in the recipe steps: '(риба може бути алергеном)'."
        ),
        tools=[search_knowledge],
        output_key="knowledge_notes",
    )
