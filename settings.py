"""settings — the one place PromptWorld's configuration is read.

A setting is an environment variable, else a line of the instance's `promptworld.json`, else the default beside it here.
Everything particular to one use stands there: nothing else in the program names a person, a machine or a path of one.
`TABLE` is the whole list; `python3 -m settings` from the application's folder prints it with what each is set to, a
secret only as set or not set.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent
FILE_NAME = "promptworld.json"

# name -> (environment variables, the first that is set wins; default; what it is)
TABLE: Dict[str, tuple] = {
    "model": (("PROMPTWORLD_MODEL", "DEFAULT_CLAUDE_CODE_MODEL"), None,
              "the model of every agent's turn; unset: the provider's own default below, or Claude Code's with no provider"),
    "base_url": (("PROMPTWORLD_BASE_URL", "ANTHROPIC_BASE_URL"), "https://api.minimax.io/anthropic",
                 "the provider's address, one that speaks Anthropic's protocol; used only with a token"),
    "token": (("PROMPTWORLD_TOKEN", "ANTHROPIC_AUTH_TOKEN", "MINIMAX_API_KEY"), None,
              "the provider's key; without one the turns use the login Claude Code already has"),
    "turn_seconds": (("PROMPTWORLD_TURN_SECONDS",), 600, "how long one turn may take before it is ended"),
    "claude": (("PROMPTWORLD_CLAUDE",), None,
               "the Claude Code the turns run; unset: the newer of the one on the path and the one the Agent SDK brings"),
    "host": (("PROMPTWORLD_HOST",), "127.0.0.1", "the address the server listens on; any other than this machine's own needs a key"),
    "port": (("PORT",), 3858, "the port the server listens on"),
    "key": (("PROMPTWORLD_KEY",), None, "the key every request gives once set; needed when others can reach the address"),
    "workspace": (("PROMPTWORLD_WORKSPACE",), None, "the folder the file workbench shows; unset: the instance's folder"),
    "data": (("PROMPTWORLD_DATA",), None, "where profiles, layouts, specs, papers and schedules are kept; unset: the instance's .promptworld/"),
    "tome": (("SKILLTOME_CONFIG",), None, "the configuration of the tome the agents wield (SkillTome's `tome.config.json`)"),
    "plugins": (("PROMPTWORLD_PLUGINS",), None,
                "the Claude Code plugins the agents load: {alias or \"*\": [folders]}; from the environment, folders for every agent"),
    "tools": ((), None,
              "the tool servers (MCP) the agents have: {alias or \"*\": {name: {\"command\", \"args\", \"env\"} or {\"type\", \"url\", \"headers\"}}}; "
              "a value `$NAME` in `env` or `headers` is read from the environment, so no key stands in the file"),
}
SECRET = {"token", "key"}
PROVIDER_MODEL = "MiniMax-M4[1m]"   # the default provider's model; `[1m]` has Claude Code use its whole context

# the plugins an agent loads when nothing names them, found beside the application in a checkout that holds them
BESIDE = {"*": ["base/paia-base-kit/plugin"], "ceo": ["base/skilltome/plugin"],
          "cave_team": ["application/cave-teams/plugin"]}


def instance() -> Path:
    """The folder of the instance served: the lead, its wizards and their configuration."""
    return Path(os.environ.get("PROMPTWORLD_DIR") or ROOT).resolve()


def _file() -> Dict[str, Any]:
    path = Path(os.environ.get("PROMPTWORLD_CONFIG") or instance() / FILE_NAME)
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} is not a table of settings")
    unknown = sorted(k for k in data if not k.startswith("_") and k not in TABLE)
    if unknown:
        raise ValueError(f"{path} names settings there are none of: {', '.join(unknown)}; there are: {', '.join(TABLE)}")
    return data


def get(name: str) -> Any:
    """One setting, in the kind of its default."""
    variables, default, _ = TABLE[name]
    value = next((os.environ[v] for v in variables if os.environ.get(v)), None)
    if value is None:
        value = _file().get(name, default)
    return int(value) if isinstance(default, int) and value is not None else value


def data_dir() -> Path:
    """The folder this instance writes its own records to."""
    return Path(get("data") or instance() / ".promptworld").expanduser().resolve()


def data_root() -> Path:
    """That folder, made when it is not there."""
    root = data_dir()
    root.mkdir(parents=True, exist_ok=True)
    return root


def provider() -> Dict[str, Optional[str]]:
    """What a turn's Claude Code is given: the environment that points it at the provider, and its model. With no token
    neither names a provider, so the turn uses the login Claude Code already has."""
    token = get("token")
    if not token:
        return {"env": {}, "model": get("model")}
    return {"env": {"ANTHROPIC_BASE_URL": get("base_url"), "ANTHROPIC_AUTH_TOKEN": token},
            "model": get("model") or PROVIDER_MODEL}


_ANSWERED: Dict[str, tuple] = {}


def _version(program: str) -> tuple:
    """A Claude Code's version, in numbers; none for one that does not answer, which is asked again the next time, since a
    busy machine may only have been slow."""
    if not program or program in _ANSWERED:
        return _ANSWERED.get(program, ())
    try:
        said = subprocess.run([program, "--version"], capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL)
        found = re.match(r"(\d+)\.(\d+)\.(\d+)", said.stdout.strip()) if said.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return ()
    if not found:
        return ()
    return _ANSWERED.setdefault(program, tuple(int(n) for n in found.groups()))


def _brought() -> Optional[str]:
    """The Claude Code the Agent SDK brings, where it brings one."""
    import claude_agent_sdk

    program = Path(claude_agent_sdk.__file__).parent / "_bundled" / "claude"
    return str(program) if program.is_file() else None


def claude() -> Optional[str]:
    """The Claude Code to run, or None for the one the Agent SDK brings."""
    if get("claude"):
        return str(Path(get("claude")).expanduser())
    here = shutil.which("claude")
    return here if here and _version(here) > _version(_brought() or "") else None


def claude_version() -> tuple:
    """The version of the Claude Code the turns run, in numbers; none when it does not answer."""
    return _version(claude() or _brought() or shutil.which("claude") or "")


def tool_servers(folders: List[Path]) -> Dict[str, Dict[str, Any]]:
    """The tool servers (MCP) these folders name, an agent's own or a plugin's: in `.mcp.json`, or in a plugin's manifest.
    Where two have one name the first stands. `${CLAUDE_PLUGIN_ROOT}` is the plugin's folder, as Claude Code has it."""
    found: Dict[str, Dict[str, Any]] = {}
    for folder in folders:
        for file in (folder / ".mcp.json", folder / ".claude-plugin" / "plugin.json"):
            if not file.is_file():
                continue
            try:
                held = json.loads(file.read_text(encoding="utf-8").replace("${CLAUDE_PLUGIN_ROOT}", json.dumps(str(folder))[1:-1]))
                named = held.get("mcpServers", held if file.name == ".mcp.json" else {})
                named = json.loads((folder / named).read_text(encoding="utf-8")).get("mcpServers", {}) if isinstance(named, str) else named
                found = {**named, **found}
            except (OSError, ValueError, AttributeError, TypeError) as err:
                raise ValueError(f"the tool servers of {file} cannot be read: {err}") from None
    return found


def plugins(alias: str) -> List[Path]:
    """The plugin folders one agent loads: what is set for every agent (`*`) and for it, else what stands beside the
    application in a checkout. A folder that is not a plugin is left out."""
    alias = alias.split("@")[0]   # an agent at work in a team run is `<its alias>@<the run>`
    named = os.environ.get("PROMPTWORLD_PLUGINS")
    table = {"*": named.split(os.pathsep)} if named else _file().get("plugins")
    if table is None:
        table = {who: [ROOT.parents[1] / p for p in found] for who, found in BESIDE.items()}
    folders = [Path(p).expanduser() for who in ("*", alias) for p in table.get(who, [])]
    return [p.resolve() for p in dict.fromkeys(folders)
            if (p / ".claude-plugin" / "plugin.json").is_file() or (p / "skills").is_dir()]


def tools(alias: str) -> Dict[str, Dict[str, Any]]:
    """The tool servers one agent has: those of every agent (`*`) and its own. One whose command is not on this machine, or
    whose `$NAME` is not in the environment, is left out, so an instance made for a machine that has it stands on one that has
    not; `tools_missing` says which."""
    return {name: server for name, server in _tools(alias).items() if server is not None}


def tools_missing(alias: str) -> List[str]:
    """The tool servers named for an agent that cannot be had here."""
    return [name for name, server in _tools(alias).items() if server is None]


def _tools(alias: str) -> Dict[str, Optional[Dict[str, Any]]]:
    table, found = _file().get("tools") or {}, {}
    for who in ("*", alias.split("@")[0]):
        for name, server in (table.get(who) or {}).items():
            if not isinstance(server, dict) or not (server.get("command") or server.get("url")):
                raise ValueError(f"the tool server {name!r} has neither a `command` nor a `url`")
            server, here = dict(server), bool(server.get("url") or shutil.which(str(server["command"])))
            for part in ("env", "headers"):
                if part in server:
                    server[part] = {k: os.environ.get(v[1:]) if str(v).startswith("$") else v for k, v in server[part].items()}
                    here = here and None not in server[part].values()
            found[name] = server if here else None
    return found


def main() -> None:
    for name, (variables, _, what) in TABLE.items():
        value = plugins("ceo") if name == "plugins" else sorted(tools("ceo")) if name == "tools" else get(name)
        shown = ("set" if value else "not set") if name in SECRET else value
        print(f"{name:13} {shown!s:40} {' or '.join(variables)}\n{'':13} {what}")


if __name__ == "__main__":
    main()
