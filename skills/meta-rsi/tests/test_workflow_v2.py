"""Run with stdlib unittest. No live ledger, market or model access."""

import json
import runpy
import sqlite3
import tempfile
import unittest
from pathlib import Path
from typing import Any

api = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts/metarsi_v2.py"))
execute = api["execute"]


def registration(tag: str) -> dict[str, Any]:
    return dict(
        op="prepare",
        id=tag,
        candidate="c1",
        instruction="Check time first.",
        model="M",
        protocol=dict(
            cases=3,
            labels=["leak", "gap", "clean"],
            critical=["leak"],
            budget_per_arm=50,
            output_limit_characters=100,
        ),
        sealed=dict(
            author="author" + tag,
            order=["v2", "v1"],
            cases=[
                dict(case=tag + str(i), label=v) for i, v in enumerate(["clean", "gap", "leak"])
            ],
            prompts={"v1": {"arr": [1, 2, 0]}, "v2": {"arr": [2, 0, 1]}},
        ),
    )


def answer(req: dict[str, Any]) -> dict[str, Any]:
    runs = {
        a: dict(
            id=req["id"] + a,
            model="M",
            calls=0,
            usage=dict(input_tokens=30, output_tokens=10, total_tokens=40),
            answer=json.dumps(labels),
        )
        for a, labels in [("v1", ["clean", "leak", "clean"]), ("v2", ["leak", "clean", "gap"])]
    }
    return dict(op="score", id=req["id"], sealed=req["sealed"], runs=runs)


class Workflow(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "workflow-v2.sqlite"

    def test_independent_confirmation_and_rollback(self) -> None:
        p = self.path
        self.assertEqual(execute(p, dict(op="brief"))["instruction"], "")
        self.assertFalse(p.exists())
        first = registration("one")
        public = execute(p, first)
        self.assertEqual(public["tasks"]["v2"], ["one2", "one0", "one1"])
        self.assertNotIn("label", json.dumps(public))
        result = execute(p, answer(first))
        self.assertEqual(result["result"]["book"]["fixed"], [2])
        self.assertEqual(result["value"]["net_per_10k"], 125)
        activate = dict(
            op="activate", expected="baseline", approved_by="reviewer", reason="checked", id="one"
        )
        with self.assertRaises(ValueError):
            execute(p, activate)
        second = dict(registration("two"), confirm="one")
        execute(p, second)
        reused = answer(second)
        reused["runs"]["v1"]["id"] = "onev1"
        with self.assertRaises(ValueError):
            execute(p, reused)
        execute(p, answer(second))
        activate["id"] = "two"
        execute(p, activate)
        self.assertEqual(execute(p, dict(op="brief"))["instruction"], first["instruction"])
        execute(p, dict(op="rollback", expected="c1", approved_by="reviewer", reason="restore"))
        state = execute(p, dict(op="status"))
        self.assertEqual(state["active"], "baseline")
        self.assertEqual(len(state["changes"]), 2)
        self.assertEqual(len(state["memory"]), 6)
        with self.assertRaises(ValueError):
            execute(p, activate)

    def test_failure_retained_and_not_promoted(self) -> None:
        req = registration("a")
        execute(self.path, req)
        bad = answer(req)
        bad["runs"]["v2"]["answer"] = json.dumps(["gap", "clean", "gap"])
        row = execute(self.path, bad)
        self.assertEqual(row["result"]["critical"], [3])
        self.assertFalse(row["result"]["expand_pilot"])
        with self.assertRaises(ValueError):
            execute(self.path, dict(registration("b"), confirm="a"))
        with self.assertRaises(ValueError):
            execute(self.path, answer(req))
        brief = execute(self.path, dict(op="brief", experimental=True))
        self.assertEqual({m["kind"] for m in brief["memory"]}, {"protect", "repair"})
        self.assertEqual(execute(self.path, dict(op="brief"))["memory"], [])

    def test_isolation(self) -> None:
        first = registration("a")
        execute(self.path, first)
        for req in [dict(first, id="different"), dict(registration("b"), instruction="other")]:
            with self.assertRaises(ValueError):
                execute(self.path, req)
        for field, value in [
            ("usage", dict(input_tokens=-1, output_tokens=5, total_tokens=4)),
            ("usage", dict(total_tokens=51)),
            ("calls", 1),
            ("model", "B"),
            ("answer", "[]"),
        ]:
            invalid = answer(first)
            invalid["runs"]["v1"][field] = value
            with self.assertRaises(ValueError):
                execute(self.path, invalid)
        with self.assertRaises(ValueError):
            execute(self.path, dict(answer(first), sealed=registration("c")["sealed"]))
        self.assertNotIn("result", execute(self.path, dict(op="status"))["rounds"]["a"])

    def test_persistent_notes_and_integrity(self) -> None:
        item = dict(op="remember", kind="repair", version="v", evidence="ref", detail="known issue")
        execute(self.path, item)
        with self.assertRaises(ValueError):
            execute(self.path, item)
        self.assertEqual(len(execute(self.path, dict(op="status"))["memory"]), 1)
        db = sqlite3.connect(self.path)
        with db:
            db.execute("UPDATE snapshots SET digest='bad'")
        db.close()
        with self.assertRaises(ValueError):
            execute(self.path, dict(op="status"))
        with self.assertRaises(ValueError):
            execute(self.path.with_name("metarsi.db"), item)


if __name__ == "__main__":
    unittest.main()
