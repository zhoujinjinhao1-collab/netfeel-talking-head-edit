from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import json,os,sys,tempfile,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import materials as m
import assemble as a
import rough_cut
from resolve_mixkit import parse_page

class StudioBoundaries(unittest.TestCase):
 def test_rough_cut_preserves_order(self):
  valid={'reviewed':True,'segments':[{'in':1,'out':2},{'in':3,'out':4}]}
  self.assertEqual(len(rough_cut.validate(valid,5)),2)
  for invalid in [{'reviewed':False,'segments':valid['segments']},{'reviewed':True,'segments':[{'in':3,'out':4},{'in':1,'out':2}]},{'reviewed':True,'segments':[{'in':0,'out':8}]}]:
   with self.assertRaises(ValueError):rough_cut.validate(invalid,5)
 def test_cues_cannot_escape_scene(self):
  scene={'start':0,'end':3,'action':'link','data':{'left':'条件','right':'要求','linkAt':4}}
  with self.assertRaises(ValueError):a.validate_scenes([scene],3)
  scene['data']['linkAt']=1;self.assertEqual(a.validate_scenes([scene],3),[scene])
 def test_unready_media_is_not_imported(self):
  with tempfile.TemporaryDirectory() as td:
   handoff=Path(td)/'handoff.json';handoff.write_text(json.dumps({'units':[{'selections':[{'id':'C1','ready':False}]}]}),encoding='utf-8')
   p={'selection':'C1','start':0,'end':1,'x':10,'y':10,'w':300,'h':300}
   with self.assertRaisesRegex(ValueError,'not ready'):a.bindings({'placements':[p]},handoff,2)
   p['required']=False;bound,gaps,_=a.bindings({'placements':[p]},handoff,2);self.assertEqual(bound,[]);self.assertEqual(len(gaps),1)
 def test_changed_source_is_not_imported(self):
  with tempfile.TemporaryDirectory() as td:
   f=Path(td)/'image.jpg';f.write_bytes(b'changed');h=Path(td)/'handoff.json'
   c={'id':'C1','ready':True,'kind':'image','file':str(f),'clip_sha256':'0'*64,'visual':{'status':'match'},'rights':{'status':'user_supplied'},'source':{'locator':'user test'}}
   h.write_text(json.dumps({'units':[{'selections':[c]}]}),encoding='utf-8')
   with self.assertRaisesRegex(ValueError,'changed'):a.bindings({'placements':[{'selection':'C1','start':0,'end':1,'x':10,'y':10,'w':300,'h':300}]},h,2)
 def test_pexels_uses_current_video_endpoint(self):
  with patch.dict(os.environ,{'PEXELS_API_KEY':'test-key-never-output'}),patch.object(m,'get_json',return_value={'videos':[]}) as request:
   rows,data=m.pexels('study','video',1);url,headers=request.call_args.args;self.assertTrue(url.startswith('https://api.pexels.com/v1/videos/search?'));self.assertEqual(headers['Authorization'],'test-key-never-output');self.assertEqual(rows,[])
 def test_mixkit_parser_is_unreviewed(self):
  url='https://mixkit.co/free-stock-video/test-item-123/'
  row=parse_page(url,'<title>Fixture only</title><a href="/license/#videoFree">license</a><video src="https://assets.mixkit.co/videos/123/123-720.mp4"></video>')
  self.assertEqual(row['rights']['status'],'unreviewed');self.assertEqual(row['visual']['status'],'unreviewed');self.assertTrue(row['download_url'].endswith('.mp4'))
  with self.assertRaises(ValueError):parse_page('https://example.org/not-mixkit', '')
 def test_stock_cannot_be_specific_evidence(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);script=root/'script.txt';script.write_text('核实这条要求',encoding='utf-8');project=root/'project';m.initialize(SimpleNamespace(script=str(script),dest=str(project),mode='mixed',speech_speed=None));needs=m.load(project/'needs.json');needs[0]['purpose']='evidence';m.save(project/'needs.json',needs)
   f=root/'test.jpg';f.write_bytes(b'not used');assets={'A1':{'id':'A1','kind':'image','provider':'pexels','source':{'authority':'stock'},'visual':{'status':'match'},'rights':{'status':'permitted'},'local_path':str(f),'sha256':m.sha(f)}};m.save(project/'assets.json',assets)
   with self.assertRaisesRegex(ValueError,'stock'):m.do_choose(SimpleNamespace(project=str(project),unit='U001',asset='A1',reason='must not pass',source_in=None,source_out=None))

if __name__=='__main__':unittest.main()
