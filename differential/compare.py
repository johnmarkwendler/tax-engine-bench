"""Compare independently produced lines to pinned IRS expectations. Python stdlib only."""
import argparse
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import subprocess
import sys
import os
import shutil

ROOT=Path(__file__).resolve().parent
LOCAL={
    "taxcalc":(".venvs/taxcalc/bin/python","adapters/run_taxcalc.py"),
    "policyengine-us":(".venvs/policyengine-us/bin/python","adapters/run_policyengine.py"),
    "ustaxes":(sys.executable,"adapters/run_ustaxes.py"),
    "lexifina_lean":(sys.executable,"adapters/run_lexifina_lean.py"),
    "filed_opentax":(sys.executable,"adapters/run_filed_opentax.py"),
}
ENGINES=tuple(LOCAL)
# Optional: comparison defaults still resolve to the frozen six-engine lineup.
LOCAL["invaro_agpl"]=(sys.executable,"adapters/run_invaro_agpl.py")
AVAILABLE_ENGINES=tuple(LOCAL)
FIELDS=("agi_11b","standard_deduction_12e","taxable_income_15","regular_tax_16","total_tax_24")


def rounded_money(x):
    d=Decimal(str(x))
    if not d.is_finite():
        raise ValueError("Non-finite result")
    return int(d.quantize(Decimal("1"),rounding=ROUND_HALF_UP))


def suite(fixture, artifact_dir, engines=ENGINES, run_tag="adhoc"):
    tests=fixture["cases"]
    # No expected values are sent to adapter processes.
    payload={k:v for k,v in fixture.items() if k!="cases"}
    payload["cases"]=[{k:v for k,v in c.items() if k!="expected"} for c in tests]
    report={}
    for engine in engines:
        try:
            if engine=="ustaxes" and not (Path(os.getenv("USTAXES_DIR",str(ROOT.parent/"differential-aux/ustaxes")))/"node_modules/.bin/ts-node").exists():
                report[engine]={"status":"not_run","reason":"pinned UsTaxes checkout/npm environment unavailable"}
                continue
            if engine=="lexifina_lean":
                from adapters.run_lexifina_lean import EXECUTABLE
                if not os.access(EXECUTABLE,os.X_OK):
                    report[engine]={"status":"not_run","reason":"pinned Lexifina executable not built"}
                    continue
            if engine=="filed_opentax":
                from adapters.filed_opentax import BINARY
                if not os.access(BINARY,os.X_OK):
                    report[engine]={"status":"not_run","reason":"pinned OpenTax Linux x64 executable unavailable"}
                    continue
            if engine in LOCAL:
                command=[str(ROOT/x) for x in LOCAL[engine]]
                if not Path(command[0]).is_file():
                    report[engine]={"status":"not_run","reason":"engine environment unavailable"}
                    continue
                proc=subprocess.run(command,input=json.dumps(payload),text=True,capture_output=True,timeout=300,cwd=ROOT,env={**os.environ,"LEXIFINA_RUN_TAG":run_tag,"LEXIFINA_EVIDENCE_DIR":str(artifact_dir.resolve()/"lexifina"),"OPENTAX_EVIDENCE_DIR":str(artifact_dir.resolve()/"opentax"),"INVARO_EVIDENCE_DIR":str(artifact_dir.resolve()/"invaro")})
                if proc.returncode:
                    report[engine]={"status":"error","exit_code":proc.returncode,"stderr":proc.stderr[-4000:]}
                    continue
                raw=json.loads(proc.stdout)
            else:
                value=artifact_dir/f"{engine}.json"
                if not value.is_file():
                    report[engine]={"status":"not_run","reason":"no verified adapter output for this fixture"}
                    continue
                raw=json.loads(value.read_text())
            if not isinstance(raw["version"],str) or not raw["version"]:
                raise ValueError("Missing engine version")
            if set(raw["cases"])!={t["id"] for t in tests}:
                raise ValueError("Output case IDs do not match fixture")
            result={}
            unsupported=raw.get("unsupported_fields",{})
            for case in tests:
                cid=case["id"]
                got=raw["cases"][cid]
                declared=unsupported.get(cid,{})
                result[cid]={}
                for f in FIELDS:
                    if f in declared:
                        if f in got:
                            raise ValueError(f"Both value and unsupported marker: {cid}/{f}")
                        result[cid][f]={"expected":case["expected"][f],"status":"unsupported","reason":declared[f]}
                    else:
                        n=rounded_money(got[f])
                        result[cid][f]={"expected":case["expected"][f],"observed":got[f],"rounded":n,"matches":n==case["expected"][f]}
            all_fields=[item for fields in result.values() for item in fields.values()]
            state="mismatch" if any(i.get("matches") is False for i in all_fields) else "partial" if any(i.get("status")=="unsupported" for i in all_fields) else "pass"
            report[engine]={"status":state,"version":raw["version"],"cases":result}
            for name in ("engine_metadata","field_provenance","unsupported_fields"):
                if name in raw:
                    report[engine][name]=raw[name]
        except (KeyError,TypeError,ValueError,OSError,subprocess.TimeoutExpired) as e:
            report[engine]={"status":"error","reason":str(e)}
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--fixture",type=Path,default=ROOT/"fixtures/wages-2025.json")
    p.add_argument("--artifact-dir",type=Path,default=ROOT/"output")
    p.add_argument("--require-all",action="store_true")
    p.add_argument("--engines",nargs="+",choices=AVAILABLE_ENGINES,default=ENGINES)
    a=p.parse_args()
    data=json.loads(a.fixture.read_text())
    if len(a.engines)!=len(set(a.engines)): p.error("duplicate engine")
    r=suite(data,a.artifact_dir,a.engines,a.fixture.stem)
    print(json.dumps({"schema_version":1,"tax_year":data["tax_year"],"engines":r},indent=2,allow_nan=False))
    raise SystemExit(any(v["status"] in ("error","mismatch") or (a.require_all and v["status"]!="pass") for v in r.values()))
