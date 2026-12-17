# Tax Engine Bench

A small, cloneable starting point for the original synthetic U.S. federal TY2025 TaxBench research. This repository is the public starter, not the full private archive. It contains the scoped calibration and statutory fixtures, methodology, starter adapters, pins and provenance map. Historical execution receipts and private contribution drafts are intentionally omitted. No TurboTax lane is included.

Start with [Upstream sources and pins](SOURCES.md) and [TaxBench methodology](differential/METHODOLOGY.md). Run the independent adapter-contract tests:

```sh
cd differential
python3 -m unittest discover -s tests -v
```

The original research setup notes in differential/README.md refer to fuller evidence and local assets that are not included. Acquire engines separately; no third-party engine source, executable, dependency tree or workbook is vendored. The Excel1040 workbook and its workbook-specific adapter, UsTaxes's local adapter patch, private experimental patches, and R&D publication drafts are excluded pending separate review. Some adapters need those assets or an environment-specific follow-up before the entire suite can run. Do not describe the passed unit tests as a fresh engine calibration.

No project license has been selected. Do not presume the ability to redistribute upstream programs or workbook assets.
