#!/usr/bin/env python3
import argparse
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
EXTRACTOR = ROOT / "tools" / "extract_taskmaster_tasks.py"
TASKS_JSON = ROOT / "taskmaster_tasks.json"

def run(cmd: List[str], check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=check)

def gh_available() -> bool:
    try:
        cp = run(["gh", "--version"])
        return cp.returncode == 0
    except Exception:
        return False

def gh_repo() -> Optional[str]:
    cp = run(["gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"])
    if cp.returncode != 0:
        return None
    return cp.stdout.strip()

def ensure_tasks_json(verbose: bool = True) -> None:
    if TASKS_JSON.exists():
        return
    if verbose:
        print("No taskmaster_tasks.json found. Running extractor...")
    cp = run([sys.executable, str(EXTRACTOR)])
    if cp.returncode != 0:
        print("ERROR: Failed to extract tasks", file=sys.stderr)
        print(cp.stderr, file=sys.stderr)
        sys.exit(1)
    if verbose:
        print(cp.stdout)

def load_tasks() -> List[Dict]:
    with TASKS_JSON.open("r", encoding="utf-8") as f:
        return json.load(f)

def strip_md(text: str) -> str:
    # Remove common bold/italic markers and trim
    t = re.sub(r"[*_`]+", "", text).strip()
    # Collapse multiple spaces
    t = re.sub(r"\s+", " ", t)
    return t

def infer_labels(task: Dict) -> List[str]:
    section = (task.get("section") or "").lower()
    file = (task.get("file") or "").lower()
    labels = {"taskmaster"}

    def has(any_of: List[str]) -> bool:
        return any(s in section for s in any_of)

    # Area mapping
    if "websdr" in file or has(["websdr", "ui", "waterfall", "next.js", "frontend", "dashboard", "spectrum", "controls", "panel", "component", "webgl", "leaflet", "map"]):
        labels.add("area:ui")
    elif "s2s" in file or has(["s2s", "emotion", "agent", "stress", "panic", "voice", "whisper", "openai"]):
        labels.add("area:s2s")
    elif has(["audio", "elevenlabs", "noise", "transcription", "speech"]):
        labels.add("area:audio")
    elif has(["database", "postgres", "timescale", "prisma"]):
        labels.add("area:database")
    elif has(["security", "auth", "jwt", "compliance", "privacy", "nextauth"]):
        labels.add("area:security")
    elif has(["deploy", "docker", "compose", "redis", "krakensdr", "performance", "pwa"]):
        labels.add("area:devops")
    elif has(["mobile", "responsive", "pwa", "touch", "gesture"]):
        labels.add("area:mobile")
    elif has(["test", "playwright", "jest", "testing", "load"]):
        labels.add("area:testing")
    elif has(["doc", "guide", "documentation", "manual", "tutorial"]):
        labels.add("area:docs")
    else:
        labels.add("area:core")

    # Phase label
    m = re.search(r"phase\s*([0-9]+)", section)
    if m:
        labels.add(f"phase:{m.group(1)}")
    else:
        labels.add("phase:unassigned")

    return sorted(labels)

def ensure_labels(labels: List[str], quiet: bool = False) -> None:
    # Fetch existing labels
    cp = run(["gh", "label", "list", "--limit", "1000", "--json", "name", "-q", ".[].name"])
    existing = set(cp.stdout.strip().splitlines()) if cp.returncode == 0 else set()
    for lab in labels:
        if lab in existing:
            continue
        # Try to create; ignore failures (race or permissions)
        args = ["gh", "label", "create", lab, "--description", f"Auto-created for Taskmaster label: {lab}", "-c", "#0366d6"]
        cp2 = run(args)
        if cp2.returncode != 0 and not quiet:
            # print warning but proceed
            print(f"Warning: failed to create label '{lab}': {cp2.stderr.strip()}", file=sys.stderr)

def issue_exists(unique_key: str) -> bool:
    # Check by title search
    search = f"Taskmaster [{unique_key}] in:title"
    cp = run(["gh", "issue", "list", "--state", "all", "--search", search, "--limit", "1", "--json", "number"])
    if cp.returncode != 0:
        return False
    try:
        data = json.loads(cp.stdout.strip() or "[]")
        return bool(data)
    except json.JSONDecodeError:
        return False

def create_issue(title: str, body: str, labels: List[str], dry_run: bool = False) -> Tuple[bool, Optional[int], str]:
    if dry_run:
        print(f"[DRY-RUN] Would create issue: {title}")
        print(f"[DRY-RUN] Labels: {', '.join(labels)}")
        return True, None, ""
    cmd = ["gh", "issue", "create", "--title", title, "--body", body]
    for lab in labels:
        cmd += ["--label", lab]
    cp = run(cmd)
    if cp.returncode != 0:
        return False, None, cp.stderr.strip()
    # Attempt to parse number from output URL (ends with /issues/123)
    url = cp.stdout.strip().splitlines()[-1].strip()
    m = re.search(r"/issues/(\d+)\b", url)
    num = int(m.group(1)) if m else None
    return True, num, url

def build_issue_content(task: Dict, repo: str) -> Tuple[str, str, List[str], str]:
    unique_key = f"{task['file']}:{task['line']}"
    clean_title = strip_md(task["title"])
    title = f"Taskmaster [{unique_key}] {clean_title}"

    section = task.get("section") or ""
    file = task.get("file") or ""
    done = task.get("done", False)

    body_lines = []
    body_lines.append(f"Source: `{file}:{task['line']}`")
    body_lines.append(f"Section: {section}")
    body_lines.append("")
    body_lines.append("Task:")
    body_lines.append(f"- [ ] {task['title']}")
    body_lines.append("")
    body_lines.append("<details><summary>Taskmaster Metadata</summary>")
    body_lines.append("")
    body_lines.append(f"- Taskmaster-ID: `{unique_key}`")
    body_lines.append(f"- Completed in TODO: {'Yes' if done else 'No'}")
    body_lines.append(f"- Repo: `{repo}`")
    body_lines.append("")
    body_lines.append("</details>")

    body = "\n".join(body_lines)
    labels = infer_labels(task)
    return title, body, labels, unique_key

def main() -> int:
    ap = argparse.ArgumentParser(description="Create GitHub issues from Taskmaster TODO lists using GH CLI.")
    ap.add_argument("--dry-run", action="store_true", help="Preview issues without creating them")
    ap.add_argument("--limit", type=int, default=0, help="Limit number of issues to create (0 = no limit)")
    ap.add_argument("--create-labels", action="store_true", help="Create missing labels before posting")
    args = ap.parse_args()

    if not gh_available():
        print("ERROR: GitHub CLI (gh) is not available on PATH.", file=sys.stderr)
        return 2

    repo = gh_repo()
    if not repo:
        print("ERROR: Not in a GitHub repo or cannot detect repo via gh.", file=sys.stderr)
        return 2
    print(f"Target repository: {repo}")

    ensure_tasks_json()
    tasks = load_tasks()
    open_tasks = [t for t in tasks if not t.get("done")]
    print(f"Loaded {len(tasks)} tasks; open tasks: {len(open_tasks)}")

    # Optionally create labels
    if args.create_labels:
        all_labels = set()
        for t in open_tasks:
            for lab in infer_labels(t):
                all_labels.add(lab)
        print(f"Ensuring {len(all_labels)} labels exist...")
        ensure_labels(sorted(all_labels), quiet=True)

    created = 0
    skipped = 0
    failures = 0

    for idx, t in enumerate(open_tasks, start=1):
        title, body, labels, key = build_issue_content(t, repo)

        if issue_exists(key):
            skipped += 1
            print(f"[{idx}] Skip existing: {key}")
            continue

        ok, num, info = create_issue(title, body, labels, dry_run=args.dry_run)
        if ok:
            created += 1
            suffix = f"#{num}" if num is not None else info
            print(f"[{idx}] Created: {title} {suffix}")
        else:
            failures += 1
            print(f"[{idx}] FAILED to create: {title}\n  Reason: {info}", file=sys.stderr)

        if args.limit and created >= args.limit:
            print(f"Limit reached ({args.limit}); stopping.")
            break

    print("\nSummary")
    print(f"- Created: {created}")
    print(f"- Skipped (already existed): {skipped}")
    print(f"- Failures: {failures}")
    return 0 if failures == 0 else 1

if __name__ == "__main__":
    sys.exit(main())