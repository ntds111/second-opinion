"""Stage the two iteration-1 training config overrides from the full train Dataset.

Usage: python3 tools/make_training_configs.py <dataset-id>

Downloads the Dataset metadata config into each run's input/ (whole-file override), then changes
only base.student_model_name. The hackathon memory smoke is skipped: batch 4 x accumulation 4 is
the documented setting for a 4B student with long JSON rows. Nothing is submitted here.
"""

import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
DATASET_ID = sys.argv[1]
RUNS = {"it1-qwen3.5-4b": "Qwen3.5-4B", "it1-qwen3.5-2b": "Qwen3.5-2B"}

for run, student in RUNS.items():
    indir = PROJECT / "model-training" / run / "input"
    indir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "distil",
            "dataset",
            "download-metadata",
            "-d",
            str(indir.relative_to(PROJECT)),
            DATASET_ID,
        ],
        cwd=PROJECT,
        check=True,
    )
    path = indir / "config.yaml"
    text = path.read_text()
    marker = "  student_model_name: "
    assert text.count(marker) == 1, path
    lines = [line for line in text.splitlines() if line.startswith(marker)]
    assert len(lines) == 1, lines
    old = lines[0]
    new = f"  student_model_name: {student}          # iteration 1: train both sizes at once"
    text = text.replace(old, new)
    path.write_text(text)
    print(f"{run}: {old.strip()} -> {student}")
