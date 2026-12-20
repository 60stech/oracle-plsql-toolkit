#!/usr/bin/env python3
"""Mock tests for oracle_mcp_server.py — no Oracle DB, no credentials.

Run: python3 -m unittest mcp/test_oracle_mcp_server.py  (from repo root)
 or: python3 mcp/test_oracle_mcp_server.py
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oracle_mcp_server import (  # noqa: E402
    GateError, MockConnection, OracleMCP, handle, normalise_sql, sql_hash)


def make_server(**kw):
    conns = {}
    def connect(role):
        conns[role] = MockConnection(role)
        return conns[role]
    return OracleMCP(connect=connect, **kw), conns


class ReadPath(unittest.TestCase):
    def test_identity_and_query(self):
        srv, _ = make_server()
        self.assertEqual(srv.oracle_identity({})["identity"][0]["CURRENT_USER"],
                         "MOCK_RO")
        res = srv.oracle_query_readonly({"sql": "SELECT n FROM t WHERE x = :x",
                                         "binds": {"x": 1}, "max_rows": 2})
        self.assertEqual(res["row_count"], 2)
        self.assertTrue(res["truncated"])

    def test_readonly_rejects_writes_and_multi(self):
        srv, _ = make_server()
        for bad in ("DELETE FROM t", "SELECT 1 FROM DUAL; DROP TABLE t",
                    "SELECT 1 FROM DUAL -- comment", "GRANT SELECT ON t TO x"):
            with self.assertRaises(GateError):
                srv.oracle_query_readonly({"sql": bad})

    def test_semicolon_in_string_literal_ok(self):
        self.assertEqual(normalise_sql("SELECT ';' FROM DUAL;"),
                         "SELECT ';' FROM DUAL")

    def test_explain_and_compile_and_spatial(self):
        srv, _ = make_server()
        self.assertIn("Plan hash", srv.oracle_explain_plan(
            {"sql": "SELECT n FROM t"})["plan"][0])
        self.assertEqual(srv.oracle_compile_check(
            {"object_name": "pkg_demo"})["object"], "PKG_DEMO")
        with self.assertRaises(GateError):
            srv.oracle_spatial_validate({"table": "t; DROP TABLE x",
                                         "geometry_column": "geom"})
        out = srv.oracle_spatial_validate({"table": "parcels",
                                           "geometry_column": "geom"})
        self.assertEqual(out["table"], "PARCELS")


class WriteGate(unittest.TestCase):
    def test_dml_full_gate(self):
        srv, conns = make_server()
        req = srv.oracle_dml_request({
            "sql": "UPDATE emp SET sal = sal * 1.1 WHERE dept = :d",
            "binds": {"d": 10},
            "dry_run_select": "SELECT * FROM emp WHERE dept = :d",
            "rollback_plan": "CTAS snapshot emp_bak before; restore on failure"})
        self.assertEqual(req["dry_run"]["affected_rows"], 3)
        with self.assertRaises(GateError):  # wrong confirmation
            srv.oracle_dml_execute({"change_id": req["change_id"],
                                    "confirmation": "go ahead"})
        done = srv.oracle_dml_execute({
            "change_id": req["change_id"],
            "confirmation": f"EXECUTE {req['change_id']} {req['sql_hash']}"})
        self.assertTrue(done["executed"])
        self.assertFalse(done["committed"])
        with self.assertRaises(GateError):  # execute once only
            srv.oracle_dml_execute({
                "change_id": req["change_id"],
                "confirmation": f"EXECUTE {req['change_id']} {req['sql_hash']}"})
        with self.assertRaises(GateError):  # commit gate
            srv.oracle_commit({"change_id": req["change_id"],
                               "confirmation": "yes"})
        srv.oracle_commit({"change_id": req["change_id"],
                           "confirmation": f"COMMIT {req['change_id']}"})
        self.assertEqual(conns["rw"].commits, 1)

    def test_dml_requires_dry_run_and_rollback(self):
        srv, _ = make_server()
        with self.assertRaises(GateError):
            srv.oracle_dml_request({"sql": "DELETE FROM t WHERE id = 1",
                                    "rollback_plan": "x"})
        with self.assertRaises(GateError):
            srv.oracle_dml_request({"sql": "DELETE FROM t WHERE id = 1",
                                    "dry_run_select": "SELECT * FROM t WHERE id = 1"})

    def test_destructive_ddl_needs_object_name(self):
        srv, _ = make_server()
        with self.assertRaises(GateError):
            srv.oracle_ddl_request({"sql": "DROP TABLE old_t",
                                    "rollback_plan": "not reversible; expdp taken"})
        req = srv.oracle_ddl_request({"sql": "DROP TABLE old_t",
                                      "object_name": "old_t",
                                      "rollback_plan": "not reversible; expdp taken"})
        self.assertTrue(req["destructive"])
        with self.assertRaises(GateError):
            srv.oracle_ddl_execute({
                "change_id": req["change_id"],
                "confirmation": f"EXECUTE {req['change_id']} {req['sql_hash']}"})
        done = srv.oracle_ddl_execute({
            "change_id": req["change_id"],
            "confirmation": f"EXECUTE {req['change_id']} {req['sql_hash']} OLD_T"})
        self.assertTrue(done["committed"])  # DDL implicit commit

    def test_rollback_path(self):
        srv, conns = make_server()
        req = srv.oracle_dml_request({
            "sql": "INSERT INTO t VALUES (:v)", "binds": {"v": 1},
            "dry_run_select": "SELECT * FROM t WHERE 1 = 0",
            "rollback_plan": "transaction rollback before commit"})
        srv.oracle_dml_execute({
            "change_id": req["change_id"],
            "confirmation": f"EXECUTE {req['change_id']} {sql_hash(req['sql'])}"})
        srv.oracle_rollback({"change_id": req["change_id"]})
        self.assertEqual(conns["rw"].rollbacks, 1)


class ProtocolAndAudit(unittest.TestCase):
    def test_jsonrpc_flow(self):
        srv, _ = make_server()
        init = handle(srv, {"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(init["result"]["serverInfo"]["version"], "0.6.0")
        self.assertIsNone(handle(srv, {"method": "notifications/initialized"}))
        tools = handle(srv, {"id": 2, "method": "tools/list"})
        names = {t["name"] for t in tools["result"]["tools"]}
        self.assertIn("oracle_dml_request", names)
        call = handle(srv, {"id": 3, "method": "tools/call", "params": {
            "name": "oracle_query_readonly",
            "arguments": {"sql": "DROP TABLE t"}}})
        self.assertTrue(call["result"]["isError"])

    def test_audit_log_no_bind_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "audit.jsonl")
            srv, _ = make_server(audit_path=path)
            srv.oracle_query_readonly({"sql": "SELECT n FROM t WHERE x = :x",
                                       "binds": {"x": "secret-value"}})
            text = open(path, encoding="utf-8").read()
            self.assertIn("query_readonly", text)
            self.assertNotIn("secret-value", text)
            json.loads(text.strip())


if __name__ == "__main__":
    unittest.main(verbosity=2)
