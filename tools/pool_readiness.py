"""Validate a selected card pool using explicit, executable rule tests.

Registry entries map card names to rules and tests. Tests use
'path/to/test_file.py::ClassName.test_method'. No metadata-only readiness.
"""
import argparse
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path


def run_tests(root, cases):
    sys.path.insert(0, str(root))
    suite = unittest.TestSuite()
    for case in sorted(set(cases)):
        path, method = case.split("::", 1)
        file = (root / path).resolve()
        if not file.is_relative_to(root.resolve()) or not file.is_file():
            raise ValueError("Invalid test path: " + path)
        sys.path.insert(0, str(file.parent))
        spec = importlib.util.spec_from_file_location("rulecheck_" + str(len(suite._tests)), file)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        loaded = unittest.defaultTestLoader.loadTestsFromName(method, module)
        if loaded.countTestCases() != 1:
            raise ValueError("Expected one test: " + case)
        suite.addTests(loaded)
    if not suite.countTestCases():
        raise ValueError("No rule tests selected")
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    return result.wasSuccessful() and not result.skipped and not result.expectedFailures and result.testsRun == suite.countTestCases()


def check_pool(root, names, registries):
    root = Path(root).resolve()
    rules = {}
    for registry in registries:
        path = (root / registry).resolve()
        if not path.is_relative_to(root):
            raise ValueError("Registry outside repository")
        if path.exists():
            rules.update(json.loads(path.read_text()).get("cards", {}))
    missing, cases = [], []
    for name in names:
        entry = rules.get(name, {})
        files, tests = entry.get("rules", []), entry.get("tests", [])
        valid = bool(files and tests)
        for f in files:
            path = (root / f).resolve()
            valid = valid and path.is_relative_to(root) and path.is_file()
        for test in tests:
            if "::" not in test:
                valid = False
        if not valid:
            missing.append(name)
        else:
            cases.extend(tests)
    if missing:
        return {"ready": False, "missing": missing, "test_error": None}
    proc = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker",
                           str(root), json.dumps(sorted(set(cases)))],
                          cwd=root, text=True, capture_output=True)
    return {"ready": proc.returncode == 0, "missing": [],
            "test_error": None if proc.returncode == 0 else (proc.stdout + proc.stderr)[-8000:]}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--worker", action="store_true")
    p.add_argument("root", type=Path)
    p.add_argument("cases")
    a = p.parse_args()
    try:
        ok = run_tests(a.root, json.loads(a.cases))
    except Exception as e:
        print(type(e).__name__, str(e), file=sys.stderr)
        ok = False
    raise SystemExit(0 if ok else 1)

if __name__ == "__main__":
    main()
