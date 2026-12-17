"""Separate opt-in adapter, pinned to Invaro's historical AGPL snapshot."""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/".cache/engine-candidates/invaro-pre-busl"
PIN="72e1fc73ce0454c20c2fa6e8f7b7b41cd292e261"
CORPUS="sha256:5f34e0bc2fe5d80f540b75151cc8793bca4bda4555485dfb0d313927938f1911"
FIELDS=("agi_11b","standard_deduction_12e","taxable_income_15","regular_tax_16","total_tax_24")
def main():
    assert subprocess.check_output(["git","rev-parse","HEAD"],cwd=SOURCE,text=True).strip()==PIN
    assert hashlib.sha256((SOURCE/"pnpm-lock.yaml").read_bytes()).hexdigest()=="6388474b294338aa534d0cd2d6cad05a7bea8dfc4ba35704f2aa0ccde7aeec27"
    facts=json.load(sys.stdin)
    assert facts["tax_year"]==2025 and all("expected" not in c for c in facts["cases"])
    with tempfile.TemporaryDirectory(prefix="taxbench-invaro-") as d:
        f=Path(d)/"input.json";f.write_text(json.dumps(facts))
        cmd=["node",str(ROOT/"engine-candidates/invaro/run.mjs"),"cal",str(f)]
        p=subprocess.run(cmd,text=True,capture_output=True,check=True,timeout=90,cwd=d,
            env={**os.environ,"INVARO_HISTORICAL":"1"})
        raw=json.loads(p.stdout)
    assert raw["pin"]==PIN and raw["corpusMerkleRoot"]==CORPUS, raw.get("pin")
    if dst:=os.getenv("INVARO_EVIDENCE_DIR"):
        path=Path(dst);path.mkdir(parents=True,exist_ok=True);(path/"native.json").write_text(p.stdout)
    cases={}
    missing={}
    for r in raw["rows"]:
        v=r["raw"]
        cases[r["id"]]={k:int(v[k]["cents"])/100 for k in FIELDS if "cents" in v.get(k,{})}
        missing[r["id"]]={k:"Unobserved native calculation" for k in FIELDS if k not in cases[r["id"]]}
    print(json.dumps({"version":PIN,"engine_metadata":{"license":"AGPL-3.0-only","corpusMerkleRoot":CORPUS},"cases":cases,"unsupported_fields":missing,
        "field_provenance":{"total_tax_24":"Sum of native line 22 and line 23; no independent tax formulas"}}))
if __name__=="__main__":main()
