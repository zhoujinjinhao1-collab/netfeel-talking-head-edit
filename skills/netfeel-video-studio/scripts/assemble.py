"""Bind reviewed media to the semantic timeline and build a standalone project."""
import argparse,copy,json,math,re,shutil,subprocess,sys,tempfile
from pathlib import Path
from common import SKILL,setup_path,probe,sha,load,save,run
import build_base
ACTIONS={'swap','stop','questions','strike','fit','branches','link','clock','timeline','conclusion','text'}
def finite(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def rect(r):
 if not all(finite(r.get(k)) for k in ['x','y','w','h']) or not (r['w']>0 and r['h']>0 and r['x']>=0 and r['y']>=0 and r['x']+r['w']<=1080 and r['y']+r['h']<=1920):raise ValueError('Rectangle must fit the portrait canvas')
 return r
def validate_scenes(scenes,duration):
 previous=0
 for s in scenes:
  if not finite(s.get('start')) or not finite(s.get('end')) or not 0<=s['start']<s['end']<=duration+.001 or s['start']<previous:raise ValueError('Semantic scenes must be ordered and non-overlapping')
  previous=s['end']
  if s.get('action') not in ACTIONS or s.get('layout','presenter') not in {'presenter','paper','dark'}:raise ValueError('Unsupported semantic action/layout')
  if s.get('box'):rect(s['box'])
  presenter=s.get('presenter',{})
  if presenter.get('mode','full') not in {'full','window','hidden'}:raise ValueError('Unsupported presenter mode')
  if presenter.get('rect'):rect(presenter['rect'])
  if presenter.get('crop'):
   crop=presenter['crop']
   if not all(finite(v) for v in crop.values()) or crop.get('width',1)<=0:raise ValueError('Invalid presenter crop')
  for key in ['at','subtitleY','fontSize','bodyY','noteY','sourceY','rotate']:
   if key in s and not finite(s[key]):raise ValueError('Invalid semantic numeric field '+key)
  if 'at' in s and not s['start']<=s['at']<s['end']:raise ValueError('Action cue outside its scene')
  if 'subtitleY' in s and not 0<=s['subtitleY']<=1850:raise ValueError('Subtitle position outside canvas')
  d=s.get('data',{})
  if not isinstance(d,dict):raise ValueError('Semantic data must be an object')
  for key in ['verbAt','subAt','strikeAt','correctionAt','fitAt','linkAt','lateAt','mergeAt','recapAt']:
   if key in d and (not finite(d[key]) or not s['start']<=d[key]<s['end']):raise ValueError('Action cue outside its scene')
  if len(d.get('items',[]))>4:raise ValueError('Use at most four branches/questions per scene')
  for item in d.get('items',[]):
   if not isinstance(item,dict) or not isinstance(item.get('text'),str) or ('at' in item and (not finite(item['at']) or not s['start']<=item['at']<s['end'])):raise ValueError('Invalid semantic item')
  motion=s.get('direction')
  if motion:
   if motion.get('motion') not in {'native','connect','write','tickets','press','shake','stage'}:raise ValueError('Unsupported matched motion')
   beats=motion.get('beats',[])
   if len(beats)>5 or any(not isinstance(item.get('text'),str) or not item['text'].strip() or not finite(item.get('at')) or not s['start']<=item['at']<s['end'] for item in beats):
    raise ValueError('Use 1–5 short beats within a scene, or none for native motion')
   if [item['at'] for item in beats]!=sorted(item['at'] for item in beats):
    raise ValueError('Use a chronological order for text beats')
   reaction=motion.get('reaction')
   if reaction and (not all(finite(reaction.get(k)) for k in ('at','end')) or not s['start']<=reaction['at']<reaction['end']<=s['end'] or not finite(reaction.get('amount',.06)) or not 0<reaction.get('amount',.06)<=.15):
    raise ValueError('Invalid presenter reaction range or zoom')
  if s['action']=='timeline' and len(d.get('ticks',[]))>8:raise ValueError('Too many timeline ticks for readable labels')
 return scenes
def bindings(plan,handoff,duration):
 source=load(handoff) if handoff else {'units':[]};selected={c['id']:c for u in source.get('units',[]) for c in u.get('selections',[])};assets={}
 if handoff and (handoff.parent/'assets.json').is_file():assets=load(handoff.parent/'assets.json')
 result=[];gaps=[]
 for i,p in enumerate(plan.get('placements',[])):
  identity=p.get('selection');c=selected.get(identity)
  try:
   if not c or not c.get('ready'):raise ValueError('Selection is not ready')
   if c.get('kind') not in {'image','video'} or c.get('visual',{}).get('status') not in {'match','illustrative'} or c.get('rights',{}).get('status') not in {'permitted','user_supplied'}:raise ValueError('Visual and rights review required')
   if not c.get('source',{}).get('url') and not c.get('source',{}).get('locator'):raise ValueError('Source provenance required')
   if c['rights']['status']=='permitted' and (not c['rights'].get('name') or not c['rights'].get('url')):raise ValueError('Specific license record required')
   file=Path(c['file']).resolve();expected=c.get('clip_sha256') or c.get('file_sha256') or c.get('sha256') or assets.get(c.get('asset_id'),{}).get('sha256')
   if not file.is_file() or not expected or sha(file)!=expected:raise ValueError('Selected media is missing, changed or lacks its checksum')
   a,b=p.get('start'),p.get('end');rate=p.get('playbackRate',1)
   if not all(finite(x) for x in [a,b,rate]) or not 0<=a<b<=duration+.001 or not .25<=rate<=4:raise ValueError('Invalid placement range or playback rate')
   box=rect(p);meta=probe(file);video=next((s for s in meta['streams'] if s['codec_type']=='video'),None)
   if not video or not video.get('width') or not video.get('height'):raise ValueError('Media has no decodable visual stream')
   if c['kind']=='video':
    if not c.get('clip_path') or not c.get('clip_sha256'):raise ValueError('Extract the reviewed source interval before importing video')
    available=float(video.get('duration') or meta['format']['duration'])
    if (b-a)*rate>available+.035:raise ValueError('Placement is longer than the actual video; do not silently freeze or loop it')
   fit=p.get('fit','contain')
   if fit not in {'contain','cover'}:raise ValueError('Use contain or cover')
   zoom=p.get('zoom',[1,1])
   if len(zoom)!=2 or not all(finite(x) and 1<=x<=1.3 for x in zoom):raise ValueError('Invalid image/camera zoom')
   rotation=p.get('rotate',0)
   if not finite(rotation) or abs(rotation)>15:raise ValueError('Invalid media rotation')
   for mark in p.get('marks',[]):
    if mark.get('type','underline') not in {'underline','circle'} or not all(finite(mark.get(k)) for k in ['x','y','w','h','start','end']) or not (0<=mark['x']<=1 and 0<=mark['y']<=1 and 0<mark['w']<=1 and 0<mark['h']<=1 and mark['x']+mark['w']<=1 and mark['y']+mark['h']<=1 and a<=mark['start']<mark['end']<=b):raise ValueError('Invalid source highlight mark')
   label=p.get('label','')
   if c['visual']['status']=='illustrative' and '示意' not in label:label=(label+' · 场景示意').strip(' ·')
   credit=p.get('credit') or c['rights'].get('attribution','')
   result.append({'selectionId':identity,'kind':c['kind'],'start':a,'end':b,'x':box['x'],'y':box['y'],'w':box['w'],'h':box['h'],'fit':fit,'label':label,'credit':credit,'rotate':rotation,'zoom':zoom,'playbackRate':rate,'marks':p.get('marks',[]),'_file':file,'_record':c,'_index':i})
  except (ValueError,OSError,KeyError,TypeError) as e:
   if p.get('required',True):raise ValueError(f'Placement {identity}: {e}') from e
   gaps.append({'selection':identity,'reason':str(e),'fallback':'retain_presenter_or_existing_diagram'})
 for u in source.get('units',[]):
  if u.get('gap'):gaps.append({'unit':u['unit'].get('id'),'reason':u['gap']})
 return result,gaps,source
def subset_fonts(project,config):
 from fontTools import subset
 text=json.dumps(config,ensure_ascii=False)+(project/'studio.js').read_text(encoding='utf-8')
 for source,dest,family in [('IBMPlexSansSC-SemiBold.otf','Plex.otf','Netfeel Sans SC'),('NotoSerifSC-VF.ttf','Serif.ttf','Netfeel Serif SC')]:
  options=subset.Options();font=subset.load_font(str(SKILL/'assets/fonts'/source),options);sub=subset.Subsetter(options=options);sub.populate(text=text);sub.subset(font)
  names={1:family,2:'SemiBold',3:family.replace(' ','')+'-1',4:family+' SemiBold',6:family.replace(' ','')+'-SemiBold',16:family,17:'SemiBold'}
  for rec in font['name'].names:
   if rec.nameID in names:rec.string=names[rec.nameID].encode(rec.getEncoding(),errors='replace')
  subset.save_font(font,str(project/'assets/fonts'/dest),options)
 shutil.copy2(SKILL/'assets/fonts/OFL-Noto-Serif.txt',project/'assets/fonts/OFL-Noto-Serif.txt')
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for name in ['prepared','captions','plan','dest']:ap.add_argument('--'+name,type=Path,required=True)
 ap.add_argument('--handoff',type=Path);ap.add_argument('--end',type=float);args=ap.parse_args();setup_path()
 if args.dest.exists():ap.error('Use a new project directory')
 plan=load(args.plan);duration=float(probe(args.prepared/'talk.mp4')['format']['duration'])
 if args.end is not None:
  if not finite(args.end) or not 0<args.end<=duration:ap.error('Invalid sample end')
  duration=args.end
 validate_scenes(plan.get('semanticScenes',[]),duration)
 if plan.get('presenterDefaultRect'):rect(plan['presenterDefaultRect'])
 media,gaps,source=bindings(plan,args.handoff,duration)
 # Validate speech and base scenes before the destination is created.
 captions=build_base.read_captions(args.captions);build_base.validate(plan,captions,float(probe(args.prepared/'talk.mp4')['format']['duration']))
 with tempfile.TemporaryDirectory(prefix='studio-plan-') as td:
  base_plan=Path(td)/'plan.json';save(base_plan,plan)
  cmd=[sys.executable,'-X','utf8',str(SKILL/'scripts/build_base.py'),'--prepared',str(args.prepared),'--captions',str(args.captions),'--plan',str(base_plan),'--dest',str(args.dest),'--asset-base',str(args.plan.resolve().parent)]
  if args.end is not None:cmd+=['--end',str(args.end)]
  subprocess.run(cmd,check=True)
 project=args.dest.resolve();dest=project/'assets/broll';dest.mkdir();imported=[]
 for b in media:
  file=b.pop('_file');record=b.pop('_record');index=b.pop('_index');identity='B'+str(index+1).zfill(3)+'-'+sha(file)[:12];target=dest/(identity+file.suffix.lower());shutil.copy2(file,target)
  b['file']=target.relative_to(project).as_posix();b['sha256']=sha(target)
  if b['kind']=='video':
   frames=dest/identity;frames.mkdir();run(['ffmpeg','-n','-v','error','-i',target,'-an','-vf','fps=30,scale=960:-2','-q:v','2','-threads','2',frames/'%05d.jpg']);b['frames']=frames.relative_to(project).as_posix();b['fps']=30;b['frameCount']=len(list(frames.glob('*.jpg')))
   if not b['frameCount']:raise ValueError('No B-roll frames decoded: '+str(b['selectionId']))
  imported.append({'placement':copy.deepcopy(b),'sourceRecord':record})
 config=load(project/'film.json');config.update(semanticScenes=plan.get('semanticScenes',[]),broll=media,presenterDefaultRect=plan.get('presenterDefaultRect',{'x':595,'y':850,'w':420,'h':570}))
 if 'matching' in plan:config['matching']=plan['matching']
 save(project/'film.json',config);(project/'config.js').write_text('window.FILM = '+json.dumps(config,ensure_ascii=False)+';\n',encoding='utf-8');save(project/'plan-original.json',plan)
 subset_fonts(project,config)
 text=(project/'index.html').read_text(encoding='utf-8').replace('</head>','<link rel="stylesheet" href="studio.css"></head>').replace('<script src="scene.js"></script>','<script src="scene.js"></script><script src="studio.js"></script>');(project/'index.html').write_text(text,encoding='utf-8');build_base.make_preview(project)
 if 'matching' in plan:
  entry=project/'index.html'
  text=entry.read_text(encoding='utf-8').replace('</head>','<link rel="stylesheet" href="direction.css"></head>').replace('</body>','<script src="direction.js"></script></body>')
  entry.write_text(text,encoding='utf-8');build_base.make_preview(project)
  save(project/'三库匹配记录.json',plan['matching'])
 save(project/'来源/素材导入记录.json',{'schema':'studio-import/1','placements':imported,'gaps':gaps,'voiceSource':'assets/talk.mp4','brollAudio':'muted','sourceHandoff':str(args.handoff.resolve()) if args.handoff else None})
 if args.handoff:shutil.copy2(args.handoff,project/'来源/素材交接快照.json')
 save(project/'素材缺口.json',gaps);build=load(project/'build.json');build['planInput']=str(args.plan.resolve());build['studioVersion']='1.0.0';save(project/'build.json',build)
 (project/'工程说明.txt').write_text('网感口播·素材融合工程\npreview.html支持播放和拖动；index.html为确定性渲染入口。\nconfig.js为运行数据，film.json为同版快照；studio.js/studio.css为语义动效；scene.js/style.css为基础字幕与镜头。\n素材实际复制到assets/broll，视频逐帧播放并静音，来源与缺口分别保留。\nassets/talk.mp4与speed.json记录已处理原声，不重复加速。\n这是HTML/JS工程，不是剪映/PR工程；发布前核对来源、条件与署名。\n',encoding='utf-8')
 print(json.dumps({'project':str(project),'videoBroll':sum(b['kind']=='video' for b in media),'imageBroll':sum(b['kind']=='image' for b in media),'gaps':len(gaps),'semanticScenes':len(config['semanticScenes'])},ensure_ascii=False))
if __name__=='__main__':main()
