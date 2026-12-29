"""changes — what others change in the workspace is held as a difference until a person keeps it or puts it back.

Whoever works beside the page changes files with tools of their own: an agent, the terminal, another program. The server keeps
each file as a person last had it, its bytes and its mode, so that such a change can be shown whole, before and after, and undone to
the letter, whether or not the file was open. What a person writes, renames or deletes at the page is settled as it is done. All of
it stands in the memory of the server alone: one that starts anew takes the files as they are then.
"""
from __future__ import annotations

import hashlib
import os
import stat
import tempfile
import threading
from pathlib import Path
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Tuple

from .file_api import the_thing_itself

LARGEST = 200_000         # bytes of a file that is held, and shown
ALL = 40_000_000          # bytes held together; a file that would pass it is not held
NOTHING = "nothing"       # how a path stands where there is nothing
State = Tuple[int, int]


class Moved(Exception):
    """What stands there is no longer what was shown."""


class InTheWay(Exception):
    """The file cannot be brought back, since something else has its place."""


class Held(NamedTuple):
    """A file as a person last had it."""
    data: bytes
    mode: int


def _shown(data: bytes) -> Tuple[Optional[str], str]:
    """The text of these bytes, or why there is none to show."""
    if b"\x00" in data[:4096]:
        return None, "it is no text"
    try:
        return data.decode("utf-8"), ""
    except UnicodeDecodeError:
        return data.decode("utf-8", errors="replace"), "it is not in UTF-8: letters shown as \ufffd are others in the file"


class Changes:
    """The differences of one workspace that nobody has settled."""

    def __init__(self, root: Path, ours: Callable[[str], bool] = lambda path: False):
        """`ours` says of a path that the program itself writes it, which is nothing to be asked about."""
        self.root, self.ours = Path(root).resolve(), ours
        self._stood: Optional[Dict[str, State]] = None       # each file as the last look found it
        self._had: Dict[str, Held] = {}                      # and as a person last had it
        self._waiting: Dict[str, Dict[str, Any]] = {}        # path -> its kind, what was held before, how it stands
        self._size = 0
        self._lock = threading.RLock()

    def _now(self, path: str) -> Tuple[str, Optional[Held]]:
        """How a path stands, in a word that is another once anything of it is, and the file itself where it can be held. A link
        and a folder stand there and are no file of ours to read."""
        try:
            file = the_thing_itself(self.root, path)
            state = os.lstat(file)
        except (FileNotFoundError, NotADirectoryError):
            return NOTHING, None
        except Exception:   # not to be looked at, or no longer inside the workspace
            return "something that cannot be read", None
        by_time = f"{stat.S_IFMT(state.st_mode)} {state.st_ino} {state.st_size} {state.st_mtime_ns}"
        if not stat.S_ISREG(state.st_mode) or state.st_size > LARGEST:
            return by_time, None
        try:
            data = file.read_bytes()
        except OSError:
            return by_time, None
        mode = stat.S_IMODE(state.st_mode)
        return f"{hashlib.sha256(data).hexdigest()} {mode:o}", Held(data, mode)

    def _hold(self, path: str, held: Optional[Held]) -> None:
        """Takes a file as a person last had it; lets it go with None, or where it would be too much."""
        gone = self._had.pop(path, None)
        self._size -= len(gone.data) if gone else 0
        if held is not None and self._size + len(held.data) <= ALL:
            self._had[path] = held
            self._size += len(held.data)

    def look(self, now: Dict[str, State]) -> bool:
        """Takes how the files stand; whether what waits is another than before. The first look only takes the files up."""
        with self._lock:
            first, before, self._stood = self._stood is None, self._stood or {}, dict(now)
            if first:
                for path in now:
                    self._hold(path, self._now(path)[1])
                return False
            was = {p: (w["kind"], w["stands"]) for p, w in self._waiting.items()}
            for path in now.keys() | before.keys():
                if now.get(path) != before.get(path) and not self.ours(path):
                    self._found(path, path in now, path in before)
            return was != {p: (w["kind"], w["stands"]) for p, w in self._waiting.items()}

    def _found(self, path: str, there: bool, was_there: bool) -> None:
        """A file that another made, changed or removed: it waits, or waits no more when it is as the person had it. What it is now
        may be nothing that can be shown; what the person had is held and waits all the same."""
        waits = self._waiting.get(path)
        had = waits["had"] if waits else self._had.get(path)
        stands, held = self._now(path)
        there = there and stands != NOTHING   # it may be gone again since the look
        if had is None and (waits["kind"] != "made" if waits else was_there):   # too large to be held before: nothing to go back to
            return self._hold(path, held)
        if (had is None and not there) or (had is not None and held is not None and had.data == held.data):
            self._waiting.pop(path, None)
            return
        kind = "made" if had is None else "changed" if there else "gone"
        self._waiting[path] = {"kind": kind, "had": had, "stands": stands}

    def list(self) -> List[Dict[str, str]]:
        """What waits, by path, without the texts."""
        with self._lock:
            return [{"path": path, "kind": w["kind"]} for path, w in sorted(self._waiting.items())]

    def one(self, path: str) -> Optional[Dict[str, Any]]:
        """One that waits: each side's text, or in words why it is not shown, and how it `stands`. None when nothing does there."""
        with self._lock:
            waits = self._waiting.get(path)
            if waits is None:
                return None
            stands, held = self._now(path)
            before = _shown(waits["had"].data) if waits["had"] else (None, "")
            if held is not None:
                after = _shown(held.data)
            else:
                after = (None, "" if waits["kind"] == "gone" else f"it is larger than {LARGEST:,} bytes, or cannot be read")
            return {"path": path, "kind": waits["kind"], "stands": stands, "before": before[0], "before_note": before[1],
                    "after": after[0], "after_note": after[1]}

    def done_by_a_person(self, path: str) -> None:
        """A person wrote, renamed or deleted this at the page, a folder with all in it: it is theirs as it stands."""
        with self._lock:
            inside = path.rstrip("/") + "/"
            here = {os.path.relpath(os.path.join(at, name), self.root) for at, _, names in os.walk(self.root / path) for name in names}
            for known in [p for p in {*self._had, *self._waiting, *here, path} if p == path or p.startswith(inside)]:
                self._waiting.pop(known, None)
                self._hold(known, self._now(known)[1])

    def settle(self, path: str, keep: bool, stands: str) -> bool:
        """Keeps a change, or puts the file back as it was, its mode with it. `stands` is what `one` said when the person was
        shown it: Moved when it stands otherwise now, and nothing is done. False when nothing waits there."""
        with self._lock:
            waits = self._waiting.get(path)
            if waits is None:
                return False
            if self._now(path)[0] != stands:
                raise Moved(path)
            if not keep:
                if waits["kind"] == "gone" and stands != NOTHING:
                    raise InTheWay("something else stands there now: move it away first, and the file can be brought back")
                self._put_back(the_thing_itself(self.root, path), waits["had"])
            self.done_by_a_person(path)
            return True

    @staticmethod
    def _put_back(file: Path, had: Optional[Held]) -> None:
        """Lays the held file in its place, whole, or takes away one that was made. It looks for itself at what stands there: only
        a plain file or nothing is replaced, and a link put there meanwhile is never followed."""
        if had is None:
            return file.unlink()
        try:
            file.parent.mkdir(parents=True, exist_ok=True)
        except (FileExistsError, NotADirectoryError):
            raise InTheWay("a file stands where its folder was: move it away first, and the file can be brought back") from None
        if os.path.lexists(file) and not stat.S_ISREG(os.lstat(file).st_mode):
            raise InTheWay("a link or a folder stands there now: move it away first, and the file can be brought back")
        handle, beside = tempfile.mkstemp(dir=file.parent, prefix=f".{file.name}.")
        try:
            with os.fdopen(handle, "wb") as out:
                out.write(had.data)
            os.chmod(beside, had.mode)
            os.replace(beside, file)
        except BaseException:
            os.unlink(beside)
            raise
