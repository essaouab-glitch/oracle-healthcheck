"""Exceptions raised by the health-check tool.

Every message must be safe to log: it never contains a password, and it never
embeds the raw text of a driver or database error.
"""


class HealthCheckError(Exception):
    """Base class of all errors raised on purpose by this tool."""


class ConfigError(HealthCheckError):
    """The configuration file is missing, unreadable or invalid."""


class CredentialsError(HealthCheckError):
    """A password is missing, or the credentials file cannot be used safely."""


class DatabaseConnectionError(HealthCheckError):
    """The connection to an Oracle target failed.

    code            Oracle or driver error code such as ORA-01017, or None.
    auth_failure    True when retrying would only count another failed login.
    """

    def __init__(self, message, code=None, auth_failure=False):
        super().__init__(message)
        self.code = code
        self.auth_failure = auth_failure


class QueryError(HealthCheckError):
    """A read-only query was refused or failed (code is an Oracle code or None)."""

    def __init__(self, message, code=None):
        super().__init__(message)
        self.code = code
