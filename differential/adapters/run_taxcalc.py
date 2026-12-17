import json
import sys
from importlib.metadata import version

import pandas as pd
from taxcalc import Calculator, Policy, Records

data=json.load(sys.stdin)
cases=data["cases"]
y=data["tax_year"]
rows=[]
for i,c in enumerate(cases,1):
    w1,*more=c["w2_box1"]
    w2=sum(more)
    rows.append(dict(RECID=i,MARS={"single":1,"married_joint":2}[c["filing_status"]],e00200p=w1,e00200s=w2,e00200=w1+w2,age_head=c["ages"][0],age_spouse=(c["ages"][1] if w2 else 0),XTOT=len(c["ages"])))
policy=Policy()
policy.set_year(y)
rec=Records(data=pd.DataFrame(rows),start_year=y,gfactors=None,weights=None,adjust_ratios=None,exact_calculations=True)
calc=Calculator(policy=policy,records=rec)
calc.calc_all()
mapping=dict(agi_11b='c00100',standard_deduction_12e='standard',taxable_income_15='c04800',regular_tax_16='taxbc',total_tax_24='iitax')
print(json.dumps({"version":version("taxcalc"),"cases":{c["id"]:{field:float(calc.array(code)[i]) for field,code in mapping.items()} for i,c in enumerate(cases)}}))
