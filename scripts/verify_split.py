"""Verify the official UNSW-NB15 split by row count before training.

The Aggul (2026) paper warns that public repositories sometimes swap the
training/testing filenames. This script infers the real role from the row
counts (175,341 train; 82,332 test) instead of trusting the filenames.
"""

from pathlib import Path
import shutil

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "outputs"

EXPECTED = {"training": 175_341, "testing": 82_332}


def main() -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    rows = []
    verified = {}
    for path in sorted(RAW.glob("*.csv")):
        df = pd.read_csv(path)
        n = len(df)
        role = next((r for r, count in EXPECTED.items() if count == n), "UNKNOWN")
        rows.append(
            {
                "downloaded_as": path.name,
                "rows": n,
                "inferred_role": role,
                "labels": df["label"].value_counts().to_dict(),
            }
        )
        if role != "UNKNOWN":
            verified[role] = df

    if set(verified) != set(EXPECTED):
        raise SystemExit(f"Could not verify both splits. Found roles: {list(verified)}")

    for role, df in verified.items():
        target = PROCESSED / f"UNSW_NB15_{role}-set_verified.csv"
        df.to_csv(target, index=False)

    summary = pd.DataFrame(rows)
    summary.to_csv(OUT / "split_verification.csv", index=False)

    lines = [
        "UNSW-NB15 split verification (by row count, not filename)",
        "=" * 60,
    ]
    for row in rows:
        labels = row["labels"]
        lines.append(
            f"{row['downloaded_as']}: {row['rows']:,} rows -> "
            f"{row['inferred_role']} | label 0: {labels.get(0, 0):,}, "
            f"label 1: {labels.get(1, 0):,}"
        )
    lines.append("")
    lines.append("Verified copies written to data/processed/.")
    (OUT / "split_verification.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
