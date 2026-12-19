"""Command line: python -m healthcheck run [--config FILE] [--target NAME] [--output-dir DIR]."""

import argparse
import sys

from .config import load_config
from .credentials import get_password
from .exceptions import HealthCheckError
from .logging_config import setup_logging
from .runner import run_checks, write_report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="healthcheck")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="run every enabled indicator once")
    run.add_argument("--config", default="config/healthcheck.toml")
    run.add_argument("--target")
    run.add_argument("--output-dir")
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
        setup_logging(config.general.log_level)
        target = config.get_target(args.target)
        password = get_password(target.password_env)
    except HealthCheckError as error:
        print(f"ERROR: {error}")
        return 3
    report = run_checks(config, target, password)
    path = write_report(report, args.output_dir or config.general.report_dir)
    for r in report["results"]:
        value = "" if r["value"] is None else f" = {r['value']} {r['unit']}"
        print(f"[{r['status']:<8}] {r['indicator_id']} {r['name']}{value} {r['message']}".rstrip())
    print(f"exit_code={report['exit_code']} duration_ms={report['duration_ms']} report={path}")
    return report["exit_code"]


if __name__ == "__main__":
    sys.exit(main())
