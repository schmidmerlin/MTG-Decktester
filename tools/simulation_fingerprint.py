"""Content fingerprints for reproducible simulation cohorts."""
import hashlib
import json
from pathlib import Path


def digest(value):
    data = json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":")).encode("utf8")
    return hashlib.sha256(data).hexdigest()


def source_manifest(root, paths):
    root = Path(root).resolve()
    files = {}
    for item in paths:
        path = (root / item).resolve()
        if not path.is_relative_to(root) or not path.exists():
            raise ValueError("Missing or external fingerprint input: " + str(item))
        candidates = path.rglob("*") if path.is_dir() else [path]
        for file in candidates:
            if not file.is_file() or any(p in (".venv", "__pycache__", ".git", "results", "history")
                                         for p in file.relative_to(root).parts):
                continue
            if file.suffix not in (".py", ".json", ".csv", ".txt"):
                continue
            files[file.relative_to(root).as_posix()] = hashlib.sha256(file.read_bytes()).hexdigest()
    return dict(sorted(files.items()))


def model_fingerprint(root, deck, policy, bracket, settings):
    """Conservative fingerprint of executable code, data and model settings.

    Selection and seed schedules belong to the run fingerprint. Results and
    report archives are excluded. Extra source changes may invalidate a cohort.
    """
    if not deck or "/" in deck or ".." in deck:
        raise ValueError("Invalid deck identifier")
    manifest = source_manifest(root, [
        "baseline_v06/engine", "baseline_v06/Lab", "tools",
        "projects/" + deck, policy,
    ])
    conditions = dict(schema=1, deck=deck, policy=policy, bracket=bracket,
                      settings=settings, sources=manifest)
    return dict(model_sha256=digest(conditions), **conditions)


def run_fingerprint(model_sha256, selection, seed_schedule, stopping):
    return digest(dict(schema=1, model_sha256=model_sha256, selection=selection,
                       seed_schedule=seed_schedule, stopping=stopping))
