"""Command line entry for ``python3 -m greyline_hub`` and the ``greyline-hub`` launcher."""

from __future__ import annotations

import argparse
import logging
import shutil
import sys
from pathlib import Path

from greyline_hub import __version__
from greyline_hub.config import ConfigError, discover_config, load_config
from greyline_hub.hub import Service, run_check
from greyline_hub.paths import user_config_path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="greyline-hub",
        description="Serve Greyline Hub dashboard pages, or write them into a folder.",
    )
    parser.add_argument("--config", help="path to config.json (default: ./config.json)")
    parser.add_argument("--host", help="override server.host")
    parser.add_argument("--port", type=int, help="override server.port")
    parser.add_argument("--base-path", help="override server.base_path, for example /greyline")
    parser.add_argument("--publish", metavar="DIR", help="also write the site into DIR")
    parser.add_argument("--no-serve", action="store_true", help="do not listen on a port")
    parser.add_argument("--no-publish", action="store_true", help="do not write the publish folder")
    parser.add_argument("--check", action="store_true", help="fetch the feeds once and print a summary")
    parser.add_argument("--version", action="version", version=f"greyline-hub {__version__}")
    return parser.parse_args(argv)


def apply_overrides(cfg: dict, args: argparse.Namespace) -> dict:
    if args.host:
        cfg["server"]["host"] = args.host
    if args.port is not None:
        if not 0 <= args.port <= 65535:
            raise ConfigError("--port must be from 0 to 65535")
        cfg["server"]["port"] = args.port
    if args.base_path is not None:
        from greyline_hub.config import normalize_base_path

        cfg["server"]["base_path"] = normalize_base_path(args.base_path)
    if args.publish:
        cfg["publish"]["enabled"] = True
        cfg["publish"]["directory"] = args.publish
    if args.no_publish:
        cfg["publish"]["enabled"] = False
    if args.no_serve:
        cfg["server"]["enabled"] = False
    if not cfg["server"]["enabled"] and not cfg["publish"]["enabled"]:
        raise ConfigError("nothing to do: remove --no-serve, or pass --publish DIR")
    return cfg


def materialize_user_config(example: Path) -> Path:
    """Copy the example into ~/.config/greyline-hub on first run. Not used by postinst."""
    dest = user_config_path()
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.is_file():
        shutil.copyfile(example, dest)
    return dest


def main(argv: list[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    if raw and raw[0] in {"idle", "kiosk", "tray"}:
        command = raw[0]
        rest = raw[1:]
        if command == "idle":
            from greyline_hub.linux_idle import main as run
        elif command == "kiosk":
            from greyline_hub.linux_kiosk import main as run
        else:
            from greyline_hub.linux_tray import main as run
        return run(rest)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )
    args = parse_args(None if argv is None else raw)
    try:
        cfg, path, used_example = discover_config(args.config)
        cfg = apply_overrides(cfg, args)
    except ConfigError as exc:
        print(f"greyline-hub: {exc}", file=sys.stderr)
        return 2
    from greyline_hub.logsetup import configure_logging

    if used_example and not args.config and not (Path.cwd() / "config.json").is_file():
        created = materialize_user_config(Path(path))
        cfg, path, used_example = load_config(created)
    log_path = configure_logging(cfg)
    if log_path is not None:
        logging.getLogger("greyline").info("log file %s", log_path)
    if used_example and not args.check:
        logging.getLogger("greyline").warning(
            "using %s — copy it to config.json to keep local edits",
            path,
        )
    if args.check:
        return run_check(cfg)
    station = cfg["station_resolved"]
    logging.getLogger("greyline").info(
        "Greyline Hub %s  %s %s",
        __version__,
        station["callsign"],
        station["grid"],
    )
    Service(cfg, path).run()
    return 0
