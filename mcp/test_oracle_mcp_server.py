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
    GateError, MockConnection, OracleMCP, handle, load_profiles, normalise_sql, sql_hash)


def make_server(**kw):
    conns = {}
    def connect(profile, role, endpoint=None):
        conns[(profile, role)] = MockConnection(f"{profile}:{role}")
        if profile == "default": conns[role] = conns[(profile, role)]
        return conns[(profile, role)]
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
            "confirmation": f"EXECUTE {req['change_id']} {req['sql_hash']} default"})
        self.assertTrue(done["executed"])
        self.assertFalse(done["committed"])
        with self.assertRaises(GateError):  # execute once only
            srv.oracle_dml_execute({
                "change_id": req["change_id"],
                "confirmation": f"EXECUTE {req['change_id']} {req['sql_hash']} default"})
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
                "confirmation": f"EXECUTE {req['change_id']} {req['sql_hash']} default"})
        done = srv.oracle_ddl_execute({
            "change_id": req["change_id"],
            "confirmation": f"EXECUTE {req['change_id']} {req['sql_hash']} default OLD_T"})
        self.assertTrue(done["committed"])  # DDL implicit commit

    def test_rollback_path(self):
        srv, conns = make_server()
        req = srv.oracle_dml_request({
            "sql": "INSERT INTO t VALUES (:v)", "binds": {"v": 1},
            "dry_run_select": "SELECT * FROM t WHERE 1 = 0",
            "rollback_plan": "transaction rollback before commit"})
        srv.oracle_dml_execute({
            "change_id": req["change_id"],
            "confirmation": f"EXECUTE {req['change_id']} {sql_hash(req['sql'])} default"})
        srv.oracle_rollback({"change_id": req["change_id"]})
        self.assertEqual(conns["rw"].rollbacks, 1)


class ProtocolAndAudit(unittest.TestCase):
    def test_jsonrpc_flow(self):
        srv, _ = make_server()
        init = handle(srv, {"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(init["result"]["serverInfo"]["version"], "0.7.0")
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


class MultiProfile(unittest.TestCase):
    CFG = {"ORACLE_PROFILES_JSON": json.dumps({
        "default_profile": "dev",
        "profiles": {
            "dev": {"environment": "dev",
                    "ro": {"host": "10.0.0.1", "port": 1521, "service": "DEVDB",
                           "user": "ro_dev", "password_env": "DEV_RO_PW"},
                    "rw": {"host": "10.0.0.1", "port": 1521, "service": "DEVDB",
                           "user": "rw_dev", "password_env": "DEV_RW_PW"}},
            "prod": {"environment": "prod",
                     "ro": {"host": "10.0.0.2", "port": 1522, "service": "PRODDB",
                            "user": "ro_prod", "password_env": "PROD_RO_PW"},
                     "rw": {"host": "10.0.0.2", "port": 1522, "service": "PRODDB",
                            "user": "rw_prod", "password_env": "PROD_RW_PW"}}}})}
    def test_load_profiles_prod_readonly_and_dsn(self):
        profiles, default = load_profiles(self.CFG)
        self.assertEqual(default, "dev")
        self.assertFalse(profiles["dev"].readonly)
        self.assertTrue(profiles["prod"].readonly)  # prod default RO
        self.assertEqual(profiles["prod"].ro.resolved_dsn(), "//10.0.0.2:1522/PRODDB")
    def test_literal_password_rejected(self):
        bad = {"ORACLE_PROFILES_JSON": json.dumps({"profiles": {"dev": {
            "ro": {"host": "h", "service": "S", "user": "u", "password": "x"}}}})}
        with self.assertRaises(GateError): load_profiles(bad)
    def test_profile_routing_and_prod_write_blocked(self):
        profiles, default = load_profiles(self.CFG)
        srv, conns = make_server(profiles=profiles, default_profile=default)
        listed = srv.oracle_profiles({})
        self.assertEqual([x["name"] for x in listed["profiles"]], ["dev", "prod"])
        self.assertNotIn("password", json.dumps(listed).replace("password_env", ""))
        ident = srv.oracle_identity({"profile": "prod"})
        self.assertEqual(ident["profile"], "prod"); self.assertTrue(ident["readonly"])
        with self.assertRaises(GateError):
            srv.oracle_query_readonly({"profile": "nope", "sql": "SELECT 1 FROM DUAL"})
        with self.assertRaises(GateError):  # prod write request blocked
            srv.oracle_dml_request({"profile": "prod", "sql": "DELETE FROM t WHERE id=1",
                "dry_run_select": "SELECT * FROM t WHERE id=1", "rollback_plan": "x"})
        req = srv.oracle_dml_request({"profile": "dev",
            "sql": "UPDATE t SET a=1 WHERE id=:i", "binds": {"i": 1},
            "dry_run_select": "SELECT * FROM t WHERE id=:i", "rollback_plan": "undo"})
        self.assertEqual(req["profile"], "dev")
        with self.assertRaises(GateError):  # wrong profile in confirmation
            srv.oracle_dml_execute({"change_id": req["change_id"],
                "confirmation": f"EXECUTE {req['change_id']} {req['sql_hash']} prod"})
        done = srv.oracle_dml_execute({"change_id": req["change_id"],
            "confirmation": f"EXECUTE {req['change_id']} {req['sql_hash']} dev"})
        self.assertEqual(done["profile"], "dev")
        srv.oracle_commit({"change_id": req["change_id"],
                           "confirmation": f"COMMIT {req['change_id']}"})
        self.assertEqual(conns[("dev", "rw")].commits, 1)
        self.assertNotIn(("prod", "rw"), conns)

if __name__ == "__main__":
    unittest.main(verbosity=2)
