"""Run the checker over a labelled manifest and write Markdown and JSON reports.

Usage (from the server folder, with the model cache available):
    python -I eval/run_eval.py --manifest path/to/manifest.csv --out path/to/report_dir

The manifest is a CSV with columns: file, group (man|woman|child), surah, from_ayah,
to_ayah, labels ("correct" or a JSON list of {type, word_index, letter}), consent_id.
Recordings stay outside the repository. Nothing is written except the two reports.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from eval.metrics import GROUPS, normalise_labels, report, to_markdown  # noqa: E402


def read_manifest(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8", newline="") as fh:
        for i, row in enumerate(csv.DictReader(fh), start=2):
            if row["group"] not in GROUPS:
                raise SystemExit(f"line {i}: group must be one of {GROUPS}")
            if not row.get("consent_id", "").strip():
                raise SystemExit(f"line {i}: consent_id is required")
            raw = row["labels"].strip()
            labels = raw if raw == "correct" else json.loads(raw or "[]")
            rows.append({
                "file": (path.parent / row["file"]).resolve(),
                "group": row["group"],
                "surah": int(row["surah"]),
                "from_ayah": int(row["from_ayah"]),
                "to_ayah": int(row["to_ayah"]),
                "labels": normalise_labels(labels),
                "consent_id": row["consent_id"].strip(),
            })
    return rows


def run_pipeline(rows: list[dict], engine) -> list[tuple[str, list[dict], dict]]:
    """Same steps as the API, in process. Audio is read, decoded, scored, then dropped."""
    from app.analysis import build_reference, check_samples, moshaf_for
    from app.audio import decode_to_mono16k, sniff_format
    from app.config import Settings

    settings = Settings()
    out = []
    for r in rows:
        data = r["file"].read_bytes()
        fmt = sniff_format(data)
        if fmt is None:
            raise SystemExit(f"unsupported format: {r['file'].name}")
        samples = decode_to_mono16k(data, fmt, settings.max_seconds, settings.ffmpeg_timeout_seconds)
        ref = build_reference(r["surah"], r["from_ayah"], r["to_ayah"], moshaf_for(settings))
        result = check_samples(samples, ref, engine, settings)
        out.append((r["group"], r["labels"], {"words": result["words"], "findings": result["findings"]}))
        del data, samples
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--min-n", type=int, default=30, help="labelled errors needed per cell")
    args = ap.parse_args(argv)

    rows = read_manifest(args.manifest.resolve())
    from app.config import Settings
    from app.engine import MuaalemEngine

    engine = MuaalemEngine(Settings())
    recordings = run_pipeline(rows, engine)
    rep = report(recordings, min_n=args.min_n)
    rep["recordings"] = len(recordings)
    rep["consent_ids"] = sorted({r["consent_id"] for r in rows})

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "eval_report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    (args.out / "eval_report.md").write_text(to_markdown(rep), encoding="utf-8")
    print(f"recordings={len(recordings)} report={args.out}")
    return 0


if __name__ == "__main__":
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    raise SystemExit(main())
