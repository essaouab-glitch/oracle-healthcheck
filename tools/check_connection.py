"""Diagnostic: open one connection to the configured target and run SELECT 1.

Usage (from the project root):
    python tools/check_connection.py [config_path] [target_name]

The password is read by healthcheck.credentials and is never printed. Exit code: 0 when
the connection and the query work, 1 on any handled error. After an authentication
failure do not run it again and again: each wrong attempt counts against the account limit.
"""

import sys

from healthcheck.config import load_config
from healthcheck.credentials import get_password
from healthcheck.database import connect, fetch_all
from healthcheck.exceptions import DatabaseConnectionError, HealthCheckError
from healthcheck.logging_config import setup_logging


def main(argv: list[str]) -> int:
    config_path = argv[1] if len(argv) > 1 else "config/healthcheck.toml"
    target_name = argv[2] if len(argv) > 2 else None
    try:
        config = load_config(config_path)
        setup_logging(config.general.log_level)
        target = config.get_target(target_name)
        password = get_password(target.password_env)
        with connect(
            target,
            password,
            config.general.connect_timeout_seconds,
            config.general.query_timeout_seconds,
        ) as session:
            rows = fetch_all(session, "SELECT 1 AS ok FROM dual")
            print(
                f"target={target.name} user={target.user} "
                f"connect_ms={session.connect_ms:.1f} select1={rows[0]['ok']}"
            )
    except DatabaseConnectionError as error:
        print(f"CONNECTION FAILED: {error}")
        if error.auth_failure:
            print("Authentication problem: do NOT retry; check the account and the password.")
        return 1
    except HealthCheckError as error:
        print(f"ERROR: {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
