import json
import sys
from importlib.metadata import version
from policyengine_us import Simulation

data=json.load(sys.stdin)
yr=str(data["tax_year"])
mapping=dict(agi_11b='adjusted_gross_income',standard_deduction_12e='standard_deduction',taxable_income_15='taxable_income',regular_tax_16='income_tax_main_rates',total_tax_24='income_tax')
out={}
for c in data["cases"]:
    members=[f"person{i}" for i in range(len(c["ages"]))]
    people={name:{"age":{yr:age},"employment_income":{yr:wage}} for name,age,wage in zip(members,c["ages"],c["w2_box1"],strict=True)}
    household={"members":members,"state_code":{yr:c["state"]}}
    situation=dict(people=people,marital_units={"unit":{"members":members}},tax_units={"unit":{"members":members}},families={"unit":{"members":members}},spm_units={"unit":{"members":members}},households={"unit":household})
    sim=Simulation(situation=situation)
    out[c["id"]]={f:float(sim.calculate(code,period=yr)[0]) for f,code in mapping.items()}
print(json.dumps({"version":version("policyengine-us"),"cases":out}))
