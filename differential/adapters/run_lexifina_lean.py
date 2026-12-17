"""US TY2025 compatibility adapter; calls unmodified Lexifina usglobal JSONL."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(os.getenv("LEXIFINA_SOURCE", str(ROOT / ".cache/lean-tax-models"))).resolve()
PIN = "4771f36b001581fd91cce1a6bb836fdf4b467364"
TOOLCHAIN = "leanprover/lean4:v4.35.0"
ELAN_HOME = Path(os.getenv("ELAN_HOME", str(ROOT / ".toolchains/elan"))).resolve()
LAKE = ELAN_HOME / "bin/lake"
NATIVE_AUDIT = ROOT / "lexifina/Line24Audit.lean"
US_DIR = SOURCE / "global/americas/us/lean"
EXECUTABLE = US_DIR / ".lake/build/bin/usglobal"
MAP = {"agi_11b": "agi", "standard_deduction_12e": "standardDeduction",
       "taxable_income_15": "taxableIncome", "regular_tax_16": "regularTax"}
LEGAL = {
    "agi_11b": "26 USC §§ 61(a), 62; TaxCode/Individual/A/AGI.lean",
    "standard_deduction_12e": "26 USC § 63(c), Rev. Proc. 2025-32 § 3.01; TaxCode/Individual/B/Deductions.lean",
    "taxable_income_15": "26 USC § 63; TaxCode/Individual/B/Deductions.lean",
    "regular_tax_16": "26 USC § 1; TaxCode/Individual/C/Table.lean; 2025 Form 1040 instructions p. 80",
    "total_tax_24": "Form 1040 lines 22–24; TaxCode/Individual/Form1040.lean and Compare/Us.lean Res.add",
}


def integer(x, name, lo=None, hi=None):
    if type(x) is not int or (lo is not None and x < lo) or (hi is not None and x > hi):
        raise ValueError(f"Missing or invalid integer: {name}")
    return x


def canonical_case(case, year):
    if set(case) - {"id","filing_status","state","ages","w2_box1","taxable_interest"}:
        raise ValueError(f"Unsupported case inputs: {case['id']}")
    if year != 2025 or case["filing_status"] not in ("single","married_joint"):
        raise ValueError("Only TY2025 ordinary wage/interest single and jointly filed households are verified")
    n = 2 if case["filing_status"] == "married_joint" else 1
    ages,wages=case["ages"],case["w2_box1"]
    if len(ages)!=n or len(wages)!=n:
        raise ValueError("Provide federal Box 1 wage totals per adult")
    return dict(id=case["id"], year=year, married=n==2, children=[],
                adults=[dict(age=integer(a,"age",18,64),wages=integer(w,"W-2 Box 1",0)) for a,w in zip(ages,wages,strict=True)],
                interest=integer(case.get("taxable_interest",0),"ordinary interest",0))


def normalize(raw, model, native=None):
    if raw.get("error"):
        raise ValueError(str(raw["error"]))
    d=raw["detail"]
    if raw["country"]!="US" or raw["currency"]!="USD" or d["taxYear"]!=model["year"]:
        raise ValueError("Output jurisdiction/currency/year mismatch")
    if d["filing"] != (["mfj"] if model["married"] else ["single"]):
        raise ValueError("Output return status mismatch")
    vals,unsupported={},{}
    for field,key in MAP.items():
        if key not in d:
            unsupported[field]=f"Legacy usglobal output lacks {key}"
        elif field=="standard_deduction_12e" and (d.get("deduction")!=d[key]):
            unsupported[field]="Model did not elect the standard deduction or did not publish the selected deduction"
        else:
            vals[field]=integer(d[key],key)
    # The public CLI's incomeTax is a different concept, never a line-24 fallback.
    if native is None or "totalTax" not in native:
        unsupported["total_tax_24"]="No native Form 1040 line 24 projection"
    else:
        if native.get("id")!=model["id"] or native.get("taxYear")!=model["year"]:
            raise ValueError("Native return ID/year mismatch")
        for field,key in MAP.items():
            if field in vals and (key not in native or native[key]!=vals[field]):
                raise ValueError(f"Native return disagrees with JSONL CLI on {field}")
        total=integer(native["totalTax"],"native totalTax")
        if "totalTax" in d and total!=d["totalTax"]:
            raise ValueError("Native line 24 and JSONL CLI totalTax disagree")
        vals["total_tax_24"]=total
    return vals,unsupported


def run(payload):
    rev=subprocess.check_output(["git","rev-parse","HEAD"],cwd=SOURCE,text=True).strip()
    if rev!=PIN or (US_DIR/"lean-toolchain").read_text().strip()!=TOOLCHAIN:
        raise ValueError("Lexifina source version/toolchain does not match the audited pin")
    if subprocess.check_output(["git","status","--porcelain","--untracked-files=no"],cwd=SOURCE,text=True).strip():
        raise ValueError("The Lexifina source has local tracked changes")
    year=payload["tax_year"]
    in_rows=[canonical_case(c,year) for c in payload["cases"]]
    if len({c['id'] for c in in_rows})!=len(in_rows): raise ValueError("Duplicate case ID")
    stdin="".join(json.dumps(row,sort_keys=True)+"\n" for row in in_rows)
    tag=os.getenv("LEXIFINA_RUN_TAG","adhoc")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+",tag): raise ValueError("Invalid evidence tag")
    folder=Path(os.getenv("LEXIFINA_EVIDENCE_DIR",str(ROOT/"output/lexifina")))/tag
    folder.mkdir(parents=True,exist_ok=True)
    (folder/"input.jsonl").write_text(stdin)
    start=time.perf_counter()
    p=subprocess.run([str(EXECUTABLE)],input=stdin,text=True,capture_output=True,check=False,timeout=60,cwd=US_DIR)
    elapsed=time.perf_counter()-start
    (folder/"output.jsonl").write_text(p.stdout)
    (folder/"stderr.txt").write_text(p.stderr)
    p.check_returncode()
    audit_start=time.perf_counter()
    a=subprocess.run([str(LAKE),"env","lean","--run",str(NATIVE_AUDIT)],
                     input=stdin,text=True,capture_output=True,check=False,timeout=60,cwd=US_DIR,
                     env={**os.environ,"ELAN_HOME":str(ELAN_HOME)})
    audit_elapsed=time.perf_counter()-audit_start
    (folder/"native-line-audit.jsonl").write_text(a.stdout)
    (folder/"native-line-audit-stderr.txt").write_text(a.stderr)
    a.check_returncode()
    audit_rows=[json.loads(line) for line in a.stdout.splitlines() if line.strip()]
    if len(in_rows)!=len(audit_rows): raise ValueError("Wrong native response count")
    out_rows=[json.loads(line) for line in p.stdout.splitlines() if line.strip()]
    if len(in_rows)!=len(out_rows): raise ValueError("Wrong response count")
    vals,unsupported,warnings={}, {}, {}
    for requested,raw,native in zip(in_rows,out_rows,audit_rows,strict=True):
        k=requested["id"]
        if raw.get("id")!=k: raise ValueError(f"Wrong response identifier: {k}")
        vals[k],unsupported[k]=normalize(raw,requested,native)
        warnings[k]=raw.get("unsupported",[])
    with EXECUTABLE.open("rb") as f:
        sha=hashlib.file_digest(f,"sha256").hexdigest()
    metadata={"source_commit":rev,"toolchain":TOOLCHAIN,"project_version":"0.1.0","license":"CC0-1.0",
              "binary_sha256":sha,"tax_year":year,"coverage":"Federal TY2025 single/MFJ, ordinary W-2 wages and ordinary interest; no filing or state tax; no withholding or refund mapping",
              "elapsed_seconds":elapsed+audit_elapsed,"jsonl_cli_seconds":elapsed,"native_projection_seconds":audit_elapsed,
              "native_output_sha256":hashlib.sha256(a.stdout.encode()).hexdigest(),"input_sha256":hashlib.sha256(stdin.encode()).hexdigest(),
              "output_sha256":hashlib.sha256(p.stdout.encode()).hexdigest(),"upstream_unsupported":warnings,"evidence_tag":tag}
    result={"version":f"Lexifina UsGlobal 0.1.0 @ {rev} / {TOOLCHAIN}", "cases":vals,"unsupported_fields":unsupported,
            "engine_metadata":metadata,"field_provenance":{**LEGAL,"total_tax_24":LEGAL["total_tax_24"]+"; Direct projection of upstream Form 1040 totalTax via Line24Audit.lean; no net-tax fallback."}}
    (folder/"normalized.json").write_text(json.dumps(result,indent=2)+"\n")
    return result


if __name__ == "__main__":
    print(json.dumps(run(json.load(sys.stdin))))
