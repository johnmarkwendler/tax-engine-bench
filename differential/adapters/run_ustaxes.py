import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

root=Path(__file__).resolve().parents[1]
repo=Path(os.getenv("USTAXES_DIR",str(root.parent/"differential-aux/ustaxes"))).resolve()
version=subprocess.check_output(["git","rev-parse","HEAD"],cwd=repo,text=True).strip()
assert version=="190517219276e11d43b44473f571772209244ca8", "Unreviewed UsTaxes commit"
data=json.load(sys.stdin)
assert data["tax_year"]==2025
cases=[]
fields=("sePrimary","seSpouse","interest","ordinaryDividends","qualifiedDividends","capGainDistributions","shortTermGain","longTermGain","taxablePension","unemployment","ssPrimary","ssSpouse")
for c in data["cases"]:
    assert c["state"]=="CA" and all(18<=age<65 for age in c["ages"])
    w1,*w2=c["w2_box1"]
    people=[dict(age=a,blind=False) for a in c["ages"]]
    cases.append(dict(id=c["id"],filingStatus={"single":"S","married_joint":"MFJ"}[c["filing_status"]],primary=people[0],spouse=people[1] if len(people)>1 else None,dependents=[],income=dict(wagesPrimary=w1,wagesSpouse=sum(w2),**dict.fromkeys(fields,0))))
with tempfile.TemporaryDirectory() as temp:
    d=Path(temp)
    dataset=d/"input.json"
    result=d/"output.json"
    dataset.write_text(json.dumps(dict(year=2025,ssWageBase=176100,scenarios=cases)))
    source=subprocess.check_output(["git","show",f"{version}:oracle/ustaxes_runner.ts"],cwd=repo)
    candidate=d/"runner.ts";candidate.write_bytes(source)
    subprocess.run(["patch",str(candidate),str(root/"adapters/ustaxes-ca.patch")],check=True,capture_output=True)
    # ts-node finds imports through the checked-out project's tsconfig aliases.
    try:
        with tempfile.NamedTemporaryFile(suffix=".ts",dir=repo/"oracle") as code:
            code.write(candidate.read_bytes())
            code.flush()
            env=dict(os.environ,TS_NODE_PROJECT="oracle/tsconfig.json",TS_NODE_TRANSPILE_ONLY="1")
            subprocess.run(["node","-r","ts-node/register","-r","tsconfig-paths/register",code.name,str(dataset),str(result)],cwd=repo,env=env,check=True,capture_output=True,text=True)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(e.stderr[-3000:]) from None
    raw=json.loads(result.read_text())
mapping=dict(agi_11b="agi",standard_deduction_12e="standard_deduction",taxable_income_15="taxable_income",regular_tax_16="regular_tax",total_tax_24="total_tax")
print(json.dumps(dict(version=version,cases={c["id"]:{k:raw[c["id"]][v] for k,v in mapping.items()} for c in cases})))
