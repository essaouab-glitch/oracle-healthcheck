"""Command line: python -m healthcheck run [--config FILE] [--target NAME] [--output-dir DIR]."""

import argparse
import sys
from pathlib import Path

from .alerts import emit_alerts
from .config import load_config
from .credentials import configure_password, get_password
from .exceptions import HealthCheckError
from .logging_config import setup_logging
from .report_html import load_report, write_html
from .runner import run_checks, write_report
from .scheduler import MIN_INTERVAL_SECONDS, StopScheduler, run_forever


def _authentication_failed(report: dict) -> bool:
    """True when the connection was refused for an authentication reason."""
    for result in report.get("results", []):
        details = result.get("details") if isinstance(result, dict) else None
        if isinstance(details, dict) and details.get("category") == "authentication failed":
            return True
    return False


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="healthcheck")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="run every enabled indicator once")
    run.add_argument("--config", default="config/healthcheck.toml")
    run.add_argument("--target")
    run.add_argument("--output-dir")
    run.add_argument("--interval", type=int, help="repeat every N seconds until Ctrl+C")
    run.add_argument("--max-runs", type=int, help="with --interval, stop after N runs")
    render = sub.add_parser("render", help="rebuild the HTML report from a JSON report")
    render.add_argument("json_file")
    render.add_argument("--output-dir")
    configure = sub.add_parser(
        "configure", help="store the monitoring password in a private .env file"
    )
    configure.add_argument("--config", default="config/healthcheck.toml")
    configure.add_argument("--target")
    args = parser.parse_args(argv)
    if args.command == "run":
        if args.interval is not None and args.interval < MIN_INTERVAL_SECONDS:
            parser.error(f"--interval must be {MIN_INTERVAL_SECONDS} seconds or more")
        if args.max_runs is not None and (args.interval is None or args.max_runs < 1):
            parser.error("--max-runs needs --interval and a value of 1 or more")
    if args.command == "render":
        try:
            report = load_report(args.json_file)
            html_path = write_html(report, args.output_dir or Path(args.json_file).parent)
        except HealthCheckError as error:
            print(f"ERROR: {error}")
            return 3
        print(f"html={html_path}")
        return 0
    if args.command == "configure":
        try:
            target = load_config(args.config).get_target(args.target)
            path = configure_password(target.password_env)
        except HealthCheckError as error:
            print(f"ERROR: {error}")
            return 3
        print(f"Password stored in {path} (file mode 0600).")
        return 0
    try:
        config = load_config(args.config)
        setup_logging(config.general.log_level)
        target = config.get_target(args.target)
        password = get_password(target.password_env)
    except HealthCheckError as error:
        print(f"ERROR: {error}")
        return 3
    directory = args.output_dir or config.general.report_dir

    def run_once() -> int:
        report = run_checks(config, target, password)
        path = write_report(report, directory)
        try:
            html_path = write_html(report, directory)
        except (HealthCheckError, OSError):
            html_path = "(not written)"
        for r in report["results"]:
            value = "" if r["value"] is None else f" = {r['value']} {r['unit']}"
            print(f"[{r['status']:<8}] {r['indicator_id']} {r['name']}{value} {r['message']}".rstrip())
        emit_alerts(report)
        print(f"exit_code={report['exit_code']} duration_ms={report['duration_ms']} report={path} html={html_path}")
        if args.interval is not None and _authentication_failed(report):
            raise StopScheduler(report["exit_code"])
        return report["exit_code"]

    if args.interval is None:
        return run_once()
    return run_forever(run_once, args.interval, args.max_runs)


if __name__ == "__main__":
    sys.exit(main())
