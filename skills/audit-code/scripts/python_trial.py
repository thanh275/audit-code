"""Trusted harness executed only in disposable, sandboxed copies on synthetic inputs."""

import contextlib
import importlib.util
import json
import sys
import unittest
import warnings
from pathlib import Path


def function(module, name):
    if name.startswith("_") or not name.isidentifier():
        raise ValueError("Expected a public identifier")
    return getattr(module, name)


class Result(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.times = 0


def main():
    # No test environment variables, shell interpolation, package installs or discovery outside the copy.
    src = Path.cwd()
    spec = json.loads(sys.stdin.read())
    file = src / spec["target"]
    engine = spec["engine"]
    total = failures = skipped = errors = 0
    mismatch = []
    lines = set()

    def trace(frame, event, arg):
        if event == "line" and frame.f_code.co_filename.startswith(str(src) + "/"):
            lines.add((frame.f_code.co_filename, frame.f_lineno))
        return trace

    with (
        open("/dev/null", "w") as discard,
        contextlib.redirect_stdout(discard),
        contextlib.redirect_stderr(discard),
    ):
        sys.path.insert(0, str(src))
        sys.path.insert(0, str(file.parent))
        warnings.simplefilter("ignore")
        if engine == "python-check":
            compile(file.read_bytes(), str(file), "exec")
            total = 1
        else:
            sys.settrace(trace)
            try:
                loader = importlib.util.spec_from_file_location(file.stem, file)
                mod = importlib.util.module_from_spec(loader)
                sys.modules[file.stem] = mod
                loader.loader.exec_module(mod)
                if engine == "unittest":
                    suite = unittest.defaultTestLoader.loadTestsFromModule(mod)
                    result = Result()
                    suite.run(result)
                    total = result.testsRun
                    failures = len(result.failures) + len(result.unexpectedSuccesses)
                    errors = len(result.errors)
                    skipped = len(result.skipped) + len(result.expectedFailures)
                else:
                    if engine == "state":
                        instance = function(mod, spec["factory"])(*spec.get("args", []))
                        steps = spec["steps"]
                    else:
                        instance = mod
                        steps = [spec]
                    for number, step in enumerate(steps, 1):
                        total += 1
                        try:
                            got = function(instance, step["function"])(*step.get("args", []))
                        except Exception as exc:
                            if "raises" in step:
                                failures += int(type(exc).__name__ != step["raises"])
                            else:
                                errors += 1
                            continue
                        if "raises" in step:
                            failures += 1
                        else:
                            normalize = lambda x: json.dumps(x, sort_keys=True, allow_nan=False)
                            if normalize(got) != normalize(step["expect"]):
                                failures += 1
                                data = dict(
                                    step=number,
                                    actual_type=type(got).__name__,
                                    expected_type=type(step["expect"]).__name__,
                                )
                                if type(got) in (bool, int, float) and type(step["expect"]) in (
                                    bool,
                                    int,
                                    float,
                                ):
                                    data.update(actual=got, expected=step["expect"])
                                mismatch.append(data)
            finally:
                sys.settrace(None)
    print(
        json.dumps(
            dict(
                total=total,
                failed=failures,
                errors=errors,
                skipped=skipped,
                executed_lines=len(lines),
                mismatch=mismatch,
            )
        )
    )


if __name__ == "__main__":
    main()
