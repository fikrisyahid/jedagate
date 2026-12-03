from __future__ import annotations

import datetime
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PYPROJECT = ROOT / "pyproject.toml"
ISS_FILE = ROOT / "installer" / "jedagate.iss"
CHANGELOG = ROOT / "CHANGELOG.md"

VALID_LABELS = {"breaking", "feature", "fix", "chore", "docs"}


def read_current_version() -> str:
    text = PYPROJECT.read_text(encoding="utf-8")
    match = re.search(r'^version\s*=\s*"(\d+\.\d+\.\d+)"', text, re.MULTILINE)
    if not match:
        raise RuntimeError("Could not find version in pyproject.toml")
    return match.group(1)


def bump_version(current: str, labels: set[str]) -> str:
    major, minor, patch = (int(x) for x in current.split("."))
    if "breaking" in labels:
        return f"{major + 1}.0.0"
    if "feature" in labels:
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def extract_changelog_entry(body: str, fallback_title: str) -> str:
    if not body:
        return fallback_title.strip()
    match = re.search(r"##\s*Changelog\s*\r?\n(.*?)(?=\r?\n##\s|\Z)", body, re.DOTALL | re.IGNORECASE)
    if not match:
        return fallback_title.strip()
    lines = [
        line.strip()
        for line in match.group(1).splitlines()
        if line.strip() and not line.strip().startswith("<!--")
    ]
    return " ".join(lines) if lines else fallback_title.strip()


def get_last_tag_date() -> str | None:
    res = subprocess.run(
        ["git", "tag", "--sort=-creatordate"],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    tags = [t.strip() for t in res.stdout.splitlines() if t.strip()]
    if not tags:
        return None
    date_res = subprocess.run(
        ["git", "log", "-1", "--format=%cI", tags[0]],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    return date_res.stdout.strip() or None


def fetch_merged_prs(since_iso: str | None) -> list[dict]:
    res = subprocess.run(
        [
            "gh",
            "pr",
            "list",
            "--base",
            "staging",
            "--state",
            "merged",
            "--limit",
            "100",
            "--json",
            "number,title,body,labels,mergedAt,headRefName,isCrossRepository",
        ],
        capture_output=True,
        text=True,
        check=True,
        cwd=ROOT,
    )
    prs = [pr for pr in json.loads(res.stdout) if (pr.get("headRefName") or "") != "main"]
    if not since_iso:
        return prs
    since_dt = datetime.datetime.fromisoformat(since_iso.replace("Z", "+00:00"))
    filtered = []
    for pr in prs:
        merged_at = pr.get("mergedAt")
        if merged_at:
            pr_dt = datetime.datetime.fromisoformat(merged_at.replace("Z", "+00:00"))
            if pr_dt > since_dt:
                filtered.append(pr)
    return filtered


def update_version_files(new_version: str) -> None:
    py_text = PYPROJECT.read_text(encoding="utf-8")
    py_text = re.sub(
        r'^(version\s*=\s*")\d+\.\d+\.\d+(")',
        rf"\g<1>{new_version}\g<2>",
        py_text,
        count=1,
        flags=re.MULTILINE,
    )
    PYPROJECT.write_text(py_text, encoding="utf-8")

    if ISS_FILE.exists():
        iss_text = ISS_FILE.read_text(encoding="utf-8")
        iss_text = re.sub(
            r'^(#define\s+MyAppVersion\s+")\d+\.\d+\.\d+(")',
            rf"\g<1>{new_version}\g<2>",
            iss_text,
            count=1,
            flags=re.MULTILINE,
        )
        ISS_FILE.write_text(iss_text, encoding="utf-8")


def update_changelog(new_version: str, entries: list[str]) -> None:
    today = datetime.date.today().isoformat()
    bullet_lines = "\n".join(f"- {entry}" for entry in entries)
    new_section = f"## v{new_version} ({today})\n\n{bullet_lines}\n\n"

    if CHANGELOG.exists():
        existing = CHANGELOG.read_text(encoding="utf-8")
        if existing.startswith("# Changelog"):
            header, _, rest = existing.partition("\n")
            updated = f"{header}\n\n{new_section}{rest.lstrip()}"
        else:
            updated = f"# Changelog\n\n{new_section}{existing}"
    else:
        updated = f"# Changelog\n\n{new_section}"

    CHANGELOG.write_text(updated, encoding="utf-8")


def cleanup_merged_branches(prs: list[dict]) -> None:
    protected = {"main", "staging"}
    seen: set[str] = set()
    for pr in prs:
        if pr.get("isCrossRepository", True):
            continue
        branch = (pr.get("headRefName") or "").strip()
        if not branch or branch in protected or branch in seen:
            continue
        seen.add(branch)
        res = subprocess.run(
            ["git", "push", "origin", "--delete", branch],
            capture_output=True,
            text=True,
            cwd=ROOT,
        )
        if res.returncode == 0:
            print(f"Deleted merged branch: {branch}")


def main() -> int:
    current = read_current_version()
    since_iso = get_last_tag_date()
    prs = fetch_merged_prs(since_iso)

    if not prs:
        print("No merged PRs found in staging since the last release.")
        return 1

    labels: set[str] = set()
    entries: list[str] = []
    for pr in prs:
        pr_labels = {lbl["name"].lower() for lbl in pr.get("labels", [])}
        labels |= pr_labels & VALID_LABELS
        text = extract_changelog_entry(pr.get("body") or "", pr.get("title") or "")
        entries.append(f"{text} (#{pr['number']})")

    new_version = bump_version(current, labels)
    update_version_files(new_version)
    update_changelog(new_version, entries)
    cleanup_merged_branches(prs)

    print(f"Prepared release v{new_version} from {len(prs)} PR(s).")
    github_output = os.environ.get("GITHUB_OUTPUT")
    if github_output:
        with open(github_output, "a", encoding="utf-8") as f:
            f.write(f"new_version={new_version}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
