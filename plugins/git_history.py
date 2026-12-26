"""Set article.modified from substantive git edits.

Compares whitespace-normalized versions of the source Markdown file across its
git history, ignoring metadata-only and whitespace-only commits. If the working
tree has substantive uncommitted changes, uses the current date as the update
date instead. Articles with no substantive change since their initial commit
get no `modified` date.
"""

import datetime
import hashlib
import re
import subprocess
from pathlib import Path
from zoneinfo import ZoneInfo

from pelican.contents import Article
from pelican.plugins.signals import content_object_init

_METADATA_LINE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*:\s")


def _strip_metadata(lines):
    if not lines:
        return lines
    if lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                return lines[i + 1 :]
        return lines
    if _METADATA_LINE_RE.match(lines[0]):
        for i, line in enumerate(lines):
            if not line.strip():
                return lines[i + 1 :]
        return []
    return lines


def normalize(text):
    """Normalize Markdown for semantic comparison.

    - ignores the Pelican/YAML metadata block
    - normalizes line endings
    - collapses whitespace outside fenced code blocks (so prose reflow counts
      as whitespace-only), preserving indentation/spacing inside code fences
    - strips trailing whitespace and collapses blank-line runs
    """
    lines = _strip_metadata(text.replace("\r\n", "\n").replace("\r", "\n").split("\n"))
    out = []
    in_fence = False
    blank_run = 0
    for line in lines:
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            out.append(line.rstrip())
            blank_run = 0
            continue
        if in_fence:
            out.append(line.rstrip())
            blank_run = 0
        else:
            collapsed = " ".join(line.split())
            if collapsed:
                out.append(collapsed)
                blank_run = 0
            else:
                blank_run += 1
                if blank_run == 1:
                    out.append("")
    while out and out[0] == "":
        out.pop(0)
    while out and out[-1] == "":
        out.pop()
    return "\n".join(out)


def _digest(text):
    return hashlib.sha256(normalize(text).encode("utf-8")).hexdigest()


def _git(repo_root, *args):
    return subprocess.run(
        ["git", "-C", str(repo_root), *args],
        capture_output=True,
        check=False,
    )


def _repo_root(path):
    result = _git(path.parent, "rev-parse", "--show-toplevel")
    if result.returncode != 0:
        return None
    root = result.stdout.decode().strip()
    return Path(root) if root else None


def _modified_date(path, now):
    root = _repo_root(path)
    if root is None:
        return None
    try:
        rel = path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return None

    log = _git(root, "log", "--follow", "--format=%H%x1f%aI", "--", rel)
    if log.returncode != 0:
        return None
    commits = []
    for line in log.stdout.decode().splitlines():
        if "\x1f" not in line:
            continue
        commit, date = line.split("\x1f", 1)
        try:
            commits.append((commit, datetime.datetime.fromisoformat(date)))
        except ValueError:
            continue
    if not commits:
        return None  # untracked/new file: no prior publication to compare to

    # Oldest -> newest, hashing each committed version's normalized content.
    versions = []
    for commit, date in reversed(commits):
        blob = _git(root, "show", f"{commit}:{rel}")
        if blob.returncode != 0:
            continue
        versions.append((date, _digest(blob.stdout.decode("utf-8", errors="replace"))))
    if not versions:
        return None

    modified = None
    previous = versions[0][1]  # initial published version
    for date, digest in versions[1:]:
        if digest != previous:
            modified = date  # start of a new substantive version
        previous = digest

    # Treat substantive uncommitted working-tree changes as an update today.
    try:
        working = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return modified
    if _digest(working) != versions[-1][1]:
        modified = now

    return modified


def _article_modified(content):
    if not isinstance(content, Article):
        return
    if getattr(content, "modified", None):
        return
    if not getattr(content, "source_path", None):
        return
    path = Path(content.source_path).resolve()
    if not path.is_file():
        return

    tz_name = content.settings.get("TIMEZONE", "UTC")
    modified = _modified_date(path, datetime.datetime.now(ZoneInfo(tz_name)))
    if modified is not None:
        content.modified = modified


def register():
    content_object_init.connect(_article_modified)
