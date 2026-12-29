"""Starts a PromptWorld instance: `python3 -m server [--dir <instance>] [--host <address>] [--port <number>]`.

What is not given is the instance's setting (`settings.py`). The page answers this machine alone; told to listen where
others reach it, the server asks every request for the instance's key and will not start without one.
"""
import argparse
import logging
import os
import shutil
from pathlib import Path

import settings

from . import keep_to_own_folder

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(name)s] %(levelname)s: %(message)s")


def lay_out(folder: Path) -> None:
    """Makes a new instance in a folder that is empty or not there: the application's agents and skills, to be made one's
    own."""
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        raise SystemExit(f"{folder} is not empty: a new instance is laid out in an empty folder, or one that is not there")
    for part in ("promptgym", "skills"):
        shutil.copytree(settings.ROOT / part, folder / part, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
    print(f"[PromptWorld] a new instance is laid out in {folder}")


def main():
    parser = argparse.ArgumentParser(prog="python3 -m server", description="Starts a PromptWorld instance.")
    parser.add_argument("--dir", help="the instance's folder (default: $PROMPTWORLD_DIR, else this application)")
    parser.add_argument("--new", action="store_true", help="lay a new instance out in --dir first, an empty folder or one not there")
    parser.add_argument("--host", help="the address to listen on (default: this machine alone)")
    parser.add_argument("--port", type=int, help="the port to listen on (default: 3858)")
    args = parser.parse_args()
    if args.new:
        if not args.dir:
            parser.error("--new lays an instance out in the folder --dir names")
        lay_out(Path(args.dir).resolve())
    elif args.dir and not (Path(args.dir) / "promptgym").is_dir():
        parser.error(f"there is no instance in {Path(args.dir).resolve()}; to lay a new one out there, add --new")
    # The settings and every agent's own commands find the instance by this.
    os.environ["PROMPTWORLD_DIR"] = str(Path(args.dir).resolve() if args.dir else settings.instance())
    os.environ["PROMPTWORLD_APP"] = str(settings.ROOT)   # the program's own folder, whatever instance it serves
    os.chdir(os.environ["PROMPTWORLD_DIR"])   # what is looked for nearby, a tome's configuration, is looked for from there
    keep_to_own_folder()
    host, port, key = args.host or settings.get("host"), args.port or settings.get("port"), settings.get("key")

    from .access import must_have_a_key

    refusal = must_have_a_key(host, key)
    if refusal:
        parser.error(refusal)
    if not shutil.which("tmux"):   # CAVE looks for its agents' terminals with it as it starts
        parser.error("tmux is not on the path; the server cannot start without it")

    from .promptworld_agent import PromptWorldAgent
    from .promptworld_server import PromptWorldHTTPServer

    agent = PromptWorldAgent(promptworld_dir=os.environ["PROMPTWORLD_DIR"], port=port)
    server = PromptWorldHTTPServer(cave=agent, port=port, host=host, key=key)
    print(f"[PromptWorld] {agent.promptworld_dir} at http://{'localhost' if host in ('127.0.0.1', '0.0.0.0') else host}:{port}"
          + (" — open it with its key: /?key=…" if key else ""))
    server.run()


if __name__ == "__main__":
    main()
