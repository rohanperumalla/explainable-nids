# Publish checklist — Explainable NIDS

**Repo:** `~/School/ISM/Original Work/ow-nids-baseline`
**Prepared:** 2026-12-04
**State:** local only. No remote is configured and nothing has been pushed.

## Verdict

The repository is publishable once three decisions are made: license, repo name/visibility, and the commit email. Everything that can be checked locally passes.

| Gate | Status | Evidence |
|---|---|---|
| Working tree clean | PASS | `git status --porcelain` returned no lines before this checklist was added |
| Nothing pushed | PASS | `git remote -v` returned nothing |
| Branch | PASS | `main` |
| History | PASS | 2 commits, tags `v1.0.0` and `v1.0.1` |
| Secret scan | PASS | no API keys, tokens, passwords, `.env`, or credential files in the working tree or history |
| Data excluded | PASS | `data/raw/` and `data/processed/` are ignored; `git ls-files data` is empty |
| Virtualenv excluded | PASS | `.venv/` (613 MB) is ignored; no tracked path starts with `.venv/` |
| Large files | PASS | largest tracked blob is `outputs/dashboard_full.png` at 191 KB; `.git` is 652 KB |
| README | PASS | overview, results, quick start, layout, data, limitations, citation, dashboard screenshot |
| Reproducible entry points | PASS | `setup.sh`, `requirements.txt`, `run_dashboard.sh`; quick start documented |
| License | **DECISION NEEDED** | no `LICENSE` file |
| Commit identity | **DECISION NEEDED** | `git config user.email` is `rohan@local`, which GitHub will not link to the account |

## Changes made in this pass

1. **README** — added a `## Dashboard` section that embeds `outputs/dashboard_full.png` and states plainly that the app reads saved artifacts rather than scoring live traffic. A public repo with no screenshot is much harder to judge.
2. **`.gitignore`** — added `.pytest_cache/`, `.ipynb_checkpoints/`, and `*.log` to the existing `.venv/`, `__pycache__/`, `*.pyc`, `.DS_Store`, `data/raw/`, `data/processed/` rules.

## Checks run

```bash
git status --porcelain                 # clean
git remote -v                          # empty
git branch --show-current              # main
git tag -n                             # v1.0.0, v1.0.1
git ls-files | wc -l                   # 42 tracked files
git ls-files | grep -E '^(data/|\.venv/)'   # empty
git rev-list --objects --all \
  | git cat-file --batch-check='%(objecttype) %(objectname) %(objectsize) %(rest)' \
  | awk '$1=="blob"{print $3, $4}' | sort -rn | head -1   # 195892 outputs/dashboard_full.png
grep -rInE '(api[_-]?key|secret|token|password)[[:space:]]*[:=]' \
  --include='*.py' --include='*.sh' --include='*.md' --include='*.toml' . \
  | grep -v '.venv'                    # no matches
```

`.streamlit/config.toml` contains theme and server settings only; no credentials.

## Decisions before pushing

- **License.** Code is the bulk of the repo. MIT is the simplest choice if the goal is "hireable and reusable"; CC BY 4.0 fits the written report better. Pick one and add `LICENSE` before the first public push, because changing a license after people fork is messy.
- **Repo name and visibility.** `ow-nids-baseline` reads like a folder, not a project. `explainable-nids` or `shap-nids-dashboard` is clearer on a profile. Public is appropriate for a portfolio piece, but confirm no ISM submission rules prohibit publishing before the OW deadline (Dec 17).
- **Commit email.** Set a GitHub-linked address before the publish commit so the repo shows your avatar and contribution graph:
  ```bash
  git config user.email "YOUR_GITHUB_EMAIL_OR_NOREPLY"
  ```
  The two existing commits will still carry `rohan@local`; that is cosmetic and does not block publishing.

## Publish steps (not run — needs Rohan's GitHub auth)

1. Create the empty repo at `https://github.com/new` (no README, no .gitignore — both already exist locally). Suggested name: `explainable-nids`.
2. Add the remote and push:
   ```bash
   cd "$HOME/School/ISM/Original Work/ow-nids-baseline"
   git remote add origin https://github.com/rohanperumalla/<repo>.git
   git push -u origin main --tags
   ```
3. In the GitHub repo settings, add the description: "Explainable ML network intrusion detection on UNSW-NB15 with a SHAP-driven Streamlit analyst dashboard."
4. Confirm the rendered README shows the dashboard image, the results table, and the limitations section.
5. Optional: add topics `machine-learning`, `network-security`, `intrusion-detection`, `shap`, `streamlit`, `unsw-nb15`.

## Do not push

- `data/raw/` and `data/processed/` — 92 MB of public CSVs; README explains how to download them.
- `.venv/` — 613 MB and machine-specific.
- `A9_Artifacts*.zip`, `outputs/*.pkl`, or model binaries — none are tracked now; keep it that way.

## After the push

- [ ] Open the repo in a private/incognito window and check the README renders.
- [ ] Click the dashboard image and confirm it resolves.
- [ ] Confirm the repo shows 42+ files including `outputs/` CSVs and both tags.
- [ ] Record the public URL in the ISM portfolio and the Assessment #9 submission comment.
