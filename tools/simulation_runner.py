"""Shared execution and result storage for explicitly planned simulations."""
import gzip
import json
from collections import Counter
from multiprocessing import Pool
from pathlib import Path


def execute(out, jobs, task, workers, manifest):
    """Execute adapter jobs in order. Never overwrite an existing run."""
    if not 1 <= workers <= 32:
        raise ValueError("workers must be 1–32")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    config = dict(manifest, status="running")
    def save():
        (out / "run.json").write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n",
                                      encoding="utf8")
    save()
    if "selection" in manifest:
        (out / "selection.json").write_text(
            json.dumps(manifest["selection"]["variants"], ensure_ascii=False, indent=2) + "\n",
            encoding="utf8")
    counts = Counter()
    try:
        with gzip.open(out / "games.jsonl.gz", "xt", encoding="utf8") as stream:
            if workers == 1:
                results = map(task, jobs)
                for result in results:
                    counts[result["outcome"]] += 1
                    stream.write(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n")
            else:
                with Pool(workers) as pool:
                    for result in pool.imap(task, jobs, chunksize=1):
                        counts[result["outcome"]] += 1
                        stream.write(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n")
        config.update(status="failed" if counts["error"] else "finished",
                      outcomes=dict(counts), games_completed=sum(counts.values()))
    except BaseException:
        config.update(status="interrupted", outcomes=dict(counts),
                      games_completed=sum(counts.values()))
        raise
    finally:
        save()
    return dict(counts)
