import {readFileSync} from 'node:fs';
const historical=process.env.INVARO_HISTORICAL==='1';
const pin=historical?'72e1fc73ce0454c20c2fa6e8f7b7b41cd292e261':'af4a2a1ec7e348d0f30d57ccee91eb58353d4b98';
const src=new URL('../../.cache/engine-candidates/'+(historical?'invaro-pre-busl':'invaro')+'/',import.meta.url);
const {getCorpus}=await import(new URL('packages/corpus-us-federal/dist/index.js',src));
const {evaluate,coerceFacts}=await import(new URL('packages/core/dist/index.js',src));
const corpus=getCorpus(),asOf='2025-12-31';
const read=p=>JSON.parse(readFileSync(p,'utf8'));
const fsMap={single:'single', married_joint:'mfj',married_separate:'mfs',head_of_household:'hoh'};
const basic={'agi_11b':'agi','standard_deduction_12e':'deduction_election','taxable_income_15':'taxable_income','regular_tax_16':'income_tax_before_credits'};
const hashed={};
function doCase(id,plain,targets){
  const facts=coerceFacts(corpus,plain), vals={};
  for(const [field,target] of Object.entries(targets)){
    try {
      const {proof}=evaluate(corpus,facts,{asOf,target:'us.federal.'+target});
      const v=proof.root.value;
      if(v.type!=='money'||!/^[-]?\d+$/.test(v.value))throw Error('Nonmonetary result');
      vals[field]={cents:v.value,artifact:proof.artifactHash,defaultCount:proof.assumptions?.length??null};
      hashed.corpusMerkleRoot=proof.corpus.merkleRoot;
    }catch(e){vals[field]={error:String(e)};}
  }
  return {id,native_input:plain,raw:vals};
}
const cents=v=>typeof v?.cents==='string'?BigInt(v.cents):null;
function actual(v){return v===null?null:Number((v<0n?-1n:1n)*((v<0n?-v:v)+50n)/100n);}
function cal(c){
  if(!['single','married_joint'].includes(c.filing_status)||c.ages.some(a=>a<18||a>=65))throw Error('Outside calibration scope');
  const row=doCase(c.id,{filingStatus:fsMap[c.filing_status],wages:c.w2_box1.reduce((a,b)=>a+b,0),taxableInterest:c.taxable_interest??0},{...basic,line22:'income_tax_after_credits',line23:'other_taxes'});
  const a=cents(row.raw.line22),b=cents(row.raw.line23);
  row.raw.total_tax_24=a===null||b===null?{error:'Line 22 or 23 unavailable'}:{cents:(a+b).toString(),provenance:'Line 22 plus line 23 (native components)'};
  row.checks=Object.fromEntries(Object.entries(c.expected??{}).map(([k,v])=>[k,{expected:v,observed:actual(cents(row.raw[k])),matches:actual(cents(row.raw[k]))===v}]));
  return row;
}
const mode=process.argv[2], input=read(process.argv[3]);
let rows;
if(mode==='cal')rows=input.cases.map(cal);
else if(mode==='regressions') rows=input.filter(c=>c.id.startsWith('eitc-')||/^brackets-(99999|100000|100001)$/.test(c.id)).map(c=>{
 if(c.provision==='brackets')return cal({...c.facts,id:c.id,expected:c.expected});
 const f=c.facts;
 const row=doCase(c.id,{filingStatus:fsMap[f.filing_status],wages:f.w2_box1[0],taxableInterest:f.taxable_interest??0,qualifyingChildren:f.dependents.length,isAtLeastAge25:f.ages[0]>=25,isAge65OrOlder:f.ages[0]>=65},{eitc_27a:'eitc'});
 row.expected=c.expected.eitc_27a;
 row.observed=actual(cents(row.raw.eitc_27a));
 row.matches=row.observed===row.expected;
 return row;
});
else if(mode==='iso') rows=Object.entries(input.scenarios).map(([id,c])=>{
 const s=Number(id.match(/(\d+)$/)[1]);
 const row=doCase(id,{filingStatus:'mfs',wages:300000,spouseItemizes:true,stateAndLocalTaxesPaid:40000,charitableCashContributions:35000,amtIsoExerciseSpread:s,medicareWages:300000},{salt_5e:'salt_deduction',amt_6251_11:'amt',line22:'income_tax_after_credits',line23:'other_taxes'});
 const a=cents(row.raw.line22),b=cents(row.raw.line23);
 row.raw.total_24=a===null||b===null?{error:'Line 22 or 23 unavailable'}:{cents:(a+b).toString()};
 row.expected=c.legal_worksheet;
 return row;
});
else if(mode==='salt')rows=input.map(c=>{
  const r=doCase(c.id,{filingStatus:fsMap[c.filing_status],wages:c.w2.reduce((a,b)=>a+b,0), stateAndLocalTaxesPaid:c.property_tax,spouseItemizes:c.spouse_itemizes,charitableCashContributions:c.cash_charity},{salt_5e:'salt_deduction'});
  const s=fsMap[c.filing_status]==='mfs', threshold=s?250000:500000;
  let ex=4000000n-30n*BigInt(Math.max(0,c.magi-threshold));
  if(ex<1000000n)ex=1000000n;
  if(s)ex=(ex+1n)/2n;
  if(ex>BigInt(100*c.property_tax))ex=BigInt(100*c.property_tax);
  r.expected_cents=ex.toString();
  r.matches=cents(r.raw.salt_5e)===ex;
  return r;
});
else throw Error('choose cal or salt');
console.log(JSON.stringify({candidate:historical?'Invaro OpenTax historical AGPL-3.0':'Invaro OpenTax v0.53.0 BUSL-1.1 (evaluation only)',pin,asOf,...hashed,rows},null,2));
