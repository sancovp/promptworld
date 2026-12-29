"""watch — a file changed by whoever changes it, an agent's own tools or the terminal, is told to every open page.

The workbench's own writes are told by their routes. The rest is found by looking: every two seconds, only while a page is
open, the workspace's files are compared by their time and size with how they stood. Looking needs nothing but Python, and
finds a change on any disk, a container's volume among them. A workspace of more files than `MOST` is not watched while it has
them, and that is said once in the log.
"""
from __future__ import annotations

import logging
import os
import threading
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from .changes import Changes
from .file_api import MAX_DEPTH, SKIP_DIRS

logger = logging.getLogger(__name__)
EVERY = 2.0       # seconds between two looks
MOST = 20_000     # files looked at
AT_ONCE = 50      # paths named in one message; of more it says only that the tree is another


class TooMany(RuntimeError):
    """The workspace holds more files than are looked at."""


def standing(root: Path) -> Dict[str, Tuple[int, int]]:
    """Each file the workbench's tree may show, by its path from the root, with its time and size. Links are passed over, as
    the tree does."""
    found: Dict[str, Tuple[int, int]] = {}

    def look(folder: str, at: str, depth: int) -> None:
        try:
            with os.scandir(folder) as entries:
                for entry in entries:
                    path = f"{at}{entry.name}"
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            if entry.name not in SKIP_DIRS and depth < MAX_DEPTH:
                                look(entry.path, f"{path}/", depth + 1)
                        elif entry.is_file(follow_symlinks=False):
                            state = entry.stat(follow_symlinks=False)
                            found[path] = (state.st_mtime_ns, state.st_size)
                            if len(found) > MOST:
                                raise TooMany(f"{root} holds more than {MOST} files: changes made outside the page are not shown")
                    except FileNotFoundError:   # gone while it was looked at
                        continue
        except OSError:
            return
    look(str(root), "", 0)
    return found


class Watch:
    """Looks at one workspace while someone looks at the page."""

    def __init__(self, root: Path, tell: Callable[[dict], None], anyone: Callable[[], bool], records: Path,
                 changes: Optional[Changes] = None):
        """`tell` takes a message for every page; `anyone` says whether a page is open; `records` is the records' folder,
        which changes at every turn and is nothing to edit; `changes` holds what others changed until it is settled."""
        self.root, self.tell, self.anyone, self.changes = Path(root).resolve(), tell, anyone, changes
        self._records = os.path.relpath(Path(records).resolve(), self.root) + "/"
        self._before: Optional[Dict[str, Tuple[int, int]]] = None
        self._said = False   # that it is too large, once for each time it is
        self._over = threading.Event()

    def look(self) -> List[str]:
        """The files changed, made or gone since the look before; none at the first."""
        now = {p: s for p, s in standing(self.root).items() if not p.startswith(self._records)}
        before, self._before = self._before, now
        if self.changes is not None and self.changes.look(now):
            self.tell({"type": "changes"})
        return [] if before is None else sorted(p for p in now.keys() | before.keys() if now.get(p) != before.get(p))

    def start(self) -> None:
        threading.Thread(target=self._run, daemon=True).start()

    def stop(self) -> None:
        self._over.set()

    def once(self) -> float:
        """One look, and what it found told; gives back the seconds to the next. A workspace too large is looked at again a
        minute later, since it may not stay so."""
        if not self.anyone():
            self._before = None   # a page opened later reads the files as they are then
            return EVERY
        try:
            changed = self.look()
        except TooMany as why:
            if not self._said:
                logger.warning("%s", why)
            self._said, self._before = True, None
            return 30 * EVERY
        self._said = False
        if changed:
            self.tell({"type": "file_changed", "paths": changed if len(changed) <= AT_ONCE else []})
        return EVERY

    def _run(self) -> None:
        if self.changes is not None:   # the texts as they stand when the server starts, whether or not a page is open
            try:
                self.look()
            except TooMany:
                pass   # said when a page is open
        wait = EVERY
        while not self._over.wait(wait):
            wait = self.once()
