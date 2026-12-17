"""TaxBench stdin/stdout adapter. Expected values must not enter this process."""
from concurrent.futures import ThreadPoolExecutor
import json, os, sys
from pathlib import Path
from filed_opentax import ENGINE, VERSION, COMMIT, LINES, pin, native_facts, run_cli, form1040

def main():
    fixture=json.load(sys.stdin)
    if fixture["tax_year"]!=2025: raise ValueError("OpenTax adapter only scoped to TY2025")
    engine=pin()
    def one(case):
        if "expected" in case: raise ValueError("reference leakage")
        receipt=run_cli(native_facts(case))
        return case["id"],receipt,form1040(receipt)
    with ThreadPoolExecutor(max_workers=4) as p: rows=list(p.map(one,fixture["cases"]))
    evidence=os.environ.get("OPENTAX_EVIDENCE_DIR")
    if evidence:
        dst=Path(evidence);dst.mkdir(parents=True,exist_ok=True)
        (dst/"native.json").write_text(json.dumps({"engine":engine,"cases":{cid:r for cid,r,g in rows}},indent=2)+"\n")
    fields={k:f"OpenTax Form 1040 {v}" for k,v in LINES.items()}
    print(json.dumps({"engine":ENGINE,"version":VERSION,"source_commit":COMMIT,"engine_metadata":engine,
        "field_provenance":fields,"cases":{cid:g for cid,r,g in rows},
        "unsupported_fields":{cid:{key:"unavailable native filed line or incomplete computation" for key in LINES if key not in g} for cid,r,g in rows}},allow_nan=False))

if __name__=="__main__":main()
