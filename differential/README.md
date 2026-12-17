# 2025 federal differential prototype

Four frozen synthetic wage-only Form 1040 fixtures use an independent IRS-derived expected answer. The adapters receive only inputs; the comparator has the expected results. Check lines 11b, 12e, 15, 16, and 24. Amounts are compared after federal whole-dollar rounding; raw engine outputs remain in the report. For these fixtures, there are no items that distinguish regular tax from total tax. Source maps must be reviewed before using them on more complex cases. No real filer data, submissions, state returns, or general tax accuracy claims.

See [TaxBench methodology](METHODOLOGY.md) for the current-release evidence gate, discrepancy classifications, and statutory branch coverage.

## Reproduce on the research computer

From this directory, create one Python environment per engine:
```sh
export UV_CACHE_DIR="$PWD/.cache/uv"
uv venv .venvs/taxcalc
uv pip sync --python .venvs/taxcalc/bin/python requirements/taxcalc.txt
uv venv .venvs/policyengine-us
uv pip sync --python .venvs/policyengine-us/bin/python requirements/policyengine-us.txt
uv venv ../.venv
```
Do not recreate an environment if it already holds other lab dependencies.

For UsTaxes, check out [this commit](https://github.com/ustaxes/UsTaxes/tree/190517219276e11d43b44473f571772209244ca8) in a directory outside this deliverable. Set `USTAXES_DIR` to that checkout and run `npm ci --ignore-scripts --no-audit --no-fund` there with Node 24. The adapter applies a small California/output mapping patch to a temporary copy of the upstream oracle entry point. The engine code is not included; see upstream AGPL-3.0 terms.


```sh
python3 -m unittest discover -s tests
bash lexifina/build-pinned.sh
python3 compare.py --fixture fixtures/frozen-four-2025.json --require-all > output/fresh-five-engine.json
```
A missing engine is `not_run`, exceptions are `error`, output disagreements are `mismatch`, and explicit unsupported fields yield `partial` absent a mismatch. None is counted as a pass. With `--require-all`, any non-pass fails the process.


Historical results remain archived separately and are not part of this starter.
