# TaxBench research and contribution methodology

TaxBench compares pinned calculations with a separately sourced statutory or filing-workbook reference. The reference must be resolved before scoring observed results. A majority vote, a successful form export, a formal proof or a vendor benchmark win is not a legal authority.

## Classify on separate axes

| Axis | Label | Minimum evidence |
|:--|:--|:--|
| Arithmetic or logic | Computational defect | Complete execution on admitted facts, first incorrect native value, independent legal answer, and control case. Explain alternatives such as a tax table, model scope or rounding before alleging a bug. |
| Fact inputs | Input representability limitation | Correct public schema and factual evidence are insufficient to express the scenario, or the engine rejects an otherwise representable scenario before computing. Keep dependent results **unverified**. Distinguish missing documentation, adapter error, and unsupported product scope. |
| Acquisition | Runtime-dependent selection risk | Version available at acquisition, source/package runtime minimum, actual installed result and original resolution evidence. A counterfactual clean resolve can show causal plausibility but cannot recover the original command. |
| Testing | Benchmark coverage gap | Named statutory predicate or interaction absent from the fixture corpus; code coverage and case counts are not proxies. |
| Version status | Current, historical fixed, unreleased fix, or unknown | Resolve current stable and default branch as separate lanes and test as appropriate. An old eligible pin, working test patch, or different license never stands in for the current released product. |

A discrepancy can have multiple axes: a computational defect may be historical, and a current input limitation is not proof of incorrect arithmetic. Record `first_divergence`, tolerance or rounding policy, and the exact exposed native field. A suppressed form item is not automatically zero. Inputs and legal reference values stay separate.

## Required freshness gate before calling a defect current

1. Record the product and tax year, original artifact SHA or package origin, reported version and Git SHA where meaningful, acquisition time and command evidence, install logs and relevant runtime, dependency and license constraints. Mark unknown original flags as unknown.
2. Re-check the public release registry and default-branch ref for this audit. Record retrieval date, stable version, main SHA, available pre-release/hotfix information, release dates, and why the stable lane is eligible. If no release or Git branch exists, pin the current public artifact or commit and say why. Later tax years cannot establish freshness for an earlier filing-year product.
3. Execute the smallest known regression on current stable in a clean environment. If current main is newer, run it separately, or explicitly say unverified. Do not use a patched build to classify upstream behavior; preserve output/digests separately. Identical acquired binary bytes justify reusing a prior receipt only when harness, inputs, runtime and scope are also identified.
4. Search issue, PR and commit history using code terms, legal terms and filing status. Cite known reports. Report the absence of a matching search hit as a search result, not proof of novelty. No shared-code or origin claims without provenance.
5. Assert first failing native field, authority, expected and observed data and independent control before using “current defect.” If the environment cannot run the latest eligible stable artifact, use `historical` or `unverified`, not `current`. Before external delivery repeat release and main lookup; if pins changed, recheck the affected lane.
6. Keep historical runs byte-for-byte immutable. Add append-only lanes for fixes, latest-main evaluations, historically licensed snapshots and new reports. Keep field scope, release eligibility and rounding convention with every summary statistic.

## Statutory branches, not just examples

Maintain a law-and-year-specific catalog of legally meaningful decisions, before looking at an engine's architecture. Include eligibility predicates, bracket or phase-out regimes, endpoints, statutory floors/caps, negative controls, and interactions where the ordered calculation changes the result. For each, record authority, required facts, boundary probes, route, expected native field and observation type. Tag each fixture against that catalog, then report **exercised**, **asserted**, **passed**, **unsupported/unverified**, and **not exercised** separately. Limit percentages to a declared denominator; never market a subgraph as percent of U.S. tax law.

- **Code coverage** asks which implementation blocks or arcs ran. A wrong rate can execute an entire block. Code paths can differ across correct engines and in an Excel workbook.
- **Taxpayer example coverage** says how many scenarios ran or match. Repeating examples on the same side of a threshold adds volume, not the uncovered decision.
- **Statutory branch coverage** asks whether facts activated distinguishable statutory decisions and whether a sourced assertion could catch a wrong implementation. An exercised but wrong answer covers the branch and fails its check. An unsupported engine can have submitted facts, but no observed coverage credit.

IRC §164 is the first versioned catalog. In TY2025, treat the dollar limitation, eligible pool, MFS threshold and final halving, phase-down and minimum, actual expense clipping, MFJ/single controls, standard-vs-itemized election and AMT add-back as distinguishable decisions. A wages/property-only grid cannot cover business or rental taxes, sales-vs-income election evidence, international MAGI adjustments, or earlier/later regimes merely by increasing the grid size. The companion coverage report measures only its declared catalog; novel gaps become proposed, not silently added, fixtures.

## Contribution format
One issue per underlying defect or representability limit. Lead with exact case and version. Include public fact inputs, primary authority, expected vs observed earliest node, minimal test, current lanes and any comparison limits. Separate issue text, proposed patch and test evidence. Do not include confidential, identifying, blind-answer, proprietary workbook or other engine source material unless separately authorized and license-reviewed. Private drafting is not approval to submit.

For an auditable local check, use `python3 contributions/check_current_claim.py <claim.json> --as-of YYYY-MM-DD`; see the dated Filed claim record. The checker rejects stale or structurally incomplete current-release records. It does not contact a registry or certify a legal conclusion.
