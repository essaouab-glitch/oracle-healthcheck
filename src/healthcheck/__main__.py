"""Command line: python -m healthcheck run [--config FILE] [--target NAME] [--output-dir DIR]."""

import argparse
import sys
from pathlib import Path

from .config import load_config
from .credentials import get_password
from .exceptions import HealthCheckError
from .logging_config import setup_logging
from .report_html import load_report, write_html
from .runner import run_checks, write_report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="healthcheck")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="run every enabled indicator once")
    run.add_argument("--config", default="config/healthcheck.toml")
    run.add_argument("--target")
    run.add_argument("--output-dir")
    render = sub.add_parser("render", help="rebuild the HTML report from a JSON report")
    render.add_argument("json_file")
    render.add_argument("--output-dir")
    args = parser.parse_args(argv)
    if args.command == "render":
        try:
            report = load_report(args.json_file)
            html_path = write_html(report, args.output_dir or Path(args.json_file).parent)
        except HealthCheckError as error:
            print(f"ERROR: {error}")
            return 3
        print(f"html={html_path}")
        return 0
    try:
        config = load_config(args.config)
        setup_logging(config.general.log_level)
        target = config.get_target(args.target)
        password = get_password(target.password_env)
    except HealthCheckError as error:
        print(f"ERROR: {error}")
        return 3
    report = run_checks(config, target, password)
    directory = args.output_dir or config.general.report_dir
    path = write_report(report, directory)
    try:
        html_path = write_html(report, directory)
    except (HealthCheckError, OSError):
        html_path = "(not written)"
    for r in report["results"]:
        value = "" if r["value"] is None else f" = {r['value']} {r['unit']}"
        print(f"[{r['status']:<8}] {r['indicator_id']} {r['name']}{value} {r['message']}".rstrip())
    print(f"exit_code={report['exit_code']} duration_ms={report['duration_ms']} report={path} html={html_path}")
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
