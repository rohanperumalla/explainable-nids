# Contributing

Issues and pull requests are welcome.

## Bugs

Open an issue with the script or page that failed, the command you ran, your Python version, and the last few lines of the traceback. If the problem is a number in the README that disagrees with `outputs/`, quote the file and the row.

## Changes

Fork the repo, branch from `main`, and open a pull request.

- Every number in the README comes from a file in `outputs/`. If a change moves a metric, rerun the script that writes the file and commit the new output with the code change.
- Keep the scripts plain. One script does one job, options come from argparse, no frameworks.
- Run `python -m unittest discover -s tests` before opening the pull request. CI runs the same command.
- Do not commit the UNSW-NB15 CSVs or anything under `data/processed/`.

## Data

The dataset is not in the repo. See the Data section of the README for the two files and where they go.
