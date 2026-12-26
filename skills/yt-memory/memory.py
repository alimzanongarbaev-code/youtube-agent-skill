#!/usr/bin/env python3
"""memory.py - what the user said and how they like things set, kept between sessions.

    python3 memory.py show                             # everything saved so far
    python3 memory.py add "Reply in Kazakh"            # a setting (the default section)
    python3 memory.py add "Channel is about AI" --to notes
    python3 memory.py forget 3                         # drop line 3, as numbered by show
    python3 memory.py where                            # the folder in use, and whether it is backed up

THE STORE. A cloud container is wiped when it goes idle, so a file on its disk is not a memory. The
store is a clone of the user's PRIVATE repo, by default a folder named claude-memory next to this
project. With a git remote there, add and forget commit and push. Without one they still write the
file, and say plainly that it will not survive.

    CLAUDE_MEMORY_DIR=/path    use another folder

WHAT IT REFUSES. It never writes inside this project: the project is public.
"""
import datetime, os, re, subprocess, sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
SECTIONS = {"settings": "## Settings", "notes": "## Notes"}
BLANK = "# Memory\n\n## Settings\n\n## Notes\n"


def store():
    """The private folder. Exits if it would land inside the public project."""
    env = os.environ.get("CLAUDE_MEMORY_DIR")
    path = Path(env).expanduser() if env else PROJECT.parent / "claude-memory"
    path = path.resolve()
    if path == PROJECT or PROJECT in path.parents:
        sys.exit(f"refusing: {path} is inside the public project")
    return path


def git(path, *args):
    return subprocess.run(["git", "-C", str(path), *args], capture_output=True, text=True)


def backed_up(path):
    """True only if the store is its own git repo with a remote, not a folder inside another one."""
    top = git(path, "rev-parse", "--show-toplevel") if path.is_dir() else None
    return bool(top and top.returncode == 0 and Path(top.stdout.strip()).resolve() == path
                and git(path, "remote").stdout.strip())


def refresh(path):
    """Bring in what other sessions saved. Returns an error message, or None."""
    if not backed_up(path):
        return None
    # Two sessions adding a line at the same spot is normal here, not a conflict: keep both.
    attributes = path / ".git/info/attributes"
    attributes.parent.mkdir(exist_ok=True)
    attributes.write_text("memory.md merge=union\n")
    branch = git(path, "branch", "--show-current").stdout.strip()
    if not git(path, "ls-remote", "--heads", "origin", branch).stdout.strip():
        return None  # a new, empty repo
    r = git(path, "fetch", "-q", "origin", branch)
    if r.returncode == 0:
        r = git(path, "merge", "-q", "--no-edit", "FETCH_HEAD")
        if r.returncode:
            git(path, "merge", "--abort")
    return (r.stderr or r.stdout).strip() or "could not merge" if r.returncode else None


def sync(path, files, message):
    """Commit the named files and push them. Returns True only when the remote has them."""
    if not backed_up(path):
        print(f"NOT BACKED UP: saved in {path}, which is lost when a cloud session ends.\n"
              "Clone a private repo there to keep it.")
        return False
    steps = [("add", "-A", "--", *files), ("commit", "-q", "-m", message, "--", *files)]
    if git(path, "status", "--porcelain", "--", *files).stdout.strip():
        for step in steps:
            r = git(path, *step)
            if r.returncode:
                print(f"NOT BACKED UP: git {step[0]} failed: {(r.stderr or r.stdout).strip()}")
                return False
    r = git(path, "push", "-q", "-u", "origin", "HEAD")
    if r.returncode and "rejected" in r.stderr:  # another session pushed first
        if problem := refresh(path):
            print(f"NOT BACKED UP: another session saved too, and the two did not merge: {problem}")
            return False
        r = git(path, "push", "-q", "-u", "origin", "HEAD")
    if r.returncode:
        print(f"NOT BACKED UP: saved and committed here, but the push failed: {r.stderr.strip()}")
        return False
    print("backed up")
    return True


def read(path):
    f = path / "memory.md"
    return f.read_text(encoding="utf-8") if f.exists() else BLANK


def write(path, text):
    path.mkdir(parents=True, exist_ok=True)
    (path / "memory.md").write_text(text, encoding="utf-8")


def items(lines):
    return [i for i, line in enumerate(lines) if line.startswith("- ")]


def add(path, text, section):
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        sys.exit("nothing to save")
    lines = read(path).splitlines()
    if any(re.sub(r" \(\d{4}-\d\d-\d\d\)$", "", lines[i][2:]) == text for i in items(lines)):
        print("already saved")
        return
    head = SECTIONS[section]
    if head not in lines:
        lines += ["", head]
    at = lines.index(head) + 1
    while at < len(lines) and not lines[at].startswith("## "):
        at += 1
    while lines[at - 1] == "":
        at -= 1
    new = [f"- {text} ({datetime.date.today()})"]
    if lines[at - 1] == head:
        new.insert(0, "")
    lines[at:at] = new
    write(path, "\n".join(lines) + "\n")
    print(f"saved to {section}: {text}")


def main():
    a = sys.argv[1:]
    section = "settings"
    if "--to" in a:
        i = a.index("--to")
        section = a[i + 1] if i + 1 < len(a) else ""
        del a[i:i + 2]
        if section not in SECTIONS:
            sys.exit(f"--to takes one of: {', '.join(SECTIONS)}")
    cmd = a[0] if a else ""
    path = store()
    if cmd == "where":
        print(path, "(backed up)" if backed_up(path) else "(NOT backed up)")
        return
    if cmd in ("show", "add", "forget") and (problem := refresh(path)):
        print(f"warning: could not load what other sessions saved: {problem}")
    if cmd == "show":
        n = 0
        for line in read(path).splitlines():
            if line.startswith("- "):
                n += 1
                line = f"{n}. {line[2:]}"
            print(line)
        if not n:
            print("(nothing saved yet)")
    elif cmd == "add" and len(a) == 2:
        add(path, a[1], section)
        sync(path, ["memory.md"], "Update memory")
    elif cmd == "forget" and len(a) == 2 and a[1].isdigit():
        lines = read(path).splitlines()
        found = items(lines)
        n = int(a[1])
        if not 1 <= n <= len(found):
            sys.exit(f"no line {n}; show lists {len(found)}")
        print("forgot:", lines.pop(found[n - 1])[2:])
        write(path, "\n".join(lines) + "\n")
        sync(path, ["memory.md"], "Update memory")
    else:
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
