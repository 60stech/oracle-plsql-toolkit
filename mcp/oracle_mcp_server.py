#!/usr/bin/env python3
"""Oracle MCP server (60s Tech oracle-plsql-toolkit v0.6.0).

Local stdio MCP server for Oracle Database, bundled as loose source.
Preferred transport is Oracle's official SQLcl MCP Server (`sql -mcp`);
this Python server is the approved fallback when SQLcl is unavailable.

Safety model (see docs/mcp-oracle.md and checklists/mcp-ddl-dml.md):
- Two connections from environment variables only, never from the repo:
  ORACLE_RO_USER / ORACLE_RO_PASSWORD / ORACLE_RO_DSN   (SELECT only)
  ORACLE_RW_USER / ORACLE_RW_PASSWORD / ORACLE_RW_DSN   (least privilege)
- Reads run on the RO connection with a row cap and call timeout.
- DDL/DML is never a direct tool: `oracle_dml_request` / `oracle_ddl_request`
  register a pending change (dry-run + rollback plan required) and return a
  change id + SQL hash. Execution needs a separate call whose confirmation
  string repeats that id and hash; destructive DDL also needs the object
  name repeated. DML stays uncommitted until `oracle_commit` is called.
- Multi-statement input and statement types outside each tool's allowlist
  are rejected server-side. Bind variables only; no string-built SQL from
  caller values (identifiers for Spatial validation are regex-checked).
- Optional append-only JSONL audit log via ORACLE_MCP_AUDIT_LOG (SQL text
  and bind *keys* only, never passwords or bind values).

Dependencies: Python 3.10+ stdlib for the MCP/JSON-RPC layer;
`python-oracledb` is imported lazily only when a real connection opens
(thin mode needs no Oracle Instant Client in many cases). Set
ORACLE_MCP_MOCK=1 for an in-memory fake connection (tests/demos only;
never point it at real credentials).

Register in Claude Code (local/user scope, credentials via env):
  claude mcp add --transport stdio oracle-python \
    --env ORACLE_RO_USER=... --env ORACLE_RO_PASSWORD=... \
    --env ORACLE_RO_DSN=//host:1521/service \
    -- python3 /absolute/path/to/mcp/oracle_mcp_server.py
Prefer a wrapper/keychain so secrets do not sit in shell history.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
import uuid
from dataclasses import dataclass, field

SERVER_NAME = "oracle-python-60stech"
SERVER_VERSION = "0.6.0"
PROTOCOL_VERSION = "2024-11-05"
MAX_ROWS_DEFAULT = 200
MAX_ROWS_HARD = 5000
CALL_TIMEOUT_MS = 30_000

IDENT_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_$#]{0,127}$")
READONLY_START = ("SELECT", "WITH")
DML_START = ("INSERT", "UPDATE", "DELETE", "MERGE")
DDL_START = ("CREATE", "ALTER", "DROP", "TRUNCATE", "COMMENT", "RENAME")
DESTRUCTIVE_RE = re.compile(
    r"^\s*(DROP|TRUNCATE)\b|^\s*ALTER\b[^;]*\bDROP\b", re.IGNORECASE | re.DOTALL
)
FORBIDDEN_ANYWHERE = re.compile(
    r"\b(GRANT|REVOKE)\b|\bALTER\s+SYSTEM\b|\bDBMS_[A-Z_]+\b.*\b(EXEC|RUN)\b",
    re.IGNORECASE | re.DOTALL,
)


class GateError(Exception):
    """Raised when a request violates the MCP safety gate."""


def normalise_sql(sql: str) -> str:
    if not isinstance(sql, str) or not sql.strip():
        raise GateError("sql must be a non-empty string")
    text = sql.strip()
    if text.endswith(";"):
        text = text[:-1].rstrip()
    # Reject multi-statement input: a semicolon outside string literals.
    in_str = False
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "'":
            if in_str and i + 1 < len(text) and text[i + 1] == "'":
                i += 2
                continue
            in_str = not in_str
        elif ch == ";" and not in_str:
            raise GateError("multi-statement SQL is rejected; send one statement")
        i += 1
    if "--" in text or "/*" in text:
        raise GateError("SQL comments are rejected by the gate; send clean SQL")
    return text


def first_keyword(sql: str) -> str:
    m = re.match(r"^\s*\(?\s*([A-Za-z]+)", sql)
    return m.group(1).upper() if m else ""


def check_allowlist(sql: str, allowed: tuple[str, ...], what: str) -> str:
    kw = first_keyword(sql)
    if kw not in allowed:
        raise GateError(f"{what} allows only {'/'.join(allowed)}; got {kw or 'unknown'}")
    if FORBIDDEN_ANYWHERE.search(sql):
        raise GateError("GRANT/REVOKE/ALTER SYSTEM are hard stops through MCP")
    return kw


def sql_hash(sql: str) -> str:
    return hashlib.sha256(sql.encode("utf-8")).hexdigest()[:12]


def check_identifier(value: str, what: str) -> str:
    if not isinstance(value, str) or not IDENT_RE.match(value):
        raise GateError(f"{what} must be a plain Oracle identifier, got {value!r}")
    return value.upper()


@dataclass
class PendingChange:
    change_id: str
    kind: str  # "dml" | "ddl"
    sql: str
    binds: dict
    dry_run: dict
    rollback_plan: str
    destructive: bool
    object_name: str | None
    created_at: float = field(default_factory=time.time)
    executed: bool = False
    committed: bool = False


class OracleMCP:
    """Tool implementations; connection factory injectable for tests."""

    def __init__(self, connect=None, audit_path: str | None = None,
                 max_rows: int = MAX_ROWS_DEFAULT):
        self._connect = connect or self._real_connect
        self._audit_path = audit_path or os.environ.get("ORACLE_MCP_AUDIT_LOG")
        self.max_rows = max(1, min(int(max_rows), MAX_ROWS_HARD))
        self._conns: dict[str, object] = {}
        self.pending: dict[str, PendingChange] = {}

    # -- connections -----------------------------------------------------
    def _real_connect(self, role: str):
        if os.environ.get("ORACLE_MCP_MOCK") == "1":
            return MockConnection(role)
        prefix = "ORACLE_RO" if role == "ro" else "ORACLE_RW"
        user = os.environ.get(f"{prefix}_USER")
        password = os.environ.get(f"{prefix}_PASSWORD")
        dsn = os.environ.get(f"{prefix}_DSN")
        if not (user and password and dsn):
            raise GateError(
                f"{prefix}_USER/{prefix}_PASSWORD/{prefix}_DSN env vars are required "
                "(credentials live outside the repo; see docs/mcp-oracle.md)")
        try:
            import oracledb  # lazy: only for real connections
        except ImportError as exc:
            raise GateError(
                "python-oracledb is not installed; pip install -r mcp/requirements.txt "
                "or use Oracle SQLcl MCP (sql -mcp)") from exc
        conn = oracledb.connect(user=user, password=password, dsn=dsn)
        try:
            conn.call_timeout = CALL_TIMEOUT_MS
        except Exception:
            pass
        return conn

    def conn(self, role: str):
        if role not in self._conns:
            self._conns[role] = self._connect(role)
        return self._conns[role]

    def close(self):
        for c in self._conns.values():
            try:
                c.close()
            except Exception:
                pass
        self._conns.clear()

    # -- audit -----------------------------------------------------------
    def audit(self, event: str, **fields):
        if not self._audit_path:
            return
        record = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "event": event}
        record.update(fields)
        with open(self._audit_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, default=str) + "\n")

    # -- read tools ------------------------------------------------------
    def _query(self, role: str, sql: str, binds: dict | None, max_rows: int):
        cur = self.conn(role).cursor()
        try:
            cur.execute(sql, binds or {})
            cols = [d[0] for d in (cur.description or [])]
            rows = cur.fetchmany(max_rows + 1)
            truncated = len(rows) > max_rows
            out = [dict(zip(cols, [_jsonable(v) for v in row])) for row in rows[:max_rows]]
            return {"columns": cols, "rows": out, "row_count": len(out),
                    "truncated": truncated}
        finally:
            cur.close()

    def oracle_identity(self, _args: dict) -> dict:
        res = self._query(
            "ro",
            "SELECT USER AS current_user, "
            "SYS_CONTEXT('USERENV','CON_NAME') AS container, "
            "SYS_CONTEXT('USERENV','DB_NAME') AS db_name FROM DUAL",
            None, 1)
        version = self._query(
            "ro", "SELECT BANNER AS banner FROM V$VERSION WHERE ROWNUM = 1", None, 1)
        return {"identity": res["rows"], "version": version["rows"],
                "connection": "oracle_ro"}

    def oracle_query_readonly(self, args: dict) -> dict:
        sql = normalise_sql(args.get("sql", ""))
        check_allowlist(sql, READONLY_START, "oracle_query_readonly")
        binds = _binds(args)
        cap = max(1, min(int(args.get("max_rows", self.max_rows)), MAX_ROWS_HARD))
        result = self._query("ro", sql, binds, cap)
        self.audit("query_readonly", sql=sql, bind_keys=sorted(binds),
                   rows=result["row_count"])
        return result

    def oracle_explain_plan(self, args: dict) -> dict:
        sql = normalise_sql(args.get("sql", ""))
        check_allowlist(sql, READONLY_START + DML_START, "oracle_explain_plan")
        binds = _binds(args)
        cur = self.conn("ro").cursor()
        try:
            cur.execute(f"EXPLAIN PLAN FOR {sql}", binds)
            cur.execute(
                "SELECT PLAN_TABLE_OUTPUT AS line FROM TABLE(DBMS_XPLAN.DISPLAY())")
            lines = [r[0] for r in cur.fetchall()]
        finally:
            cur.close()
        return {"plan": lines}

    def oracle_compile_check(self, args: dict) -> dict:
        name = check_identifier(args.get("object_name", ""), "object_name")
        errors = self._query(
            "ro",
            "SELECT NAME, TYPE, LINE, POSITION, TEXT FROM USER_ERRORS "
            "WHERE NAME = :name ORDER BY SEQUENCE",
            {"name": name}, self.max_rows)
        status = self._query(
            "ro",
            "SELECT OBJECT_NAME, OBJECT_TYPE, STATUS FROM USER_OBJECTS "
            "WHERE OBJECT_NAME = :name",
            {"name": name}, self.max_rows)
        return {"object": name, "status": status["rows"], "errors": errors["rows"]}

    def oracle_spatial_validate(self, args: dict) -> dict:
        table = check_identifier(args.get("table", ""), "table")
        geom = check_identifier(args.get("geometry_column", ""), "geometry_column")
        tol = float(args.get("tolerance", 0.005))
        if not (0 < tol < 1):
            raise GateError("tolerance must be between 0 and 1")
        # Identifiers are regex-validated above; tolerance is a bind variable.
        sql = (f"SELECT COUNT(*) AS total, "
               f"SUM(CASE WHEN {geom} IS NULL THEN 1 ELSE 0 END) AS null_geom, "
               f"SUM(CASE WHEN {geom} IS NOT NULL AND "
               f"SDO_GEOM.VALIDATE_GEOMETRY_WITH_CONTEXT({geom}, :tol) <> 'TRUE' "
               f"THEN 1 ELSE 0 END) AS invalid_geom FROM {table}")
        result = self._query("ro", sql, {"tol": tol}, 1)
        return {"table": table, "geometry_column": geom, "tolerance": tol,
                "result": result["rows"]}

    # -- gated write tools ----------------------------------------------
    def _register(self, kind: str, args: dict) -> dict:
        sql = normalise_sql(args.get("sql", ""))
        allowed = DML_START if kind == "dml" else DDL_START
        check_allowlist(sql, allowed, f"oracle_{kind}_request")
        rollback = (args.get("rollback_plan") or "").strip()
        if not rollback:
            raise GateError("rollback_plan is required before execution "
                            "(inverse script, snapshot strategy, or explicit "
                            "'not reversible' acknowledgement)")
        binds = _binds(args)
        dry: dict = {}
        if kind == "dml":
            dry_sql_raw = args.get("dry_run_select")
            if not dry_sql_raw:
                raise GateError("dry_run_select (equivalent SELECT with the same "
                                "predicates) is required for DML")
            dry_sql = normalise_sql(dry_sql_raw)
            check_allowlist(dry_sql, READONLY_START, "dry_run_select")
            counted = self._query(
                "ro", f"SELECT COUNT(*) AS affected FROM ({dry_sql})", binds, 1)
            dry = {"dry_run_select": dry_sql,
                   "affected_rows": counted["rows"][0]["AFFECTED"]
                   if counted["rows"] else None}
            if first_keyword(sql) in ("UPDATE", "DELETE") and not re.search(
                    r"\bWHERE\b", sql, re.IGNORECASE):
                dry["warning"] = ("UPDATE/DELETE without WHERE: destructive, "
                                  "object name must be repeated to execute")
        else:
            dry = {"implicit_commit": True,
                   "note": "Oracle DDL commits implicitly; check USER_OBJECTS/"
                           "USER_ERRORS immediately after execution"}
        destructive = bool(DESTRUCTIVE_RE.search(sql)) or (
            kind == "dml" and first_keyword(sql) in ("UPDATE", "DELETE")
            and not re.search(r"\bWHERE\b", sql, re.IGNORECASE))
        object_name = args.get("object_name")
        if destructive:
            if not object_name:
                raise GateError("destructive change requires object_name")
            object_name = check_identifier(object_name, "object_name")
        change = PendingChange(
            change_id=uuid.uuid4().hex[:8], kind=kind, sql=sql, binds=binds,
            dry_run=dry, rollback_plan=rollback, destructive=destructive,
            object_name=object_name)
        self.pending[change.change_id] = change
        self.audit(f"{kind}_request", change_id=change.change_id, sql=sql,
                   bind_keys=sorted(binds), dry_run=dry, rollback_plan=rollback)
        return {
            "change_id": change.change_id, "kind": kind, "sql": sql,
            "sql_hash": sql_hash(sql), "dry_run": dry,
            "rollback_plan": rollback, "destructive": destructive,
            "next_step": (f"Show the exact SQL to the user. To execute, call "
                          f"oracle_{kind}_execute with confirmation "
                          f"'EXECUTE {change.change_id} {sql_hash(sql)}'"
                          + (f" plus the object name {object_name} repeated"
                             if destructive else "")
                          + ". Generic earlier approval does not cover this SQL."),
        }

    def oracle_dml_request(self, args: dict) -> dict:
        return self._register("dml", args)

    def oracle_ddl_request(self, args: dict) -> dict:
        return self._register("ddl", args)

    def _execute(self, kind: str, args: dict) -> dict:
        change = self.pending.get(args.get("change_id", ""))
        if change is None or change.kind != kind:
            raise GateError("unknown change_id; register the change first with "
                            f"oracle_{kind}_request")
        if change.executed:
            raise GateError("change already executed once; register a new request")
        expected = f"EXECUTE {change.change_id} {sql_hash(change.sql)}"
        confirmation = (args.get("confirmation") or "").strip()
        if change.destructive:
            expected_full = f"{expected} {change.object_name}"
            if confirmation.upper() != expected_full.upper():
                raise GateError(f"destructive change: confirmation must be exactly "
                                f"'{expected_full}' (object name repeated)")
        elif confirmation != expected:
            raise GateError(f"confirmation must be exactly '{expected}'")
        conn = self.conn("rw")
        cur = conn.cursor()
        try:
            cur.execute(change.sql, change.binds)
            rowcount = cur.rowcount
        except Exception:
            if kind == "dml":
                conn.rollback()
            self.audit(f"{kind}_execute_failed", change_id=change.change_id)
            raise
        finally:
            cur.close()
        change.executed = True
        if kind == "ddl":
            change.committed = True  # Oracle DDL implicit commit
        self.audit(f"{kind}_execute", change_id=change.change_id, sql=change.sql,
                   bind_keys=sorted(change.binds), rowcount=rowcount,
                   confirmation=confirmation)
        return {"change_id": change.change_id, "executed": True,
                "rowcount": rowcount, "committed": change.committed,
                "next_step": ("Verify counts/USER_ERRORS/constraints/Spatial, then "
                              "oracle_commit or oracle_rollback"
                              if kind == "dml" else
                              "DDL committed implicitly; verify USER_OBJECTS/"
                              "USER_ERRORS and recompile invalid objects")}

    def oracle_dml_execute(self, args: dict) -> dict:
        return self._execute("dml", args)

    def oracle_ddl_execute(self, args: dict) -> dict:
        return self._execute("ddl", args)

    def oracle_commit(self, args: dict) -> dict:
        change = self.pending.get(args.get("change_id", ""))
        if change is None or not change.executed or change.kind != "dml":
            raise GateError("commit requires an executed pending DML change_id")
        if (args.get("confirmation") or "").strip() != f"COMMIT {change.change_id}":
            raise GateError(f"confirmation must be exactly 'COMMIT {change.change_id}'")
        self.conn("rw").commit()
        change.committed = True
        self.audit("commit", change_id=change.change_id)
        return {"change_id": change.change_id, "committed": True}

    def oracle_rollback(self, args: dict) -> dict:
        change = self.pending.get(args.get("change_id", ""))
        if change is None or change.kind != "dml" or change.committed:
            raise GateError("rollback requires an uncommitted DML change_id")
        self.conn("rw").rollback()
        self.audit("rollback", change_id=change.change_id)
        return {"change_id": change.change_id, "rolled_back": True}


def _binds(args: dict) -> dict:
    binds = args.get("binds") or {}
    if not isinstance(binds, dict):
        raise GateError("binds must be an object of name -> scalar value")
    for key, value in binds.items():
        if not IDENT_RE.match(str(key)):
            raise GateError(f"invalid bind name {key!r}")
        if isinstance(value, (dict, list)):
            raise GateError(f"bind {key} must be a scalar")
    return binds


def _jsonable(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


class MockCursor:
    """In-memory fake for tests/demos (ORACLE_MCP_MOCK=1)."""

    def __init__(self, conn):
        self.conn = conn
        self.description = []
        self.rowcount = -1
        self._rows = []

    def execute(self, sql, binds=None):
        self.conn.executed.append((sql, dict(binds or {})))
        kw = first_keyword(sql)
        upper = sql.upper()
        if "COUNT(*) AS AFFECTED" in upper:
            self.description = [("AFFECTED",)]
            self._rows = [(3,)]
        elif "FROM DUAL" in upper:
            self.description = [("CURRENT_USER",), ("CONTAINER",), ("DB_NAME",)]
            self._rows = [("MOCK_RO", "MOCKPDB", "MOCKDB")]
        elif "V$VERSION" in upper:
            self.description = [("BANNER",)]
            self._rows = [("Oracle Database Mock 23ai",)]
        elif "DBMS_XPLAN" in upper:
            self.description = [("LINE",)]
            self._rows = [("Plan hash value: 0",), ("TABLE ACCESS FULL MOCK",)]
        elif kw in READONLY_START:
            self.description = [("N",)]
            self._rows = [(1,), (2,), (3,)]
        else:
            self.description = []
            self._rows = []
            self.rowcount = 3 if kw in DML_START else 0
        return self

    def fetchmany(self, n):
        rows, self._rows = self._rows[:n], self._rows[n:]
        return rows

    def fetchall(self):
        rows, self._rows = self._rows, []
        return rows

    def close(self):
        pass


class MockConnection:
    def __init__(self, role):
        self.role = role
        self.executed = []
        self.commits = 0
        self.rollbacks = 0

    def cursor(self):
        return MockCursor(self)

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1

    def close(self):
        pass


TOOLS = [
    ("oracle_identity", "Current user/container/version on the RO connection.", {}),
    ("oracle_query_readonly", "SELECT/WITH only on RO connection, binds + row cap.",
     {"sql": {"type": "string"}, "binds": {"type": "object"},
      "max_rows": {"type": "integer"}}, ["sql"]),
    ("oracle_explain_plan", "EXPLAIN PLAN + DBMS_XPLAN output (RO).",
     {"sql": {"type": "string"}, "binds": {"type": "object"}}, ["sql"]),
    ("oracle_compile_check", "USER_OBJECTS status + USER_ERRORS for an object.",
     {"object_name": {"type": "string"}}, ["object_name"]),
    ("oracle_spatial_validate", "Count null/invalid SDO_GEOMETRY in a table (RO).",
     {"table": {"type": "string"}, "geometry_column": {"type": "string"},
      "tolerance": {"type": "number"}}, ["table", "geometry_column"]),
    ("oracle_dml_request", "Register DML: dry-run SELECT + rollback plan required; "
     "returns change_id/hash for the confirmation gate. Does not execute.",
     {"sql": {"type": "string"}, "binds": {"type": "object"},
      "dry_run_select": {"type": "string"}, "rollback_plan": {"type": "string"},
      "object_name": {"type": "string"}}, ["sql", "dry_run_select", "rollback_plan"]),
    ("oracle_dml_execute", "Execute a registered DML once; confirmation must repeat "
     "change_id + SQL hash (plus object name if destructive). Uncommitted.",
     {"change_id": {"type": "string"}, "confirmation": {"type": "string"}},
     ["change_id", "confirmation"]),
    ("oracle_ddl_request", "Register DDL: rollback plan required; implicit-commit "
     "warning; returns change_id/hash. Does not execute.",
     {"sql": {"type": "string"}, "rollback_plan": {"type": "string"},
      "object_name": {"type": "string"}}, ["sql", "rollback_plan"]),
    ("oracle_ddl_execute", "Execute a registered DDL once after exact confirmation.",
     {"change_id": {"type": "string"}, "confirmation": {"type": "string"}},
     ["change_id", "confirmation"]),
    ("oracle_commit", "COMMIT an executed DML change after verification.",
     {"change_id": {"type": "string"}, "confirmation": {"type": "string"}},
     ["change_id", "confirmation"]),
    ("oracle_rollback", "ROLLBACK an uncommitted DML change.",
     {"change_id": {"type": "string"}}, ["change_id"]),
]


def tool_schemas():
    out = []
    for entry in TOOLS:
        name, desc, props = entry[0], entry[1], entry[2]
        required = entry[3] if len(entry) > 3 else []
        out.append({"name": name, "description": desc,
                    "inputSchema": {"type": "object", "properties": props,
                                    "required": required}})
    return out


def handle(server: OracleMCP, msg: dict) -> dict | None:
    method = msg.get("method", "")
    msg_id = msg.get("id")
    params = msg.get("params") or {}
    if method == "initialize":
        result = {"protocolVersion": PROTOCOL_VERSION,
                  "capabilities": {"tools": {}},
                  "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION}}
    elif method.startswith("notifications/"):
        return None
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": tool_schemas()}
    elif method == "tools/call":
        name = params.get("name", "")
        args = params.get("arguments") or {}
        fn = getattr(server, name, None)
        if fn is None or name not in {t[0] for t in TOOLS}:
            return _error(msg_id, -32602, f"unknown tool {name}")
        try:
            payload = fn(args)
            result = {"content": [{"type": "text",
                                   "text": json.dumps(payload, default=str)}],
                      "isError": False}
        except Exception as exc:  # gate errors are tool errors, not crashes
            result = {"content": [{"type": "text", "text": f"ERROR: {exc}"}],
                      "isError": True}
    else:
        return _error(msg_id, -32601, f"unknown method {method}")
    return {"jsonrpc": "2.0", "id": msg_id, "result": result}


def _error(msg_id, code, message):
    return {"jsonrpc": "2.0", "id": msg_id,
            "error": {"code": code, "message": message}}


def main() -> int:
    server = OracleMCP()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        response = handle(server, msg)
        if response is not None:
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()
    server.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
