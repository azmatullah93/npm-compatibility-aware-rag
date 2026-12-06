import copy
import unittest
from run import admit, check_baseline, hits_for, score, selected_documents

class RobustnessTests(unittest.TestCase):
    def setUp(self):
        self.docs=[{'id':f'{p}-{i}','package':p} for p in ('a','b','c') for i in range(13)]

    def test_nested_selection_and_realized_counts(self):
        sets=[selected_documents(self.docs,3,r) for r in (0,.1,.25,.5)]
        self.assertEqual([len(s) for s in sets],[0,3,9,21])
        self.assertTrue(all(a<=b for a,b in zip(sets,sets[1:])))
        for p in ('a','b','c'):
            self.assertEqual(sum(x.startswith(p+'-') for x in sets[-1]),7)

    def test_selection_is_reproducible_and_nonmutating(self):
        original=copy.deepcopy(self.docs)
        self.assertEqual(selected_documents(self.docs,5,.25),selected_documents(list(reversed(self.docs)),5,.25))
        self.assertEqual(self.docs,original)

    def test_missing_is_fail_closed(self):
        for mode in ('exact','range'):
            for original in (True,False):
                self.assertFalse(admit(mode,original,True,'missing'))
                self.assertEqual(admit(mode,original,False,'missing'),original)

    def test_corruption_flips_both_directions(self):
        for mode in ('exact','range'):
            self.assertFalse(admit(mode,True,True,'flipped'))
            self.assertTrue(admit(mode,False,True,'flipped'))

    def test_unfiltered_is_invariant(self):
        for scenario in ('missing','flipped'):
            for original in (True,False):
                self.assertTrue(admit('unconstrained',original,True,scenario))

    def test_frozen_oracle_does_not_follow_corruption(self):
        task={'id':'t'}
        eligibility={('t','range','good'):True,('t','range','bad'):False}
        hits=hits_for(['bad','good'],task,'range',eligibility,{'good','bad'},'flipped')
        self.assertEqual(hits,['bad'])
        observed=score(hits,'good',{'good':True,'bad':False},False)
        self.assertEqual(observed['top1'],0)
        self.assertEqual(observed['author_label_violation'],1)
        self.assertEqual(eligibility[('t','range','good')],True)

    def test_abstention_and_reciprocal_rank(self):
        self.assertEqual(score([],'g',{},False)['abstained'],1)
        self.assertEqual(score(['a','g'],'g',{'a':True,'g':True},True)['mrr3'],.5)

    def test_baseline_gate_rejects_wrong_ranking_and_score(self):
        actual={('t','bm25_exact'):{'ranked_ids':'g','top1':1,'recall3':1,'mrr3':1,'abstained':0}}
        old={('t','bm25_exact'):{'ranked_ids':'g','top1_correct':'1','recall_at3':'1','mrr_at3':'1','abstained':'0'}}
        check_baseline(actual,old)
        corrupt=copy.deepcopy(old);corrupt[('t','bm25_exact')]['ranked_ids']='bad'
        with self.assertRaises(ValueError):check_baseline(actual,corrupt)
        corrupt=copy.deepcopy(old);corrupt[('t','bm25_exact')]['top1_correct']='0'
        with self.assertRaises(ValueError):check_baseline(actual,corrupt)

if __name__=='__main__':unittest.main()
