import unittest,tempfile,os,json
from pathlib import Path
from unittest.mock import patch
from story_intelligence import build_evidence,context_at
from visual_explainer import plan_cues
from art_direction import apply_plan,styled_scene,STYLES
from executive_director import plan_idea,execute
class StoryArtTests(unittest.TestCase):
    def test_source_to_edited_timeline(self):
        p={'clips':[{'path':'source','start':4,'end':8,'speed':2,'reverse':True}]}
        r={'therapySafeGuard':True,'clips':[{'path':'source','start':0,'end':10,'shotChanges':[5,7],'silences':[[5,6]],'visualObservations':[{'time':7,'description':'visible object'}]}]}
        rows=build_evidence(p,r)
        self.assertEqual(rows[0]['shotChanges'],[.5,1.5])
        self.assertEqual(rows[0]['protected'],[[1.,1.5]])
        self.assertTrue(context_at(1,1.4,rows)['protectedPause'])
    def test_ai_sample_covers_ending_and_rejects_unseen_ids(self):
        cues=[{'start':i*4,'end':i*4+3,'text':'Topic '+str(i)} for i in range(200)]
        def ask(provider,prompt):
            self.assertIn('Topic 199',prompt)
            return {'scenes':[{'id':199,'route':'original-motion','stockQuery':'simple objects'},{'id':1,'title':'unseen'}]}
        r=plan_cues(cues,800,3,'codex',ask=ask)
        self.assertEqual([s['start'] for s in r['scenes']],[796])
        self.assertEqual(r['scenes'][0]['route'],'original-motion')
    def test_protected_pause_omitted(self):
        evidence=[{'start':0,'end':10,'shotChanges':[],'protected':[[1,3]],'silences':[],'observations':[]}]
        r=plan_cues([{'start':1,'end':4,'text':'first'},{'start':5,'end':8,'text':'second'}],10,3,evidence=evidence)
        self.assertEqual([s['start'] for s in r['scenes']],[5])
    def test_art_direction_real_render(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d,patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'db.sqlite')}):
            p=plan_idea('شرح الذاكرة','draft')
            p['scenes'][0].update(duration=3,items=['استقبال','احتفاظ'],templateId='scientific-diagram')
            plan=apply_plan(p,'editorial')
            self.assertEqual(p['scenes'][0]['route'],'auto')
            r=execute(plan,Path(d)/'art.mp4')
            design=r['project']['clips'][0]['engineMetadata']['editableProps']['scene']
            self.assertEqual(design['background'],STYLES['editorial']['background'])
            self.assertTrue(r['review']['decoded'])
            self.assertEqual(r['artDirection']['style'],'editorial')
    def test_explicit_routes_preserved(self):
        p=plan_idea('one\ntwo','draft');p['scenes'][1]['route']='stock'
        r=apply_plan(p,'clinical')
        self.assertEqual(r['scenes'][1]['route'],'stock')
        self.assertEqual(r['artDirection']['scenes'],1)
