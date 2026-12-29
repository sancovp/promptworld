"""store — one JSON file of records, changed whole and by one thread at a time.

A schedule, a person and an agent's turn may change the same records at once, so a change reads, changes and writes under
the file's own lock, and the write takes the old file's place in one move. A file that cannot be read is said to be so
and left as it is: read as empty, the next write would take every record away.
"""
from __future__ import annotations

import json
import os
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator

_LOCKS: Dict[str, threading.RLock] = {}
_MAKING = threading.Lock()


def _lock(path: Path) -> threading.RLock:
    with _MAKING:
        return _LOCKS.setdefault(str(Path(path).resolve()), threading.RLock())


def read(path: Path) -> Dict[str, Any]:
    """The records; none when the file is not there."""
    path = Path(path)
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8") or "{}")
        if not isinstance(data, dict):
            raise ValueError("it is not a table of records")
    except ValueError as err:
        raise ValueError(f"{path} cannot be read ({err}); mend it or move it away, and nothing is written over it") from None
    return data


@contextmanager
def changing(path: Path) -> Iterator[Dict[str, Any]]:
    """The records, to be changed inside the `with`; written when it ends, and not when it raises."""
    path = Path(path)
    with _lock(path):
        data = read(path)
        yield data
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_name(path.name + ".part")
        part.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(part, path)
