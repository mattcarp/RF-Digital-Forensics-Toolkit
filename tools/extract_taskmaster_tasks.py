#!/usr/bin/env python3
import re
import json
import sys
import os
from pathlib import Path
from typing import List, Dict, Any

FILES = [
    "TASKMASTER_TODO.md",
    "TASKMASTER_WEBSDR_TODO.md",
    "TASKMASTER_S2S_TODO.md",
]

def parse_markdown_tasks(path: str) -> List[Dict[str, Any]]:
    tasks: List[Dict[str, Any]] = []
    if not os.path.exists(path):
        print(f"WARNING: missing {path}", file=sys.stderr)
        return tasks
    section_stack: List[str] = []
    in_code = False
    with open(path, "r", encoding="utf-8") as f:
        for i, raw in enumerate(f, start=1):
            line = raw.rstrip("\n")
            stripped = line.strip()
            if stripped.startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            m = re.match(r'^(#{1,6})\s+(.*)$', line)
            if m:
                level = len(m.group(1))
                title = m.group(2).strip()
                while len(section_stack) >= level:
                    section_stack.pop()
                section_stack.append(title)
                continue
            tm = re.match(r'^\s*-\s*\[( |x|X)\]\s*(.+)$', line)
            if tm:
                done = tm.group(1).strip().lower() == "x"
                title = tm.group(2).strip()
                # build a stable id: file:line
                tm_id = f"{path}:{i}"
                tasks.append({
                    "id": tm_id,
                    "file": path,
                    "line": i,
                    "title": title,
                    "done": done,
                    "section": "&#62; ".join(section_stack) if section_stack else ""
                })
    return tasks

def main() -> int:
    all_tasks: List[Dict[str, Any]] = []
    for path in FILES:
        all_tasks.extend(parse_markdown_tasks(path))
    out_path = Path("taskmaster_tasks.json")
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(all_tasks, f, indent=2, ensure_ascii=False)
    open_count = sum(1 for t in all_tasks if not t["done"])
    done_count = sum(1 for t in all_tasks if t["done"])
    print(f"Extracted {len(all_tasks)} tasks -> {out_path}")
    print(f"Open: {open_count} | Completed: {done_count}")
    # Show sample of first 15 open
    print("Sample open tasks:")
    for t in [t for t in all_tasks if not t["done"]][:15]:
        print(f"- [{t['file']}:{t['line']}] {t['title']} (section: {t['section']})")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())