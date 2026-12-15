"""Helper script to extract project-related conversations from a ChatGPT data export."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

KEYWORDS = ("project", "build", "app", "api", "portfolio", "python", "ml", "ai", "automation")


def extract_candidates(export_path: Path, limit: int = 10) -> list[dict]:
    """Scan ChatGPT conversations.json for conversations likely describing projects."""
    raw = json.loads(export_path.read_text(encoding="utf-8"))
    results = []
    for conv in raw:
        title = str(conv.get("title") or "").strip()
        if not title:
            continue
        lower = title.lower()
        if any(word in lower for word in KEYWORDS):
            results.append(
                {
                    "id": f"chatgpt-{conv.get('id', len(results))}"[:40],
                    "title": title,
                    "category": "ChatGPT Project",
                    "status": "Imported from ChatGPT",
                    "featured": True,
                    "summary": f"Project brainstormed and built with ChatGPT: {title}.",
                    "stack": ["Python", "AI & Engineering"],
                    "url": "",
                    "source": "chatgpt-export",
                }
            )
        if len(results) >= limit:
            break
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Import project titles from ChatGPT conversations.json")
    parser.add_argument("export_json", type=Path, help="Path to ChatGPT conversations.json")
    parser.add_argument(
        "--projects-file",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "data" / "projects.json",
    )
    args = parser.parse_args()

    candidates = extract_candidates(args.export_json)
    existing = json.loads(args.projects_file.read_text(encoding="utf-8"))
    existing_ids = {item.get("id") for item in existing}
    added = [item for item in candidates if item["id"] not in existing_ids]

    merged = added + existing
    args.projects_file.write_text(json.dumps(merged, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Added {len(added)} project(s) from ChatGPT export into {args.projects_file}")


if __name__ == "__main__":
    main()
