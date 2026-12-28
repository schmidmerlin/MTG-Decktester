# Archive

Historical runs and retired analysis tools are retained here for provenance.
They are excluded from the active testing workflow. Published reports remain
under docs/reports for existing Pages links.

- aragorn/results contains historical run outputs and manifests.
- network/tools contains the retired network discovery and diagnostics.
- network/docs contains the historical method descriptions.

For archived Python tools, install requirements-package-analysis.txt and run
from the repository root with PYTHONPATH=tools:projects/aragorn/tests:baseline_v06/engine.
Archived tests can be run with python -m unittest discover -s archive/network/tools.
Some historical scripts rely on the original simulator and are not supported
for new experiments. Do not combine historical cohorts with current runs.
