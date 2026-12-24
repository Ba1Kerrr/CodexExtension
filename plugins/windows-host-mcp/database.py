import json
import sqlite3
from contextlib import closing
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent
SQL = {"postgresql", "mysql", "mariadb", "sqlite", "mssql", "oracle"}
DEFAULT_PORT = {"postgresql": 5432, "mysql": 3306, "mariadb": 3306,
                "mssql": 1433, "oracle": 1521, "mongodb": 27017, "redis": 6379}


def profiles():
    path = ROOT / "connections.json"
    return json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}


def get_profile(name):
    config = profiles().get(name)
    if not config or not config.get("enabled", True):
        raise ValueError("Database profile is missing or disabled")
    return config


def password(config):
    name = config.get("password_env")
    if not name:
        return None
    value = dotenv_values(ROOT / ".env", interpolate=False).get(name)
    if value is None:
        raise ValueError(f"Set {name} in .env")
    return value


def connect(config):
    engine = config["engine"]
    if engine == "sqlite":
        path = (ROOT / config["path"]).resolve()
        return sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=5)

    host = config["host"]
    port = int(config.get("port") or DEFAULT_PORT[engine])
    db = config.get("database")
    user = config.get("username") or None
    secret = password(config)
    tls = config.get("tls", False)

    if engine == "postgresql":
        import psycopg
        return psycopg.connect(host=host, port=port, dbname=db, user=user,
                               password=secret, connect_timeout=5,
                               sslmode="verify-full" if tls else "prefer",
                               options="-c statement_timeout=25000")
    if engine in {"mysql", "mariadb"}:
        import pymysql
        return pymysql.connect(host=host, port=port, database=db, user=user,
                               password=secret or "", connect_timeout=5,
                               read_timeout=25, write_timeout=25,
                               ssl_verify_cert=tls, ssl_verify_identity=tls)
    if engine == "mssql":
        import pyodbc

        def field(name, value):
            return name + "={" + str(value).replace("}", "}}") + "}"

        installed = pyodbc.drivers()
        driver = config.get("driver") or next(
            (name for name in ("ODBC Driver 18 for SQL Server", "ODBC Driver 17 for SQL Server")
             if name in installed), None)
        if driver not in installed:
            raise ValueError("Install Microsoft ODBC Driver 17 or 18 for SQL Server")
        settings = [field("DRIVER", driver),
                    field("SERVER", f"tcp:{host},{port}")]
        if db:
            settings.append(field("DATABASE", db))
        settings.extend(["Encrypt=yes", "TrustServerCertificate=" +
                         ("yes" if config.get("trust_server_certificate") else "no")])
        settings.extend([field("UID", user), field("PWD", secret or "")] if user
                        else ["Trusted_Connection=yes"])
        connection = pyodbc.connect(";".join(settings), timeout=5)
        connection.timeout = 25
        return connection
    if engine == "oracle":
        import oracledb
        params = oracledb.ConnectParams(
            host=host, port=port, service_name=db, protocol="tcps" if tls else "tcp",
            tcp_connect_timeout=5,
        )
        connection = oracledb.connect(user=user, password=secret, params=params)
        connection.call_timeout = 25000
        return connection
    if engine == "mongodb":
        from pymongo import MongoClient
        return MongoClient(host, port, username=user, password=secret, tls=tls,
                           authSource=config.get("auth_source", "admin"),
                           serverSelectionTimeoutMS=5000, timeoutMS=25000)
    if engine == "redis":
        from redis import Redis
        return Redis(host=host, port=port, db=int(db or 0), username=user, password=secret,
                     ssl=tls, socket_connect_timeout=5, socket_timeout=25)
    raise ValueError("Unsupported database engine")


def sql(config, statement, params, limit):
    with closing(connect(config)) as connection, closing(connection.cursor()) as cursor:
        if config["engine"] == "sqlite":
            import time
            deadline = time.monotonic() + 25
            connection.set_progress_handler(lambda: int(time.monotonic() > deadline), 1000)
        if params:
            cursor.execute(statement, params)
        else:
            cursor.execute(statement)
        sets = []
        while True:
            if cursor.description:
                rows = cursor.fetchmany(limit + 1)
                sets.append({"columns": [column[0] for column in cursor.description],
                             "rows": [list(row) for row in rows[:limit]],
                             "truncated": len(rows) > limit})
            else:
                sets.append({"affected_rows": cursor.rowcount})
            if config["engine"] not in {"mssql", "mysql", "mariadb", "postgresql"}:
                break
            if not cursor.nextset():
                break
            if len(sets) >= 16:
                raise ValueError("Too many result sets")
        connection.commit()
        return sets


def nosql(config, command):
    with closing(connect(config)) as connection:
        if config["engine"] == "redis":
            return connection.execute_command(*command)
        from bson import json_util
        return json.loads(json_util.dumps(connection[config["database"]].command(
            json_util.loads(json.dumps(command)))))
