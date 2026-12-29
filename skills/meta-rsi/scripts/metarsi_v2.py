"""Opt-in workflow evidence. Independent of the v1 ledger and model admissions."""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from typing import Any

Record = dict[str, Any]
ARMS = ("v1", "v2")
VERSION = 2


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def name(value: Any) -> str:
    require(isinstance(value, str) and bool(value.strip()), "Nonempty text required")
    return str(value).strip()


def natural(value: Any) -> int:
    require(type(value) is int and value >= 0, "Nonnegative integer required")
    return int(value)


def fingerprint(value: Any) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode()).hexdigest()


def validate(protocol: Record, sealed: Record) -> None:
    n = natural(protocol["cases"])
    labels = protocol["labels"]
    allowed = {name(x) for x in labels}
    require(
        len(allowed) == len(labels) and "clean" in allowed and len(allowed) > 1, "Invalid labels"
    )
    require(set(protocol["critical"]) <= allowed, "Unknown critical label")
    require(
        natural(protocol["budget_per_arm"]) > 0
        and natural(protocol["output_limit_characters"]) > 0,
        "Missing limits",
    )
    cases = sealed["cases"]
    require(len(cases) == n and {c["label"] for c in cases} == allowed, "Incomplete benchmark")
    require(len({case_id(c) for c in cases}) == n, "Repeated case")
    name(sealed["author"])
    require(sorted(sealed["order"]) == list(ARMS), "Missing arm")
    for arm in ARMS:
        order = sealed["prompts"][arm]["arr"]
        require(
            all(type(i) is int for i in order) and sorted(order) == list(range(n)),
            "Invalid assignment",
        )


def case_id(case: Record) -> str:
    return fingerprint(" ".join(name(case["case"]).casefold().split()))


def compare(protocol: Record, sealed: Record, runs: Record) -> Record:
    """Compare blinded labels after both isolated agents have submitted."""
    validate(protocol, sealed)
    truth = [c["label"] for c in sealed["cases"]]
    require(set(runs) == set(ARMS), "Expected two arms")
    require(
        len({name(runs[a]["id"]) for a in ARMS} | {name(sealed["author"])}) == 3,
        "Agents must be isolated",
    )
    require(name(runs["v1"]["model"]) == name(runs["v2"]["model"]), "Model mismatch")
    metrics = {}
    predictions = {}
    for arm in ARMS:
        run = runs[arm]
        usage = run["usage"]
        cost = natural(usage["total_tokens"])
        require(
            0 < cost <= protocol["budget_per_arm"]
            and cost == natural(usage["input_tokens"]) + natural(usage["output_tokens"])
            and natural(run["calls"]) == 0,
            "Invalid usage",
        )
        require(
            isinstance(run["answer"], str)
            and len(run["answer"]) <= protocol["output_limit_characters"],
            "Output limit",
        )
        answer = json.loads(run["answer"])
        require(
            isinstance(answer, list)
            and len(answer) == len(truth)
            and all(x in protocol["labels"] for x in answer),
            "Invalid answer",
        )
        order = sealed["prompts"][arm]["arr"]
        pred = [v for _, v in sorted(zip(order, answer, strict=True))]
        predictions[arm] = pred
        correct = sum(x == y for x, y in zip(pred, truth, strict=True))
        metrics[arm] = dict(
            correct=correct,
            tokens=cost,
            correct_per_10k=10000 * correct / cost,
            false_alarms=sum(y == "clean" and x != y for x, y in zip(pred, truth, strict=True)),
        )
    book: dict[str, list[int]] = {k: [] for k in ("fixed", "regressed", "still_wrong", "preserved")}
    for i, y in enumerate(truth):
        old, new = (predictions[a][i] == y for a in ARMS)
        key = ("preserved" if new else "regressed") if old else ("fixed" if new else "still_wrong")
        book[key].append(i + 1)
    critical = [i for i in book["regressed"] if truth[i - 1] in protocol["critical"]]
    net = len(book["fixed"]) - len(book["regressed"])
    gates = dict(
        net_positive=net > 0,
        no_new_critical=not critical,
        false_alarms=metrics["v2"]["false_alarms"] <= metrics["v1"]["false_alarms"],
        tokens=metrics["v2"]["tokens"] <= metrics["v1"]["tokens"],
    )
    return dict(
        metrics=metrics,
        book=book,
        critical=critical,
        net=net,
        gates=gates,
        expand_pilot=all(gates.values()),
        financial_evidence=False,
    )


def initial() -> Record:
    return dict(
        schema=VERSION,
        active="baseline",
        versions={"baseline": ""},
        stack=[],
        memory=[],
        rounds={},
        changes=[],
    )


def memory(state: Record, kind: str, version: str, detail: str, evidence: str) -> None:
    require(kind in ("protect", "repair"), "Unknown memory kind")
    item = dict(kind=kind, version=name(version), detail=name(detail), evidence=name(evidence))
    require(item not in state["memory"], "Duplicate memory")
    state["memory"].append(item)


def prepare(state: Record, req: Record) -> Record:
    key = name(req["id"])
    rounds = state["rounds"]
    require(key not in rounds, "Duplicate round")
    p, s = req["protocol"], req["sealed"]
    validate(p, s)
    candidate = name(req["candidate"])
    instruction = name(req["instruction"])
    model = name(req["model"])
    require("runs" not in req, "Prepare before receiving answers")
    require("clean" not in p["critical"], "Clean cases are false-alarm controls")
    require(
        candidate != state["active"] and instruction != state["versions"][state["active"]],
        "No version change",
    )
    require(
        state["versions"].setdefault(candidate, instruction) == instruction,
        "Changed candidate content",
    )
    ids = [case_id(x) for x in s["cases"]]
    for row in rounds.values():
        require(set(ids).isdisjoint(row["case_ids"]), "Reused benchmark")
    parent = req.get("confirm")
    if parent is not None:
        parent = name(parent)
        prior = rounds[parent]
        require(
            prior["phase"] == "screen" and prior.get("result", {}).get("expand_pilot", False),
            "Screen did not pass",
        )
        require(
            prior["candidate"] == candidate
            and prior["generation"] == len(state["changes"])
            and prior["base"] == state["active"]
            and prior["model"] == model
            and prior["protocol"] == p,
            "Comparison changed",
        )
        require(
            not any(r["confirm"] == parent for r in rounds.values()),
            "Confirmation already assigned",
        )
        require(name(s["author"]) not in prior["agents"], "Fresh confirmation author required")
    row = dict(
        phase="screen" if parent is None else "confirm",
        confirm=parent,
        base=state["active"],
        candidate=candidate,
        protocol=p,
        seal=fingerprint(s),
        case_ids=ids,
        author=name(s["author"]),
        model=model,
        generation=len(state["changes"]),
    )
    rounds[key] = row
    # Return only cases in the assigned order. The author retains the answer key.
    return dict(
        per_arm_limit=p["budget_per_arm"],
        paired_limit=2 * p["budget_per_arm"],
        instructions={"v1": state["versions"][state["active"]], "v2": instruction},
        seal=row["seal"],
        order=s["order"],
        tasks={a: [s["cases"][i]["case"] for i in s["prompts"][a]["arr"]] for a in ARMS},
    )


def score(state: Record, req: Record) -> Record:
    key = name(req["id"])
    row = state["rounds"][key]
    s = req["sealed"]
    runs = req["runs"]
    require(
        "result" not in row and row["generation"] == len(state["changes"]), "Closed or stale round"
    )
    require(row["seal"] == fingerprint(s), "Changed benchmark")
    require(row["model"] == runs["v1"]["model"], "Unregistered model")
    result = compare(row["protocol"], s, runs)
    agents = [row["author"], *(name(runs[a]["id"]) for a in ARMS)]
    if row["confirm"] is not None:
        prior = state["rounds"][row["confirm"]]
        require(
            set(agents).isdisjoint(prior["agents"]) and prior["model"] == runs["v1"]["model"],
            "Confirmation not independent or model changed",
        )
    row.update(
        agents=agents, model=runs["v1"]["model"], result=result, run_digest=fingerprint(runs)
    )
    for group, indices in result["book"].items():
        for i in indices:
            c = s["cases"][i - 1]
            kind = "protect" if group in ("fixed", "preserved") else "repair"
            memory(
                state,
                kind,
                row["candidate"],
                f"{group} / {c['label']} / {row['case_ids'][i - 1]}",
                key,
            )
    baseline, new = (result["metrics"][a] for a in ARMS)
    row["value"] = dict(
        net_per_10k=10000 * result["net"] / (new["tokens"] + baseline["tokens"]),
        token_delta=new["tokens"] - baseline["tokens"],
        paired_tokens=new["tokens"] + baseline["tokens"],
    )
    return row


def apply(state: Record, req: Record) -> Record:
    op = req["op"]
    if op == "remember":
        memory(state, req["kind"], req["version"], req["detail"], req["evidence"])
        return state["memory"][-1]
    if op == "prepare":
        return prepare(state, req)
    if op == "score":
        return score(state, req)
    if op in ("activate", "rollback"):
        actor = name(req["approved_by"])
        before = state["active"]
        require(before == req["expected"], "Stale active version")
        if op == "activate":
            row = state["rounds"][name(req["id"])]
            require(
                row["phase"] == "confirm"
                and row["base"] == before
                and row["generation"] == len(state["changes"])
                and not row.get("used")
                and row.get("result", {}).get("expand_pilot", False),
                "No unused passing confirmation",
            )
            row["used"] = True
            state["stack"].append(before)
            state["active"] = row["candidate"]
        else:
            require(bool(state["stack"]), "Nothing to roll back")
            state["active"] = state["stack"].pop()
        change = dict(
            op=op,
            previous=before,
            current=state["active"],
            approved_by=actor,
            reason=name(req["reason"]),
            round=req.get("id"),
        )
        state["changes"].append(change)
        return change
    raise ValueError("Unknown workflow operation")


def execute(path: Path, req: Record) -> Record:
    """Durable workflow-only state. V1 files are never a migration target."""
    require(
        path.name == "workflow-v2.sqlite" and not path.is_symlink(),
        "Expected dedicated workflow-v2.sqlite",
    )
    if req["op"] in ("status", "brief") and not path.exists():
        state = initial()
    else:
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "CREATE TABLE IF NOT EXISTS snapshots (seq INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, body TEXT NOT NULL, digest TEXT NOT NULL)"
            )
            last = db.execute(
                "SELECT body,digest FROM snapshots ORDER BY seq DESC LIMIT 1"
            ).fetchone()
            state = initial() if last is None else json.loads(last[0])
            require(
                state["schema"] == VERSION and (last is None or fingerprint(state) == last[1]),
                "Invalid workflow snapshot",
            )
            if req["op"] not in ("status", "brief"):
                result = apply(state, req)
                db.execute(
                    "INSERT INTO snapshots(body,digest) VALUES (?,?)",
                    (json.dumps(state, allow_nan=False), fingerprint(state)),
                )
                return result
    if req["op"] == "brief":
        enabled = req.get("experimental", False) is True
        return dict(
            active=state["active"],
            experimental=enabled,
            instruction="List errors to fix and capabilities to preserve. Check collateral regressions."
            if enabled
            else state["versions"][state["active"]],
            memory=state["memory"] if enabled else [],
        )
    return state


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    args = parser.parse_args()
    path = args.project / ".metarsi"
    require(path.is_dir(), "Initialize metaRSI first")
    print(
        json.dumps(execute(path / "workflow-v2.sqlite", json.load(sys.stdin)), ensure_ascii=False)
    )


if __name__ == "__main__":
    main()
