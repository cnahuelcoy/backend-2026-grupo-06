"""Run unittest discovery by level and combine API subprocess coverage."""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from coverage import Coverage

ROOT = Path(__file__).resolve().parents[1]
LEVELS = ("Unit", "Integration", "E2E")
UNIT = {"tests.test_autenticacion.TestSeguridadAuth"}
E2E = {
    "tests.test_ejemplos_swagger.TestEjemplosSwagger",
    "tests.test_recuperacion_correo.RecuperacionPorCorreo",
    "tests.test_integracion.TestIntegracion",
}


def cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item


class CountSuccesses(unittest.TextTestResult):
    passed = 0

    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed += 1


def run_level(level, counts):
    suite = unittest.TestSuite()
    for test in cases(unittest.defaultTestLoader.discover("tests", top_level_dir=".")):
        name = test.id().rsplit(".", 1)[0]
        category = "Unit" if name in UNIT else "E2E" if name in E2E else "Integration"
        if level == category:
            suite.addTest(test)
    if not suite.countTestCases():
        raise RuntimeError(f"No tests selected for {level}")
    result = unittest.TextTestRunner(verbosity=2, resultclass=CountSuccesses).run(suite)
    counts.write_text(
        json.dumps(
            [
                result.passed,
                len(result.failures)
                + len(result.errors)
                + len(result.unexpectedSuccesses),
                len(result.skipped),
            ]
        )
    )
    return int(not result.wasSuccessful())


def report(tmp):
    rows = [
        "| Level | Passed | Failures/errors | Skipped | Line coverage |",
        "|---|---:|---:|---:|---:|",
    ]
    combined = Coverage(
        data_file=str(tmp / "global"), config_file=str(ROOT / "pyproject.toml")
    )
    ok = True
    totals = [0, 0, 0]
    for level in LEVELS:
        folder = tmp / level
        folder.mkdir()
        prefix = folder / ".coverage"
        env = dict(
            os.environ,
            COVERAGE_FILE=str(prefix),
            COVERAGE_RCFILE=str(ROOT / "pyproject.toml"),
        )
        counts = folder / "counts.json"
        run = subprocess.run(
            [
                sys.executable,
                "-m",
                "coverage",
                "run",
                "-m",
                "scripts.report_coverage",
                level,
                str(counts),
            ],
            env=env,
        )
        ok = ok and run.returncode == 0
        numbers = json.loads(counts.read_text())
        totals = [a + b for a, b in zip(totals, numbers, strict=True)]
        measured = Coverage(data_file=str(prefix), config_file=env["COVERAGE_RCFILE"])
        measured.combine(data_paths=[str(folder)], strict=True)
        measured.save()
        percent = measured.report(precision=2)
        combined.get_data().update(measured.get_data())
        rows.append(
            f"| {level} | {numbers[0]} | {numbers[1]} | {numbers[2]} | {percent:.2f}% |"
        )
    combined.save()
    percent = combined.report(show_missing=True, precision=2)
    combined.xml_report(outfile="coverage.xml")
    rows.append(
        f"| **Global** | {totals[0]} | {totals[1]} | {totals[2]} | **{percent:.2f}%** |"
    )
    summary = "\n".join(rows) + "\n"
    Path("coverage-summary.md").write_text(summary, encoding="utf-8")
    print(summary, flush=True)
    if not ok:
        return 1
    return 0 if percent >= 85 else 2


if __name__ == "__main__":
    os.chdir(ROOT)
    if len(sys.argv) == 3:
        sys.exit(run_level(sys.argv[1], Path(sys.argv[2])))
    with TemporaryDirectory(prefix="backend-coverage-") as directory:
        sys.exit(report(Path(directory)))
