"""Merge LR2 notes and LR3 checks into one vault and rebuild one Chroma index.

Usage:
python -m kb.merge_vaults --target-vault /path/to/merged-vault --source /path/lr2 --source /path/lr3
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path


def merge_vaults(target_vault: Path, sources: list[Path]) -> int:
    target_vault.mkdir(parents=True, exist_ok=True)
    copied = 0
    for src in sources:
        for note in src.rglob("*.md"):
            rel = note.relative_to(src)
            dest = target_vault / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists():
                stem = dest.stem
                suffix = 1
                while True:
                    candidate = dest.with_name(f"{stem}-{suffix}.md")
                    if not candidate.exists():
                        dest = candidate
                        break
                    suffix += 1
            shutil.copy2(note, dest)
            copied += 1
    return copied


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-vault", required=True)
    parser.add_argument("--source", action="append", required=True)
    args = parser.parse_args()

    target = Path(args.target_vault).expanduser().resolve()
    sources = [Path(item).expanduser().resolve() for item in args.source]
    copied = merge_vaults(target, sources)
    print(f"Merged {copied} notes into {target}")
    print("Reindex using: python -m kb.indexer")


if __name__ == "__main__":
    main()
