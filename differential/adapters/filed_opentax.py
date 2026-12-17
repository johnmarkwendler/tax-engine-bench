"""Process-isolated adapter for pinned Linux x64 OpenTax; local commands only."""
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import time

ENGINE="filed_opentax"
VERSION="2.7.1"
COMMIT="2cee5550347c19779153ab6f380a09e90d30d1e9"
BINARY_SHA="bc9e6071a67904a078c4eb55d3db92eeabdab722711767de58cad85e5f20e860"
ROOT=Path(__file__).resolve().parents[1]
BINARY=Path(os.environ.get("OPENTAX_BINARY",ROOT/".cache/opentax/opentax")).resolve()
STATUS={"single":"single","married_joint":"mfj","married_separate":"mfs",
        "head_of_household":"hoh","qualifying_surviving_spouse":"qss"}
LINES={"agi_11b":"line11_agi","standard_deduction_12e":"line12a_standard_deduction",
       "taxable_income_15":"line15_taxable_income","regular_tax_16":"line16_income_tax","total_tax_24":"line24_total_tax"}
MOCK_IDS=("900000001","900000002")  # synthetic, day-to-day calculations only

def pin(binary=BINARY):
    actual=hashlib.sha256(Path(binary).read_bytes()).hexdigest()
    if actual != BINARY_SHA: raise ValueError(f"unverified OpenTax binary SHA: {actual}")
    return {"engine":ENGINE,"version":VERSION,"commit":COMMIT,"linux_x64_sha256":actual}

def native_facts(facts, *, medicare=False):
    ages=facts.get("ages",[40])
    status=facts["filing_status"]
    wages=facts.get("w2_box1",[])
    general={"filing_status":STATUS[status], "taxpayer_dob":f"{2025-ages[0]}-07-01","taxpayer_ssn":MOCK_IDS[0]}
    if status=="married_joint":
        general.update(spouse_dob=f"{2025-ages[1]}-07-01",spouse_ssn=MOCK_IDS[1])
    if "spouse_itemizes" in facts and status=="married_separate": general["mfs_spouse_itemizing"]=facts["spouse_itemizes"]
    entries=[{"node_type":"general","data":general}]
    for i,wage in enumerate(wages):
        w={"box1_wages":wage,"box2_fed_withheld":0,
           "employee_ssn":MOCK_IDS[min(1,i) if status=="married_joint" else 0]}
        if medicare:
            w.update(box5_medicare_wages=wage,box6_medicare_withheld=0)
        entries.append({"node_type":"w2","data":w})
    if "taxable_interest" in facts: entries.append({"node_type":"f1099int","data":{"box1":facts["taxable_interest"],"payer_name":"Synthetic bank"}})
    sch={}
    for source,target in {"real_estate_tax":"line_5b_real_estate_tax","state_income_tax":"line_5a_state_income_tax",
                          "charitable_cash":"cash_contributions_to_50_percent_organizations","elect_itemize":"force_itemized"}.items():
        if source in facts: sch[target]=facts[source]
    if sch: entries.append({"node_type":"schedule_a","data":sch})
    return entries

def run_cli(forms, binary=BINARY, tax_year=2025):
    if tax_year!=2025: raise ValueError("adapter only validated for 2025")
    start=time.monotonic()
    trace=[]
    with tempfile.TemporaryDirectory(prefix="taxbench-opentax-") as work:
        path=Path(work)
        home=path/"home"; cache=home/".opentax"; cache.mkdir(parents=True)
        (cache/"update-check.json").write_text(json.dumps({"checkedAt":int(time.time()*1000),"latestVersion":VERSION}))
        env={"HOME":str(home),"PATH":os.defpath,"LANG":"C.UTF-8","TZ":"UTC"}
        def invoke(*args):
            p=subprocess.run([str(binary),*args,"--json"],env=env,cwd=work,capture_output=True,text=True,timeout=40)
            trace.append({"argv":args,"rc":p.returncode,"stdout":p.stdout,"stderr":p.stderr})
            if p.returncode: raise RuntimeError(f"OpenTax command failed: {args[:2]}")
            return json.loads(p.stdout)
        try:
            rid=invoke("return","create","--year",str(tax_year))["returnId"]
            for form in forms:
                invoke("form","add","--returnId",rid,"--node_type",form["node_type"],json.dumps(form["data"],separators=(",",":")))
            raw=invoke("return","get","--returnId",rid)
            return {"forms":forms,"raw":raw,"trace":trace,"seconds":time.monotonic()-start}
        except (RuntimeError,subprocess.TimeoutExpired,ValueError,KeyError) as e:
            return {"forms":forms,"error":str(e),"trace":trace,"seconds":time.monotonic()-start}

def finite(x): return type(x) in (int,float) and math.isfinite(x)

def form1040(receipt):
    raw=receipt.get("raw",{})
    if raw.get("complete") is not True or raw.get("failedNodes")!=[] or "f1040" not in raw.get("forms",[]):
        return {}
    lines=raw.get("lines",{})
    return {key:lines[field] for key,field in LINES.items() if finite(lines.get(field))}
