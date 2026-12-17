import unittest
from adapters.run_lexifina_lean import canonical_case, normalize
class LexifinaContract(unittest.TestCase):
    def setUp(self):
        self.model=canonical_case({"id":"sample","filing_status":"single","state":"CA","ages":[40],"w2_box1":[125000]},2025)
        self.raw={"country":"US","currency":"USD","incomeTax":19067,"surtaxes":{"NIIT":0,"AdditionalMedicare":0},
                  "detail":{"taxYear":2025,"filing":["single"],"agi":125000,"standardDeduction":15750,"deduction":15750,
                            "taxableIncome":109250,"regularTax":19067,"seTax":0,"refundableCredits":0,"nonrefundableCredits":0,"amt":0}}
    def test_scoped_line24(self):
        native={**self.raw["detail"],"id":"sample","totalTax":19067}
        self.raw["incomeTax"]=18067
        self.assertEqual(normalize(self.raw,self.model,native)[0]["total_tax_24"],19067)
    def test_native_cli_mismatch_is_not_normalized(self):
        native={**self.raw["detail"],"id":"sample","totalTax":19067,"regularTax":19066}
        with self.assertRaisesRegex(ValueError,"regular_tax_16"): normalize(self.raw,self.model,native)
    def test_missing_not_zero(self):
        del self.raw["detail"]["refundableCredits"]
        vals,unsupported=normalize(self.raw,self.model)
        self.assertNotIn("total_tax_24",vals)
        self.assertIn("total_tax_24",unsupported)
    def test_year_guard(self):
        self.raw["detail"]["taxYear"]=2026
        with self.assertRaises(ValueError): normalize(self.raw,self.model)
