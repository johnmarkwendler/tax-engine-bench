"""Synthetic TY2025 SALT boundary sweep: authoritative worksheet vs native engines."""
from __future__ import annotations
import argparse
from collections import Counter
from decimal import Decimal as D, ROUND_HALF_UP
from hashlib import sha256
import json, os, subprocess, sys, time
from importlib.metadata import version
from pathlib import Path

HERE=Path(__file__).resolve().parent
STATUTORY=HERE.parents[1]
DIFF=HERE.parents[2]
UST=DIFF.parent/'differential-aux'/'ustaxes'
PIN='190517219276e11d43b44473f571772209244ca8'
SOURCE={
 'salt':'https://www.irs.gov/pub/irs-prior/i1040sca--2025.pdf',
 'law':'https://www.govinfo.gov/content/pkg/PLAW-119publ21/pdf/PLAW-119publ21.pdf',
 'ordinary':'https://www.irs.gov/pub/irs-prior/i1040gi--2025.pdf',
 'amt':'https://www.irs.gov/pub/irs-prior/f6251--2025.pdf',
 'medicare':'https://www.irs.gov/pub/irs-prior/f8959--2025.pdf',
}
ST={
 'single':dict(ust='S',tc=1,start=500000,ex=88100,amt_low=239100,med=200000,br=[11925,48475,103350,197300,250525,626350]),
 'married_joint':dict(ust='MFJ',tc=2,start=500000,ex=137000,amt_low=239100,med=250000,br=[23850,96950,206700,394600,501050,751600]),
 'married_separate':dict(ust='MFS',tc=3,start=250000,ex=68500,amt_low=119550,med=125000,br=[11925,48475,103350,197300,250525,375800]),
}
def dump(p,x): p.write_text(json.dumps(x,indent=2,sort_keys=True,allow_nan=False)+'\n')
def load(p): return json.loads(p.read_text())
def digest(p):return sha256(p.read_bytes()).hexdigest()
def usd(x): return int(D(str(x)).quantize(D(1),rounding=ROUND_HALF_UP))
def f(x): return float(x)
def generate():
 rows=[]
 for status,v in ST.items():
    start=v['start']
    points={start+delta for delta in range(-5000,105001,5000)}
    points |= {start+k+offset for k in [0,25000,50000,75000,100000] for offset in [-1,0,1]}
    paid=[0,4999,5000,5001,9999,10000,10001,12499,12500,12501,19999,20000,20001,24999,25000,25001,39999,40000,40001,50000]
    for agi in sorted(points):
     for salt in paid:
        w2=[agi-40000,40000] if status=='married_joint' else [agi]
        rows.append(dict(id=f'{v["ust"]}-{agi}-{salt}',filing_status=status,magi=agi,w2=w2,property_tax=salt,
            cash_charity=35000,age_head=40,age_spouse=38,spouse_itemizes=status=='married_separate',state='NY'))
 return rows

def reference(r,alternate=False):
 """IRS-derived worksheet, no expected values used as engine inputs.
 Alternate: erroneous early halving, for comparison, not alternate law."""
 s=r['filing_status']; p=ST[s]; mfs=s=='married_separate'; income=D(r['magi']); charity=D(r['cash_charity'])
 halver=2 if mfs else 1
 agi_over=max(D(0),income-p['start'])
 cap=(max(D(10000),40000-D('.30')*agi_over)/halver if not alternate
      else max(D(10000)/halver,D(40000)/halver-D('.30')*agi_over))
 salt=min(D(r['property_tax']),cap)
 itemize=salt+charity
 taxable=income-itemize
 if taxable<100000: raise ValueError('tax table not implemented')
 regular=D(0)
 low=0
 for hi,rate in zip([*p['br'],taxable],map(D,['.10','.12','.22','.24','.32','.35','.37'])):
  regular+=max(D(0),min(taxable,hi)-low)*rate
  low=hi
 amti=taxable+salt
 if (mfs and amti>626350) or (s=='single' and amti>626350) or (s=='married_joint' and amti>1252700):
  raise ValueError('AMT exemption phaseout outside sweep')
 amt_excess=max(D(0),amti-p['ex'])
 tmt=min(amt_excess,p['amt_low'])*D('.26') + max(D(0),amt_excess-p['amt_low'])*D('.28')
 amt=max(D(0),tmt-regular)
 additional_medicare=max(D(0),income-p['med'])*D('.009')
 return {k:f(v) for k,v in dict(cap=cap,salt_5e=salt,agi_11b=income,itemized_12e=itemize,taxable_15=taxable,
    regular_16=regular,amti_6251_4=amti,tmt_6251_9=tmt,amt_6251_11=amt,
    federal_18=regular+amt,form8959=additional_medicare,total_24=regular+amt+additional_medicare).items()}

def taxcalc(rows):
 import pandas as pd
 from taxcalc import Calculator,Policy,Records
 data=[dict(RECID=i+1,MARS=ST[r['filing_status']]['tc'],e00200p=r['w2'][0],e00200s=sum(r['w2'][1:]),
       e00200=sum(r['w2']),e18500=r['property_tax'],e19800=r['cash_charity'],MIDR=int(r['spouse_itemizes']),
       age_head=r['age_head'],age_spouse=r['age_spouse'] if len(r['w2'])>1 else 0,XTOT=len(r['w2']))
       for i,r in enumerate(rows)]
 dump(HERE/'taxcalc-input.json',data)
 pol=Policy();pol.set_year(2025)
 calc=Calculator(policy=pol,records=Records(data=pd.DataFrame(data),start_year=2025,gfactors=None,weights=None,adjust_ratios=None,exact_calculations=True))
 calc.calc_all()
 fields={'salt_5e':'c18300','agi_11b':'c00100','itemized_12e':'c04470','taxable_15':'c04800','regular_16':'taxbc',
         'amti_6251_4':'c62100','amt_6251_11':'c09600','federal_18':'c05800','form8959':'ptax_amc','total_24':'c09200'}
 arrays={k:calc.array(v) for k,v in fields.items()}
 dump(HERE/'taxcalc-native.json',dict(engine='Tax-Calculator',version=version('taxcalc'),mapping=fields,
        rows={r['id']:{k:f(a[i]) for k,a in arrays.items()} for i,r in enumerate(rows)},
        limits={'tmt_6251_9':'not read; cannot recover when AMT is zero','total_24':'c09200 analogue for these wage-only cases; no credits or other non-Medicare taxes'}))

def ustaxes(rows):
 rev=subprocess.check_output(['git','rev-parse','HEAD'],cwd=UST,text=True).strip()
 if rev!=PIN: raise ValueError('unpinned UsTaxes')
 keys='sePrimary seSpouse interest ordinaryDividends qualifiedDividends capGainDistributions shortTermGain longTermGain taxablePension unemployment ssPrimary ssSpouse'.split()
 cases=[]
 for r in rows:
  cases.append(dict(id=r['id'],filingStatus=ST[r['filing_status']]['ust'],primary=dict(age=r['age_head'],blind=False),
       spouse=dict(age=r['age_spouse'],blind=False) if len(r['w2'])>1 else None,dependents=[],
       income={**dict.fromkeys(keys,0),'wagesPrimary':r['w2'][0],'wagesSpouse':sum(r['w2'][1:])},
       property_tax=r['property_tax'],cash_charity=r['cash_charity']))
 dump(HERE/'ustaxes-input.json',dict(year=2025,ssWageBase=176100,scenarios=cases))
 src=subprocess.check_output(['git','show',f'{rev}:oracle/ustaxes_runner.ts'],cwd=UST,text=True)
 replacements={
   'itemizedDeductions: undefined,':'itemizedDeductions: {stateAndLocalRealEstateTaxes: (s as any).property_tax, stateAndLocalTaxes: 0, charityCashCheck: (s as any).cash_charity} as any,',
   '    taxable_ss: line':'''    salt_5e: f.scheduleA.l5e(), itemized_12e: f.scheduleA.l17(),
    native_itemized_12e: f.l12e(), amti_6251_4: f.f6251.l4(), tmt_6251_9: f.f6251.l9(),
    amt_6251_11: f.f6251.l11(), federal_18: f.l18(), total_24: totalTax,
    taxable_ss: line''',
    "city: 'Austin'":"city: 'Albany'","state: 'TX'":"state: 'NY'","zip: '78701'":"zip: '12207'",
 }
 for old,new in replacements.items():
  if old not in src: raise ValueError(f'Pinned pattern not found: {old}')
  src=src.replace(old,new)
 (HERE/'ustaxes-overlay.ts').write_text(src)
 cp=subprocess.run(['node','-r','ts-node/register','-r','tsconfig-paths/register',str(HERE/'ustaxes-overlay.ts'),
          str(HERE/'ustaxes-input.json'),str(HERE/'ustaxes-native-output.json')],cwd=UST,text=True,capture_output=True,
          timeout=300,env={**os.environ,'NODE_PATH':str(UST/'node_modules'),'TS_NODE_PROJECT':str(UST/'oracle/tsconfig.json'),'TS_NODE_TRANSPILE_ONLY':'1'})
 (HERE/'ustaxes-stderr.log').write_text(cp.stderr); (HERE/'ustaxes-stdout.log').write_text(cp.stdout)
 cp.check_returncode()
 fields={'salt_5e':'salt_5e','agi_11b':'agi','itemized_12e':'native_itemized_12e','taxable_15':'taxable_income','regular_16':'regular_tax',
         'amti_6251_4':'amti_6251_4','tmt_6251_9':'tmt_6251_9','amt_6251_11':'amt_6251_11','federal_18':'federal_18',
         'form8959':'additional_medicare','total_24':'total_24'}
 raw=load(HERE/'ustaxes-native-output.json')
 dump(HERE/'ustaxes-native.json',dict(engine='UsTaxes',version=rev,mapping=fields,
        rows={i:{k:a[v] for k,v in fields.items() if v in a} for i,a in raw.items()},
        failures={i:a for i,a in raw.items() if 'error' in a or 'harness_error' in a},
        node=subprocess.check_output(['node','--version'],text=True).strip()))

def aggregate(rows):
 refs={r['id']:reference(r) for r in rows}
 alt={r['id']:reference(r,True) for r in rows}
 summaries=[]; results=[]
 for n in ('taxcalc','ustaxes'):
  p=HERE/f'{n}-native.json'
  if not p.exists(): continue
  run=load(p); summaries.append(dict(engine=n,version=run['version'],native_sha=digest(p)))
  for r in rows:
   id=r['id']; native=run['rows'].get(id,{}); ref=refs[id]; bad=alt[id]
   raw_delta={k:f(D(str(v))-D(str(ref[k]))) for k,v in native.items() if type(v) in (int,float)}
   whole_delta={k:usd(native[k])-usd(ref[k]) for k in raw_delta}
   results.append(dict(engine=n,id=id,native=native,raw_difference=raw_delta,whole_dollar_difference=whole_delta,
      salt_matches_early_halving=usd(native['salt_5e'])==usd(bad['salt_5e']) if 'salt_5e' in native else None))
 dump(HERE/'comparison.json',dict(year=2025,fixture_sha=digest(HERE/'fixtures.json'),sources=SOURCE, engines=summaries,
      reference=refs,early_halving_counterfactual_inferred=alt,rows=results))
 for n in summaries:
  selected=[r for r in results if r['engine']==n['engine'] and 'salt_5e' in r['whole_dollar_difference']]
  field_counts=Counter(k for row in selected for k,d in row['whole_dollar_difference'].items() if d)
  peak={k:max((abs(r['raw_difference'].get(k,0)) for r in selected),default=0) for k in field_counts}
  print(n['engine'], len(selected),dict(field_counts),peak)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('stage',choices=['fixtures','taxcalc','ustaxes','compare'])
 stage=p.parse_args().stage
 if stage=='fixtures': dump(HERE/'fixtures.json',generate())
 else:
  rows=load(HERE/'fixtures.json')
  {'taxcalc':taxcalc,'ustaxes':ustaxes,'compare':aggregate}[stage](rows)
