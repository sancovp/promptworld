"""agent_profiles — the name and the picture a user gave an agent, kept over the roster's own.

One profile is `{"display_name", "avatar_ext"}` under the agent's alias; the picture is a file beside the records,
`avatars/<alias>.<ext>`. The page sends a picture as a data URL.
"""
from __future__ import annotations

import base64
import re
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import settings
import store

# image mime -> file extension we accept for an uploaded avatar
_MIME_EXT = {
    "image/png": "png",
    "image/jpeg": "jpg",
    "image/jpg": "jpg",
    "image/gif": "gif",
    "image/webp": "webp",
    "image/svg+xml": "svg",
}
_EXTENSIONS = set(_MIME_EXT.values()) | {"jpeg"}
MAX_AVATAR_BYTES = 2_000_000  # ~2MB decoded cap (avatars are small; reject anything larger)
_ALIAS_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")  # the alias is also a filename component → jail it


# --------------------------------------------------------------------------- paths
def profiles_path() -> Path:
    return settings.data_root() / "agent_profiles.json"


def avatars_dir() -> Path:
    """The directory holding avatar image files (one per alias)."""
    d = settings.data_root() / "avatars"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _safe_alias(alias: str) -> str:
    alias = (alias or "").strip()
    if not _ALIAS_RE.match(alias):
        raise ValueError(f"invalid alias: {alias!r}")
    return alias


# --------------------------------------------------------------------------- profiles
def get_profile(path: Path, alias: str) -> Dict[str, Any]:
    """The stored profile for an alias (display_name + avatar_ext, both possibly None). Never
    raises for a missing alias — returns the empty default."""
    alias = _safe_alias(alias)
    rec = store.read(path).get(alias) or {}
    return {
        "alias": alias,
        "display_name": rec.get("display_name") or None,
        "avatar_ext": rec.get("avatar_ext") or None,
    }


def set_profile(
    path: Path,
    alias: str,
    display_name: Any = ...,  # sentinel: only update if provided
    avatar_ext: Any = ...,
) -> Dict[str, Any]:
    """Merge-update a profile. Pass ``display_name``/``avatar_ext`` to change them (None clears);
    omit a field to leave it unchanged. Returns the fresh stored profile."""
    alias = _safe_alias(alias)
    with store.changing(path) as data:
        rec = data.setdefault(alias, {})
        if display_name is not ...:
            rec["display_name"] = display_name.strip() or None if isinstance(display_name, str) else None
        if avatar_ext is not ...:
            rec["avatar_ext"] = avatar_ext or None
    return get_profile(path, alias)


# --------------------------------------------------------------------------- avatar files
def _decode_data_url(data_url: str) -> Tuple[bytes, str]:
    """Decode a ``data:image/<t>;base64,<...>`` URL → (bytes, ext). Raises ValueError on a
    non-image / malformed / oversized payload."""
    if not isinstance(data_url, str) or not data_url.startswith("data:"):
        raise ValueError("avatar must be a data: URL (data:image/<type>;base64,<...>)")
    try:
        header, b64 = data_url.split(",", 1)
    except ValueError:
        raise ValueError("malformed data URL")
    mime = header[5:].split(";", 1)[0].strip().lower()  # strip 'data:' .. ';base64'
    ext = _MIME_EXT.get(mime)
    if ext is None:
        raise ValueError(f"unsupported image type: {mime!r}")
    # cheap size guard BEFORE decoding the whole thing
    if len(b64) > (MAX_AVATAR_BYTES * 4) // 3 + 1024:
        raise ValueError("avatar too large")
    try:
        raw = base64.b64decode(b64, validate=False)
    except Exception:
        raise ValueError("avatar is not valid base64")
    if len(raw) > MAX_AVATAR_BYTES:
        raise ValueError(f"avatar too large ({len(raw)} bytes; max {MAX_AVATAR_BYTES})")
    if not raw:
        raise ValueError("empty avatar")
    return raw, ext


def _existing_avatar(adir: Path, alias: str) -> Optional[Path]:
    for ext in sorted(_EXTENSIONS):
        p = adir / f"{alias}.{ext}"
        if p.exists():
            return p
    return None


def avatar_file(adir: Path, alias: str) -> Optional[Path]:
    """The avatar image file for an alias (any supported extension), or None."""
    return _existing_avatar(adir, _safe_alias(alias))


def save_avatar(adir: Path, profiles: Path, alias: str, data_url: str) -> Dict[str, Any]:
    """Decode a data-URL avatar, write ``avatars/<alias>.<ext>`` (removing any prior one of a
    different extension), record the ext in the profile, and return the fresh profile."""
    alias = _safe_alias(alias)
    raw, ext = _decode_data_url(data_url)
    adir.mkdir(parents=True, exist_ok=True)
    # drop any prior avatar of a different ext so only ONE file per alias exists
    prior = _existing_avatar(adir, alias)
    if prior is not None and prior.name != f"{alias}.{ext}":
        try:
            prior.unlink()
        except OSError:
            pass
    (adir / f"{alias}.{ext}").write_bytes(raw)
    return set_profile(profiles, alias, avatar_ext=ext)


def clear_avatar(adir: Path, profiles: Path, alias: str) -> Dict[str, Any]:
    """Delete the avatar file (if any) and clear its profile record."""
    alias = _safe_alias(alias)
    prior = _existing_avatar(adir, alias)
    if prior is not None:
        try:
            prior.unlink()
        except OSError:
            pass
    return set_profile(profiles, alias, avatar_ext=None)


__all__ = [
    "profiles_path",
    "avatars_dir",
    "get_profile",
    "set_profile",
    "save_avatar",
    "clear_avatar",
    "avatar_file",
    "MAX_AVATAR_BYTES",
]
