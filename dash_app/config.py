"""Application configuration helpers."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from urllib.parse import quote_plus

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class SQLServerConfig:
    """Holds connection settings for SQL Server."""

    driver: str
    server: str
    database: str
    username: str | None
    password: str | None
    trusted_connection: bool
    encrypt: bool

    def sqlalchemy_url(self) -> str:
        """Build a SQLAlchemy-compatible connection string."""
        driver_encoded = quote_plus(self.driver)
        query_params = [f"driver={driver_encoded}"]

        if self.trusted_connection:
            query_params.append("trusted_connection=yes")
        if self.encrypt:
            query_params.append("encrypt=yes")

        credentials = ""
        if not self.trusted_connection and self.username:
            safe_username = quote_plus(self.username)
            safe_password = quote_plus(self.password or "")
            credentials = f"{safe_username}:{safe_password}@"

        query = "&".join(query_params)
        return f"mssql+pyodbc://{credentials}{self.server}/{self.database}?{query}"


@lru_cache(maxsize=1)
def load_sql_config() -> SQLServerConfig:
    """Load SQL configuration from environment variables with sensible defaults."""
    driver = os.getenv("MSSQL_DRIVER", "ODBC Driver 17 for SQL Server")
    server = os.getenv("MSSQL_SERVER", "localhost")
    database = os.getenv("MSSQL_DATABASE", "AdventureWorks2022")
    username = os.getenv("MSSQL_USERNAME")
    password = os.getenv("MSSQL_PASSWORD")
    trusted_connection = os.getenv("MSSQL_TRUSTED_CONNECTION", "no").lower() in {"yes", "true", "1"}
    encrypt = os.getenv("MSSQL_ENCRYPT", "no").lower() in {"yes", "true", "1"}

    # When trusted connection is enabled, ignore username/password for safety.
    if trusted_connection:
        username = None
        password = None

    return SQLServerConfig(
        driver=driver,
        server=server,
        database=database,
        username=username,
        password=password,
        trusted_connection=trusted_connection,
        encrypt=encrypt,
    )
