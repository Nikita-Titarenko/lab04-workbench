"""Settings for the Obsidian knowledge base."""
import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class KBConfig:
    vault_path: Path
    chroma_path: Path
    collection: str = "obsidian_kb"
    embed_model: str = "gemini-embedding-001"
    embed_dim: int = 768
    chunk_chars: int = 400
    top_k: int = 4
    max_distance: float = 0.45


def load_config() -> KBConfig:
    path = os.getenv("KB_CHAT_VAULT", "").strip()
    if not path:
        raise RuntimeError("Задайте KB_CHAT_VAULT у .env")
    vault = Path(path).expanduser().resolve()
    if not vault.is_dir():
        raise RuntimeError(f"Сховище не знайдено: {vault}")
    return KBConfig(
        vault_path=vault,
        chroma_path=Path(
            os.getenv("KB_CHAT_CHROMA_PATH", "").strip()
            or os.getenv("CHROMA_PATH", "./chroma_data/chat").strip()
        ).expanduser().resolve(),
        collection=(
            os.getenv("KB_CHAT_COLLECTION", "").strip()
            or "sizzle_chat_kb"
        ),
        embed_model=os.getenv("EMBED_MODEL", "gemini-embedding-001"),
        embed_dim=int(os.getenv("EMBED_DIM", "768")),
        chunk_chars=int(os.getenv("KB_CHUNK_CHARS", "400")),
        top_k=int(os.getenv("KB_TOP_K", "4")),
        max_distance=float(os.getenv("KB_MAX_DISTANCE", "0.45")),
    )