# §164 branch coverage in the frozen TY2025 TB-001 grid

## What the count means
Run `python3 contributions/coverage/measure.py` from differential/. Its exact rational cap follows [IRC §164(b)(6)–(7)](https://uscode.house.gov/us/usc/t26/s164/), as enacted by [P.L. 119-21 §70120](https://www.govinfo.gov/content/pkg/PLAW-119publ21/html/PLAW-119publ21.htm), and traces the [2025 Schedule A worksheet](https://www.irs.gov/pub/irs-prior/i1040sca--2025.pdf#page=7). It reads only the frozen facts (digest in coverage.json), not engine outputs. Counts overlap by design. An exercised legal predicate is not measured code-line coverage, accuracy, exhaustiveness, nor taxpayer incidence.

## Predicates exercised
| Worksheet/legal branch | Examples witnessed |
|--|--:|
| Paid qualified SALT equals zero vs positive | 99 / 1,881 |
| Worksheet line 1 exit at or below $10k ($5k MFS) vs continue | 495 / 1,485 |
| MAGI below / at phasedown threshold | 120 / 60 |
| MAGI strictly inside phase region | 1,620 |
| MAGI at / above floor threshold | 60 / 120 |
| Paid less than / equal to / greater than exact cap | 1,089 / 21 / 870 |
| Same comparison restricted to worksheet continuation | 603 / 12 / 870 |
| Fractional exact cap (before applying paid-amount limit) | 480 |
| Filing statuses Single / MFJ / MFS | 660 each |

The cap base and 30% phasedown apply before the MFS half; MFS thresholds are $250k/$350k and the Single/MFJ thresholds $500k/$600k. The grid's $300,000 MFS income/$40,000 property tax witness produces $12,500 on line 5e. The corresponding buggy result of $5,000 is a tested implementation disagreement, not missing boundary coverage. Other endpoint examples are captured directly in coverage.json.

## Statutory/source comparison
* Positive tests are confined to personal domestic real-estate tax (§164(a)(1), Schedule A 5b) and its cap allocation (§164(b)(6)(B)/(7)). Eligibility of the property levy, timing, ownership and paid status are stipulated inputs, not proven by the software ([Reg. §1.164-4](https://www.ecfr.gov/current/title-26/section-1.164-4)).
* Tax-Calculator 6.8.5 ItemDed aggregates e18400 income/sales and e18500 real estate into c18300; these inputs are independently visible, but only the latter varies here. It uses a scalar 30% on the already halved MFS cap. Lined-source and version history: [TB-001 audit](../../statutory/tb-001/sources.md). This is evidence about that version, not later fixes.
* The pinned Lean Deductions.lean computes saltLimitAmount then saltCap for MFS then saltDeduction against a single stateLocalTaxes total. It proves properties of the cap but does not independently classify the tax payment. Filed, UsTaxes and the workbook use their native Schedule A paths; the existing TB-001 engine-native outputs distinguish these paths, and native projections must not be mistaken for complete input provenance validation. See [sweep definition and native controls](../../statutory/tb-001/sweep/README.md).
* [§63(c)(6)(A)](https://uscode.house.gov/us/usc/t26/s63/): every MFS spouse is stipulated to itemize; no MFS/non-itemizing-spouse control or endogenous election crossing. $35,000 cash charity forces itemization even with zero SALT for all tested statuses. The spouse flag partition is confounded by filing status; it is not an independent spouse-election test.
* AMT addback ([Form 6251 line 2a](https://www.irs.gov/pub/irs-prior/f6251--2025.pdf)) is connected, but the original grid has no positive baseline AMT. Native ISO interaction probes are separately reported and must not be counted in these 1,980 cases. No EITC, CTC, mortgage, QBI, capital gains, §§911/931/933 exclusions or Schedule 1-A interactions. No Head of Household or qualifying surviving spouse test, community-property allocation, or prior-year taxes/refunds.

## Systematic exclusions (not run)
- §164(a)(2) / 5c personal-property taxes (ad valorem and charged annually); §164(a)(3) / 5a income taxes; §164(b)(5) actual/table general-sales-tax election, exclusivity and mixed state/local and property-tax totals.
- §164(a) business/income-producing foreign/state/local tax routes; §164(b)(6)(A) nonbusiness foreign real property; capitalized assessments, special levies, escrow deposits, proration on sale under §164(d), rebates/refunds and posted refund under the tax-benefit rule.
- §164(b)(7)(B)(iv) addbacks to AGI and an earnings/exclusion mix that crosses one of the cap thresholds; alternate filing statuses and MFS spouses with separate deduction choices, income splitting, real-world federal/state deduction feedback.
- §164(b)(7)(A)(ii)–(iv) indexed and sunset years: TY2026–2029 and TY2030+, fiscal-year applicability, and §68 coordination where effective. TY2025-only fixtures cannot establish coverage in those years.

The proposed next tests are paired facts changing one criterion at a time (income-tax vs sales-tax election, annual value tax vs a local-benefit assessment, AGI vs same MAGI with foreign exclusion). These are proposals only; no frozen fixture was added or altered.
