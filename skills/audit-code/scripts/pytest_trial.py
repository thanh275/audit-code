"""Run just the reviewed file using bundled pure Python packages, no auto-loaded project or host plugins."""

import contextlib
import json
import os
import sys
from pathlib import Path


class Results:
    def __init__(self):
        self.collected = 0
        self.failed = set()
        self.skipped = set()
        self.errors = set()

    def pytest_collection_finish(self, session):
        self.collected = len(session.items)

    def pytest_runtest_logreport(self, report):
        if report.failed:
            (self.failed if report.when == "call" else self.errors).add(report.nodeid)
        if report.skipped or hasattr(report, "wasxfail"):
            self.skipped.add(report.nodeid)

    def pytest_collectreport(self, report):
        if report.failed:
            self.errors.add(report.nodeid)


def main():
    modules = Path(sys.argv[1])
    sys.path[:0] = [
        str(modules / n) for n in ("pytest", "pluggy", "iniconfig", "packaging", "pygments")
    ]
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    import pytest

    target = Path(json.load(sys.stdin)["target"]).absolute()
    sys.path.extend([str(target.parent), str(Path.cwd())])
    options = Path(__file__).with_name("pytest.ini")
    options.write_text("[pytest]\n")
    stats = Results()
    with (
        open(os.devnull, "w") as discard,
        contextlib.redirect_stdout(discard),
        contextlib.redirect_stderr(discard),
    ):
        exit_code = pytest.main(
            [
                "-q",
                "--noconftest",
                "-p",
                "no:cacheprovider",
                "--rootdir",
                str(Path.cwd()),
                "-c",
                str(options),
                "--disable-warnings",
                "--capture=no",
                str(target),
            ],
            plugins=[stats],
        )
    print(
        json.dumps(
            dict(
                total=stats.collected,
                failed=len(stats.failed),
                skipped=len(stats.skipped),
                errors=len(stats.errors)
                + int(exit_code not in (0, 1) or (exit_code and not stats.failed)),
                exit=int(exit_code),
                version=pytest.__version__,
            )
        )
    )


if __name__ == "__main__":
    main()
