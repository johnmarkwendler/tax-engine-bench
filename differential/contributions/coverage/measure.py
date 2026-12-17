"""Count exact legal predicate witnesses without mutating the frozen grid."""
from collections import Counter
from fractions import Fraction
from pathlib import Path
import hashlib,json
here=Path(__file__).resolve().parent
p=here.parents[1]/'statutory/tb-001/sweep/fixtures.json'
raw=p.read_bytes()
data=json.loads(raw)
assert len(data)==1980 and len({r['id'] for r in data})==1980
hits={}
def add(k,r):
 h=hits.setdefault(k,{'count':0,'first_case':r['id']});h['count']+=1
predicates=['liability_zero','paid_lte_floor','paid_gt_floor','magi_below_threshold','magi_at_threshold','magi_strict_phase','magi_at_floor_threshold','magi_above_floor_threshold','paid_lt_cap','paid_eq_cap','paid_gt_cap','cap_fractional','paid_lt_cap_without_fastpath','paid_eq_cap_without_fastpath','paid_gt_cap_without_fastpath','spouse_itemizes_true','spouse_itemizes_false']
for r in data:
 mfs=r['filing_status']=='married_separate'
 t=250000 if mfs else 500000
 f=5000 if mfs else 10000
 m=r["magi"]; paid=r["property_tax"]
 # Avoid floating point for legal tie and rounding branches.
 cap=Fraction(max(10000,40000-max(0,m-t)*Fraction(3,10)),2 if mfs else 1)
 a=[]
 if paid==0:a.append('liability_zero')
 a.append('paid_lte_floor' if paid<=f else 'paid_gt_floor')
 a.append('magi_below_threshold' if m<t else 'magi_at_threshold' if m==t else 'magi_strict_phase' if m<t+100000 else 'magi_at_floor_threshold' if m==t+100000 else 'magi_above_floor_threshold')
 relation='paid_lt_cap' if paid<cap else 'paid_eq_cap' if paid==cap else 'paid_gt_cap'
 a.append(relation)
 if paid>f:a.append(relation+'_without_fastpath')
 if cap.denominator!=1:a.append('cap_fractional')
 a.append('spouse_itemizes_true' if r['spouse_itemizes'] else 'spouse_itemizes_false')
 for k in a:
  add(k,r);add(r['filing_status']+'/'+k,r)
statuses=sorted({r['filing_status'] for r in data})
scope=predicates+[s+'/'+k for s in statuses for k in predicates]
out={'fixture_sha256':hashlib.sha256(raw).hexdigest(),'cases':len(data),'status_totals':Counter(r['filing_status'] for r in data),'witnesses':{k:hits.get(k,{'count':0,'first_case':None}) for k in scope},
     'note':'Overlapping semantic conditions, not engine branch instrumentation. Whole dollar form-rounding is separate. Without fastpath means IRS worksheet line 1 exceeds filing-status floor.'}
print(json.dumps(out,indent=2))
