"""Expand reviewable business rules and state graphs without generating arbitrary code."""

import re
from collections import defaultdict, deque

NAME = re.compile(r"[A-Za-z][\w.-]*")


def states(spec, model):
    """Each reachable edge has a test. A shortest path to its source gives deterministic setup."""
    if (
        spec["engine"] not in {"state", "web"}
        or "steps" in spec
        or not isinstance(model, dict)
        or set(model) != {"start", "edges"}
    ):
        raise ValueError("Invalid state graph")
    start = model["start"]
    edges = model["edges"]
    if not (isinstance(start, str) and NAME.fullmatch(start) and isinstance(edges, list) and edges):
        raise ValueError("Expected initial state and transitions")
    by_origin = defaultdict(list)
    for edge in edges:
        if (
            not isinstance(edge, dict)
            or set(edge) != {"from", "to", "steps"}
            or not all(
                isinstance(edge[key], str) and NAME.fullmatch(edge[key]) for key in ("from", "to")
            )
            or not isinstance(edge["steps"], list)
            or not edge["steps"]
        ):
            raise ValueError("Each transition needs from, to and steps")
        by_origin[edge["from"]].append(edge)
    queue = deque([start])
    previous = {start: None}
    while queue:
        source = queue.popleft()
        for edge in by_origin[source]:
            if edge["to"] not in previous:
                previous[edge["to"]] = edge
                queue.append(edge["to"])
    if set(by_origin) - previous.keys():
        raise ValueError("Declared unreachable state")
    for n, edge in enumerate(edges, 1):
        order = [edge]
        while previous[order[-1]["from"]]:
            order.append(previous[order[-1]["from"]])
        steps = [step for e in reversed(order) for step in e["steps"]]
        case = dict(
            spec,
            id=f"{spec['id']}.edge{n}",
            steps=steps,
            basis=spec["basis"] + f" [{edge['from']} -> {edge['to']}]",
        )
        yield case


def contracts(spec, rule):
    if (
        spec.get("engine") not in {"python", "javascript"}
        or set(spec) & {"args", "expect", "raises"}
        or not isinstance(rule, dict)
    ):
        raise ValueError("Expected a pure function and an approved rule")
    kind = rule.get("rule")
    lo = rule.get("min")
    hi = rule.get("max")
    if type(lo) is not int or type(hi) is not int or hi < lo:
        raise ValueError("Invalid bounds")
    if kind in {"inside", "clamp"} and set(rule) == {"min", "max", "rule"}:
        for i, n in enumerate(sorted({lo - 1, lo, lo + 1, (lo + hi) // 2, hi - 1, hi, hi + 1}), 1):
            expected = lo <= n <= hi if kind == "inside" else max(lo, min(n, hi))
            yield dict(spec, id=spec["id"] + f".edge{i}", args=[n], expect=expected)
    elif (
        kind == "length"
        and lo >= 0
        and set(rule) == {"min", "max", "rule", "character"}
        and isinstance(rule["character"], str)
        and len(rule["character"]) == 1
    ):
        for i, n in enumerate(
            sorted({max(0, lo - 1), lo, lo + 1, (lo + hi) // 2, max(0, hi - 1), hi, hi + 1}), 1
        ):
            yield dict(
                spec, id=spec["id"] + f".length{i}", args=[rule["character"] * n], expect=lo <= n <= hi
            )
    else:
        raise ValueError("Unknown rule")


def sql_values(values):
    return isinstance(values, list) and all(
        v is None
        or isinstance(v, str)
        or type(v) is float
        or (type(v) is int and -(1 << 63) <= v < (1 << 63))
        for v in values
    )


def validate_sql(spec):
    if (
        not spec["target"].lower().endswith(".sql")
        or not isinstance(spec.get("steps"), list)
        or not spec["steps"]
    ):
        raise ValueError("SQL fixture and test steps required")
    checks = 0
    for step in spec["steps"]:
        if not isinstance(step, dict):
            raise ValueError("Invalid database action")
        if set(step) == {"reopen"} and step["reopen"] is True:
            continue
        if not isinstance(step.get("sql"), str):
            raise ValueError("Expected SQL text")
        statement = step["sql"].strip()
        if (
            not statement
            or set(step) - {"sql", "params", "rows", "count", "raises"}
            or not sql_values(step.get("params", []))
        ):
            raise ValueError("One parameterized SQL statement per step")
        verb = statement.split()[0].upper()
        keys = set(step) & {"rows", "count", "raises"}
        if verb == "SELECT":
            if (
                keys != {"rows"}
                or not isinstance(step["rows"], list)
                or not all(sql_values(row) for row in step["rows"])
            ):
                raise ValueError("Expected ordered rows")
            checks += 1
        elif verb in {"INSERT", "UPDATE", "DELETE"}:
            if (
                keys not in ({"count"}, {"raises"})
                or "count" in keys
                and (type(step["count"]) is not int or step["count"] < 0)
                or "raises" in keys
                and step["raises"]
                not in (
                    "IntegrityError",
                    "OperationalError",
                    "ProgrammingError",
                    "DataError",
                    "InterfaceError",
                    "DatabaseError",
                    "NotSupportedError",
                    "InternalError",
                )
            ):
                raise ValueError("Expected affected rows or a database exception")
            checks += 1
        elif verb not in {"BEGIN", "COMMIT", "ROLLBACK"} or keys:
            raise ValueError("Unsupported database action")
    if not checks:
        raise ValueError("No database comparison requested")
