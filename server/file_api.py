"""file_api — the workbench's files, and nothing outside the workspace.

Every path asked for is resolved under the workspace's root, links followed, and refused when what it comes to lies
outside: `../`, an address from the disk's root and a link that leads out alike. The root is given to each function.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict

import settings

# folders the tree leaves out: an instance's own records and what tools make, too much to show and nothing to edit
SKIP_DIRS = {
    ".promptworld", "node_modules", ".git", "dist", "__pycache__", ".venv", "venv",
    ".mypy_cache", ".pytest_cache", ".vite", ".idea", ".cache",
}
MAX_FILE_BYTES = 1_000_000   # a larger file is neither listed nor read
MAX_DEPTH = 12


class Changed(Exception):
    """The file is no longer what it was when it was read."""


class PathJailError(Exception):
    """Raised when a requested path resolves outside the workspace root."""


def resolve_workspace_root(instance: Path) -> Path:
    """The folder the workbench shows: the `workspace` setting, else the instance itself, whose files are its agents."""
    return Path(settings.get("workspace") or instance).expanduser().resolve()


def jail_resolve(root: Path, rel: str) -> Path:
    """The real path `rel` comes to under `root`, whether or not anything is there yet. PathJailError when it lies outside,
    or is no path."""
    root = root.resolve()
    if rel is None:
        raise PathJailError("path required")
    if "\x00" in rel:
        raise PathJailError("invalid path")
    rel_clean = rel.strip()
    candidate = root if rel_clean in ("", ".", "./") else (root / rel_clean)
    real = candidate.resolve()
    if real != root and root not in real.parents:
        raise PathJailError(f"path escapes workspace: {rel!r}")
    return real


def the_thing_itself(root: Path, rel: str) -> Path:
    """The path of what stands at `rel` itself, for moving or deleting it: a link is the link, never what it leads to. The
    folder it stands in is judged as any path is."""
    named = Path((rel or "").strip())
    if named.name in ("", ".", ".."):
        return jail_resolve(root, rel)
    return jail_resolve(root, str(named.parent)) / named.name


def build_tree(root: Path) -> Dict[str, Any]:
    """The workspace's folders and files, each path from the root. A link is left out, since it may lead out or around."""
    root = root.resolve()

    def walk(d: Path, depth: int):
        out = []
        try:
            children = sorted(d.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))
        except (PermissionError, OSError):
            return out
        for child in children:
            if child.is_symlink():
                continue
            name = child.name
            try:
                rel = str(child.relative_to(root))
            except ValueError:
                continue
            if child.is_dir():
                if name in SKIP_DIRS:
                    continue
                node: Dict[str, Any] = {"name": name, "path": rel, "type": "dir"}
                node["children"] = [] if depth >= MAX_DEPTH else walk(child, depth + 1)
                out.append(node)
            elif child.is_file():
                try:
                    size = child.stat().st_size
                except OSError:
                    continue
                if size > MAX_FILE_BYTES:
                    continue
                out.append({"name": name, "path": rel, "type": "file", "size": size})
        return out

    return {"root": str(root), "tree": walk(root, 0)}


def read_file(root: Path, rel: str) -> Dict[str, Any]:
    """A text file's content. ValueError for one that is not text or is too large."""
    real = jail_resolve(root, rel)
    if not real.exists() or not real.is_file():
        raise FileNotFoundError(rel)
    size = real.stat().st_size
    if size > MAX_FILE_BYTES:
        raise ValueError(f"file too large ({size} bytes)")
    data = real.read_bytes()
    if b"\x00" in data[:4096]:
        raise ValueError("binary file")
    return {"path": rel, "content": data.decode("utf-8", errors="replace"), "size": size}


def write_file(root: Path, rel: str, content: str, new: bool = False, was: Any = None) -> Dict[str, Any]:
    """Writes a text file, making the folders it stands in. FileExistsError for a `new` one where something stands, and
    Changed where `was`, the text it had when it was read, is given and it has another now; both leave it as it is."""
    real = jail_resolve(root, rel)
    if real == root.resolve():
        raise PathJailError("cannot write the workspace root itself")
    real.parent.mkdir(parents=True, exist_ok=True)
    text = content if isinstance(content, str) else str(content)
    if was is not None and real.is_file() and real.read_bytes().decode("utf-8", errors="replace") != was:
        raise Changed(rel)
    with open(real, "x" if new else "w", encoding="utf-8", newline="") as file:   # its line endings are the text's own
        file.write(text)
    return {"ok": True, "path": rel, "bytes": len(text.encode("utf-8"))}


def make_dir(root: Path, rel: str) -> Dict[str, Any]:
    """Makes a folder; one that is there is left as it is."""
    real = jail_resolve(root, rel)
    if real == root.resolve():
        raise PathJailError("cannot create the workspace root itself")
    real.mkdir(parents=True, exist_ok=True)
    return {"ok": True, "path": rel, "type": "dir"}


def rename_path(root: Path, src: str, dst: str) -> Dict[str, Any]:
    """Moves a file or folder. FileExistsError when something stands at `dst`."""
    real_src = the_thing_itself(root, src)
    real_dst = the_thing_itself(root, dst)
    if real_src == root.resolve() or real_dst == root.resolve():
        raise PathJailError("cannot rename the workspace root itself")
    if not os.path.lexists(real_src):
        raise FileNotFoundError(src)
    if os.path.lexists(real_dst):
        raise FileExistsError(dst)
    real_dst.parent.mkdir(parents=True, exist_ok=True)
    real_src.rename(real_dst)
    return {"ok": True, "from": src, "to": dst}


def delete_path(root: Path, rel: str) -> Dict[str, Any]:
    """Deletes a file, or a folder with all that is in it."""
    import shutil

    real = the_thing_itself(root, rel)
    if real == root.resolve():
        raise PathJailError("cannot delete the workspace root itself")
    if not os.path.lexists(real):
        raise FileNotFoundError(rel)
    if real.is_dir() and not real.is_symlink():
        shutil.rmtree(real)
        kind = "dir"
    else:
        real.unlink()
        kind = "file"
    return {"ok": True, "path": rel, "type": kind}
