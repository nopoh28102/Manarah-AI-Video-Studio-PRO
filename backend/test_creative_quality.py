import copy,tempfile,os,unittest
from pathlib import Path
from unittest.mock import patch
from creative_quality import QualityLoop,settings,lint,local_repair
from motion_compiler import validate,render
from executive_director import plan_idea,execute

def poor():
    return validate({'version':1,'name':'Lesson','preset':'draft','duration':3,'background':'#FFFFFF','elements':[{'kind':'text','text':'Lesson','color':'#EEEEEE','fontSize':.1,'keyframes':[{'t':0,'x':.02,'y':.5,'scale':1,'opacity':1},{'t':3,'x':.02,'y':.5,'scale':1,'opacity':1}]}]})

class QualityTests(unittest.TestCase):
    def test_local_real_repair_in_director(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d,patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'db.sqlite')}):
            p=plan_idea('Lesson','draft');p['scenes'][0].update(route='original-motion',duration=3,originalScene=poor())
            r=execute(p,Path(d)/'out.mp4',quality_options={'approved':True,'mode':'local','maxScenes':1,'maxCalls':0})
            q=r['creativeQuality'];row=q['scenes'][0]
            self.assertEqual(q['calls'],0);self.assertEqual(row['choice'],'after')
            self.assertGreater(len(row['beforeIssues']),len(row['afterIssues']))
            self.assertTrue(row['afterTechnical']['decoded']);self.assertTrue(r['review']['decoded'])
            self.assertTrue(Path(row['before']).is_file());self.assertTrue(Path(row['after']).is_file())
            self.assertEqual(r['project']['clips'][0]['engineMetadata']['editableProps']['scene']['elements'][0]['text'],'Lesson')
    def test_cloud_four_calls_and_rollback_on_changed_text(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d,patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'db.sqlite')}):
            base=render(poor());calls=[]
            def see(path,times):
                calls.append('frames');self.assertTrue(Path(path).is_file())
                return [{'time':t,'description':'visible title'} for t in times]
            def ask(provider,prompt,**kw):
                calls.append(provider)
                if provider=='antigravity':return {'change':True,'design':local_repair(poor())}
                return {'choice':'after','reason':'The title is centered and darker'}
            opts=settings({'approved':True,'mode':'cloud','maxScenes':3,'maxCalls':4})
            q=QualityLoop(opts,ask,see);out=q.review(0,base)
            self.assertEqual(calls,['frames','antigravity','frames','codex'])
            self.assertNotEqual(out['output'],base['output'])
            self.assertEqual(q.review(1,base),base);self.assertEqual(q.calls,4)
            changed=local_repair(poor());changed['elements'][0]['text']='Invented claim'
            q=QualityLoop(opts,lambda *a,**kw:{'change':True,'design':changed},see)
            self.assertEqual(q.review(0,base),base);self.assertEqual(q.calls,2)
    def test_failed_review_keeps_original(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d,patch.dict(os.environ,{'MANARAH_DB':str(Path(d)/'db.sqlite')}):
            base=render(poor())
            def fail(*a,**k):raise RuntimeError('offline')
            q=QualityLoop(settings({'approved':True,'mode':'cloud','maxCalls':4}),see=fail)
            self.assertEqual(q.review(0,base),base);self.assertEqual(q.calls,1)
    def test_consent_and_therapy_guard(self):
        with self.assertRaises(PermissionError):settings({'mode':'cloud','maxCalls':4})
        with self.assertRaises(PermissionError):settings({'approved':True,'mode':'cloud','maxCalls':4},therapy=True)
        with self.assertRaises(ValueError):settings({'approved':True,'mode':'local'},legacy_review=True)
