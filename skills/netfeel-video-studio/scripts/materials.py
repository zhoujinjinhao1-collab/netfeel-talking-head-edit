"""Script-to-B-roll workspace, real-source search, review, clip preparation and reports.

Semantic planning and visual/license judgments belong to the assistant; the CLI
records evidence and enforces a truthful handoff rather than inventing them.
"""
import argparse,contextlib,csv,datetime,hashlib,html,json,math,mimetypes,os,re,shutil,subprocess,sys,urllib.parse,urllib.request,uuid,zipfile
from pathlib import Path
from html.parser import HTMLParser
from xml.etree import ElementTree

VERSION='1.0.0-studio'
MEDIA={'.jpg':'image','.jpeg':'image','.png':'image','.webp':'image','.bmp':'image','.mp4':'video','.mov':'video','.webm':'video','.ogv':'video','.mkv':'video','.avi':'video'}
RIGHTS_READY={'permitted','user_supplied'}
VISUAL_READY={'match','illustrative'}
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,value):
    p=Path(p);temp=p.with_name(p.name+'.tmp');temp.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8');os.replace(temp,p)
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def short(value):return hashlib.sha256(value.encode('utf-8')).hexdigest()[:14]
def run(args):
    r=subprocess.run([str(x) for x in args],capture_output=True)
    if r.returncode:raise ValueError(r.stderr.decode('utf-8','replace')[-2000:])
    return r.stdout.decode('utf-8','replace')
def setup_path():
    if os.name=='nt':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,'Environment') as k:extra=winreg.QueryValueEx(k,'Path')[0]
            os.environ['PATH']+=os.pathsep+os.path.expandvars(extra)
        except OSError:pass
def probe(file):
    if not shutil.which('ffprobe'):return {'probe_status':'unavailable'}
    try:
        d=json.loads(run(['ffprobe','-v','error','-show_format','-show_streams','-of','json',file]));v=next((s for s in d.get('streams',[]) if s.get('codec_type')=='video'),{})
        duration=v.get('duration') or d.get('format',{}).get('duration');rotation=next((s.get('rotation',0) for s in v.get('side_data_list',[]) if 'rotation' in s),0)
        width,height=v.get('width'),v.get('height')
        if abs(float(rotation))%180==90:width,height=height,width
        return {'probe_status':'ok','width':width,'height':height,'duration':float(duration) if duration is not None else None,'codec':v.get('codec_name')}
    except Exception as e:return {'probe_status':'failed','error':str(e)[:300]}
class Plain(HTMLParser):
    def __init__(self):super().__init__();self.parts=[]
    def handle_data(self,data):self.parts.append(data)
def plain(text):
    p=Plain();p.feed(str(text));return html.unescape(' '.join(p.parts)).strip()
def url_ok(url):
    u=urllib.parse.urlparse(str(url));return u.scheme in {'http','https'} and bool(u.hostname) and not u.username and not u.password
def get_json(url,headers=None):
    if not url_ok(url):raise ValueError('Expected a public HTTP(S) URL')
    request=urllib.request.Request(url,headers={'User-Agent':'ScriptToBroll/1.0 (local media research)',**(headers or {})})
    with urllib.request.urlopen(request,timeout=25) as r:return json.load(r)
def asset_defaults(row):
    row=dict(row);row.setdefault('provider','manual');row.setdefault('title','未命名素材');row.setdefault('kind','page');row.setdefault('unit_ids',[]);row.setdefault('source',{})
    source=row['source'];source.setdefault('collected_at',now())
    if source.get('url') and not url_ok(source['url']):raise ValueError('Source URL must use HTTP(S)')
    for key in ['download_url','thumbnail_url']:
        if row.get(key) and not url_ok(row[key]):raise ValueError('Media URL must use HTTP(S)')
    if row.get('local_path'):
        file=Path(row['local_path']).resolve()
        if not file.is_file():raise ValueError('Local material does not exist: '+str(file))
        row['local_path']=str(file);row['sha256']=sha(file);row.setdefault('technical',probe(file))
    identity=source.get('url') or row.get('sha256') or source.get('locator')
    if not identity:raise ValueError('An asset needs an original URL or an existing local file')
    row.setdefault('id','A'+short(row['provider']+'|'+identity))
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',row['id']):raise ValueError('Invalid asset ID')
    if not isinstance(row['unit_ids'],list):raise ValueError('unit_ids must be an array')
    row.setdefault('rights',{});row['rights'].setdefault('status','unreviewed')
    if row['rights'].get('url') and not url_ok(row['rights']['url']):raise ValueError('License URL must use HTTP(S)')
    if row.get('preview_path'):row['preview_path']=str(Path(row['preview_path']).resolve())
    row.setdefault('visual',{});row['visual'].setdefault('status','unreviewed')
    row.setdefault('tags',[]);row.setdefault('previews',[]);return row
def state(project):
    p=Path(project).resolve()
    if load(p/'project.json').get('schema')!='script-to-broll/1':raise ValueError('Unsupported workspace')
    return p,load(p/'needs.json'),load(p/'assets.json'),load(p/'choices.json')
def merge_assets(p,assets,rows,units=None):
    valid={u['id'] for u in load(p/'needs.json')}
    result=[]
    for value in rows:
        row=asset_defaults(value);row['unit_ids']=sorted(set(row.get('unit_ids',[])+(units or [])))
        if set(row['unit_ids'])-valid:raise ValueError('Unknown script unit')
        old=assets.get(row['id'])
        if old:
            old['unit_ids']=sorted(set(old.get('unit_ids',[])+row['unit_ids']));old['aliases']=sorted(set(old.get('aliases',[])+row.get('aliases',[])))
        else:assets[row['id']]=row
        result.append({'id':row['id'],'title':row['title']})
    save(p/'assets.json',assets);return result
def note_attempt(p,item):
    items=load(p/'attempts.json');items.append({'at':now(),**item});save(p/'attempts.json',items)
def parse_time(text):
    h,m,s=text.replace(',','.').split(':');return int(h)*3600+int(m)*60+float(s)
def extract_units(file):
    suffix=file.suffix.lower()
    if suffix=='.docx':
        with zipfile.ZipFile(file) as z:root=ElementTree.fromstring(z.read('word/document.xml'))
        ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        text='\n'.join(''.join(t.text or '' for t in para.findall('.//w:t',ns)) for para in root.findall('.//w:p',ns))
    else:text=file.read_text(encoding='utf-8-sig')
    if suffix=='.srt':
        units=[]
        for block in re.split(r'\n\s*\n',text.replace('\r','').strip()):
            lines=block.splitlines();i=next((i for i,l in enumerate(lines) if '-->' in l),None)
            if i is not None:
                a,b=lines[i].split('-->');start,end=parse_time(a.strip()),parse_time(b.strip())
                if not 0<=start<end:raise ValueError('Invalid subtitle interval')
                units.append({'text':' '.join(lines[i+1:]),'start':start,'end':end})
        return text,units,'provided-subtitle-clock'
    sentences=[s.strip() for s in re.split(r'(?<=[。！？!?；;])|\n+',text) if s.strip()]
    return text,[{'text':s,'start':None,'end':None} for s in sentences],'untimed-script'
def initialize(args):
    source=Path(args.script).resolve()
    if source.suffix.lower() not in {'.txt','.md','.markdown','.docx','.srt'}:raise ValueError('Supply TXT/MD/DOCX/SRT; extract PDF text with a document tool first')
    text,units,clock=extract_units(source)
    if not units:raise ValueError('The script is empty')
    p=Path(args.dest).resolve();p.mkdir(parents=True,exist_ok=False)
    for directory in ['media','previews','clips','sources']:(p/directory).mkdir()
    shutil.copy2(source,p/('输入文案'+source.suffix.lower()))
    save(p/'project.json',{'schema':'script-to-broll/1','id':uuid.uuid4().hex,'created_at':now(),'mode':args.mode,'source_file':source.name,'source_sha256':sha(source),'timebase':clock,'speech_speed':args.speech_speed})
    save(p/'needs.json',[{'id':f'U{i+1:03}','purpose':'unplanned','visual_brief':'','must_match':[],'queries':[],'suggested_seconds':3,'fallback':'待完成镜头规划',**row} for i,row in enumerate(units)])
    for name,value in [('assets.json',{}),('choices.json',{}),('attempts.json',[])]:save(p/name,value)
    return {'project':str(p),'units':len(units),'timebase':clock,'next':'Read the script and complete needs.json before searching or selecting'}
def commons(query,kind,limit):
    q=query+(' filetype:video' if kind=='video' else ' filetype:bitmap')
    params={'action':'query','generator':'search','gsrsearch':q,'gsrnamespace':6,'gsrlimit':limit,'prop':'imageinfo','iiprop':'url|size|extmetadata','iiurlwidth':1280,'format':'json'}
    data=get_json('https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(params));rows=[]
    if data.get('error'):raise ValueError(str(data['error']))
    for page in sorted(data.get('query',{}).get('pages',{}).values(),key=lambda r:r.get('index',0)):
        if not page.get('imageinfo'):continue
        info=page['imageinfo'][0];meta=info.get('extmetadata',{});get=lambda k:plain(meta.get(k,{}).get('value',''))
        original=info.get('url','');actual='video' if Path(urllib.parse.urlparse(original).path).suffix.lower() in {'.webm','.ogv','.mp4'} else 'image'
        if actual!=kind:continue
        rows.append({'provider':'commons','title':page['title'].removeprefix('File:'),'kind':actual,
          'source':{'url':info.get('descriptionurl') or 'https://commons.wikimedia.org/wiki/'+urllib.parse.quote(page['title']),'original_url':original,'author':get('Artist'),'published_at':get('DateTimeOriginal'),'description':get('ImageDescription'),'authority':'public_archive'},
          'download_url':original if actual=='video' else info.get('thumburl',original),'thumbnail_url':info.get('thumburl',''),'technical':{'width':info.get('width'),'height':info.get('height'),'duration':None},
          'rights':{'status':'unreviewed','name':get('LicenseShortName') or get('UsageTerms'),'url':get('LicenseUrl'),'attribution':get('Artist'),'provider_reported':True,'notes':'须查看文件页，核对年代、许可及署名'},'visual':{'status':'unreviewed','notes':'搜索结果，尚未查看'}})
    return rows,data
def pexels(query,kind,limit):
    key=os.environ.get('PEXELS_API_KEY')
    if not key and os.name=='nt':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,'Environment') as k:key=winreg.QueryValueEx(k,'PEXELS_API_KEY')[0]
        except OSError:pass
    if not key:return [],{'status':'needs_configuration','message':'PEXELS_API_KEY is not configured; use Commons, public search or local materials meanwhile'}
    endpoint='https://api.pexels.com/v1/videos/search' if kind=='video' else 'https://api.pexels.com/v1/search'
    data=get_json(endpoint+'?'+urllib.parse.urlencode({'query':query,'per_page':limit}),{'Authorization':key});rows=[]
    for item in data.get('videos' if kind=='video' else 'photos',[]):
        if kind=='video':
            files=[f for f in item.get('video_files',[]) if f.get('file_type')=='video/mp4' and f.get('link')]
            files.sort(key=lambda f:abs((f.get('width') or 1280)-1280));download=files[0]['link'] if files else '';thumb=item.get('image','');author=item.get('user',{}).get('name','')
        else:download=item.get('src',{}).get('large2x','');thumb=item.get('src',{}).get('medium','');author=item.get('photographer','')
        rows.append({'provider':'pexels','title':item.get('alt') or query+' · '+str(item['id']),'kind':kind,'source':{'url':item['url'],'author':author,'authority':'stock'},'download_url':download,'thumbnail_url':thumb,'technical':{'width':item.get('width'),'height':item.get('height'),'duration':item.get('duration')},'rights':{'status':'unreviewed','name':'Pexels License','url':'https://www.pexels.com/license/','attribution':author+' on Pexels · '+item['url'],'notes':'核对Pexels许可及API来源链接要求','provider_reported':True}})
    return rows,data
def do_scan(args):
    p,needs,assets,choices=state(args.project);root=Path(args.root).resolve()
    if load(p/'project.json')['mode']=='online':raise ValueError('This workspace is online-only')
    if not root.is_dir():raise ValueError('Material root is not a directory')
    # The output workspace must never be recursively scanned into its own catalog.
    rows=[]
    for file in root.rglob('*'):
        if not file.is_file() or file.suffix.lower() not in MEDIA or p==file.parent or p in file.parents:continue
        identity=sha(file);words=re.split(r'[\s_·/\\-]+',str(file.relative_to(root)))
        rows.append({'id':'L'+identity[:14],'provider':'local','title':file.name,'kind':MEDIA[file.suffix.lower()],'local_path':str(file.resolve()),'sha256':identity,'aliases':[str(file.resolve())],'source':{'locator':str(file.relative_to(root)),'authority':'user_supplied'},'tags':[w for w in words if w],'rights':{'status':'user_supplied','notes':'用户指定目录；本期使用范围以用户指令为准，未声明可公开再分发'},'visual':{'status':'unreviewed','notes':'仅检查文件名和元数据，尚未查看画面'}})
    result=merge_assets(p,assets,rows);note_attempt(p,{'provider':'local','root':str(root),'status':'ok','found':len(rows)})
    return {'scanned_files':len(rows),'unique_assets':len({x['id'] for x in result})}
def do_search(args):
    p,needs,assets,choices=state(args.project);valid={u['id'] for u in needs}
    if args.unit not in valid:raise ValueError('Unknown script unit')
    mode=load(p/'project.json')['mode']
    if mode=='local' and args.provider!='local':raise ValueError('This workspace is limited to supplied materials')
    if mode=='online' and args.provider=='local':raise ValueError('This workspace is online-only')
    attempt={'provider':args.provider,'unit':args.unit,'query':args.query,'kind':args.kind};limit=max(1,min(10,args.limit))
    try:
        if args.provider=='local':
            tokens=[t.lower() for t in args.query.split() if t];matches=[]
            for row in assets.values():
                text=(row['title']+' '+' '.join(row.get('tags',[]))).lower();score=sum(t in text for t in tokens)
                if row['provider']=='local' and row['kind']==args.kind and score:matches.append((score,row))
            matches.sort(key=lambda x:-x[0]);rows=[r for _,r in matches[:limit]];raw={'matching':'filename-and-annotated-tags'}
        elif args.provider=='commons':rows,raw=commons(args.query,args.kind,limit)
        else:rows,raw=pexels(args.query,args.kind,limit)
        snapshot='query-'+uuid.uuid4().hex[:10]+'.json';save(p/'sources'/snapshot,raw)
        if raw.get('status')=='needs_configuration':
            note_attempt(p,{**attempt,**raw});return raw
        result=merge_assets(p,assets,rows,[args.unit]);note_attempt(p,{**attempt,'status':'ok','found':len(result),'snapshot':'sources/'+snapshot})
        return {'status':'ok','found':len(result),'items':result}
    except Exception as e:
        note_attempt(p,{**attempt,'status':'failed','error':str(e)[:400]});return {'status':'failed','provider':args.provider,'message':str(e)[:400]}
def do_add(args):
    p,needs,assets,choices=state(args.project);rows=load(args.file);return {'items':merge_assets(p,assets,rows if isinstance(rows,list) else [rows])}
def download_file(url,target,max_bytes):
    if not url_ok(url):raise ValueError('Expected HTTP(S) media URL')
    req=urllib.request.Request(url,headers={'User-Agent':'ScriptToBroll/1.0 (local media research)'})
    with urllib.request.urlopen(req,timeout=30) as r:
        length=int(r.headers.get('Content-Length','0'));mime=r.headers.get('Content-Type','').split(';')[0]
        if length>max_bytes:raise ValueError('Material exceeds download budget')
        if not (mime.startswith('image/') or mime.startswith('video/') or mime in {'application/ogg','application/octet-stream'}):raise ValueError('URL did not return an image or video')
        if not url_ok(r.geturl()):raise ValueError('Unexpected redirect')
        suffix=mimetypes.guess_extension(mime) or Path(urllib.parse.urlparse(r.geturl()).path).suffix.lower()
        if suffix=='.jpe':suffix='.jpg'
        if suffix not in MEDIA:raise ValueError('Unsupported media format: '+mime)
        file=target.with_suffix(suffix);part=file.with_name(file.name+'.part');total=0
        try:
            with open(part,'xb') as f:
                while True:
                    data=r.read(1024*1024)
                    if not data:break
                    total+=len(data)
                    if total>max_bytes:raise ValueError('Material exceeds download budget')
                    f.write(data)
            if file.exists():raise ValueError('Download target exists')
            part.rename(file)
        except Exception:
            if part.exists():part.unlink()
            raise
    return file
def do_fetch(args):
    p,needs,assets,choices=state(args.project);a=assets[args.asset]
    if not 1<=args.max_mb<=500:raise ValueError('Download budget must be between 1 and 500 MB')
    if args.scope=='source' and a['rights']['status'] not in RIGHTS_READY:raise ValueError('Review usage conditions before fetching production media')
    field='preview_path' if args.scope=='preview' else 'local_path'
    if a.get(field) and Path(a[field]).is_file():return {'file':a[field],'reused':True}
    if args.scope=='source' and getattr(args,'use_cached_preview',False):
        preview=Path(a.get('preview_path',''))
        if a['kind']!='image' or not preview.is_file():raise ValueError('A cached image preview is required')
        target=p/'media'/(a['id']+'-cached-'+uuid.uuid4().hex[:6]+preview.suffix.lower());shutil.copy2(preview,target)
        a['local_path']=str(target);a['sha256']=sha(target);a['technical']=probe(target);a['download_mode']='provider-thumbnail-reused-without-another-request'
        save(p/'assets.json',assets);return {'file':str(target),'reused_cached_preview':True,'technical':a['technical']}
    url=a.get('thumbnail_url') if args.scope=='preview' else a.get('download_url')
    if not url:raise ValueError('No direct media URL; inspect the source page or supply a local file')
    target=p/('previews' if args.scope=='preview' else 'media')/(a['id']+'-'+uuid.uuid4().hex[:6])
    file=download_file(url,target,args.max_mb*1024*1024);a[field]=str(file)
    if args.scope=='source':a['sha256']=sha(file);a['technical']=probe(file)
    save(p/'assets.json',assets);return {'file':str(file),'scope':args.scope,'sha256':sha(file)}
def checked_local(a):
    file=Path(a.get('local_path',''))
    if not file.is_file():raise ValueError('Material has not been obtained locally')
    if sha(file)!=a.get('sha256'):raise ValueError('Source material changed; re-register and review it')
    return file
def do_inspect(args):
    p,needs,assets,choices=state(args.project);a=assets[args.asset];file=checked_local(a);a['technical']=probe(file);outputs=[]
    if a['kind']=='image':outputs=[{'file':str(file),'time':None}]
    elif a['kind']=='video':
        duration=a['technical'].get('duration')
        if not duration or not shutil.which('ffmpeg'):raise ValueError('Video duration and FFmpeg are required')
        times=[float(t) for t in args.times.split(',')] if args.times else [0,duration/3,duration*2/3,max(0,duration-.1)]
        for t in times:
            if not math.isfinite(t) or not 0<=t<duration:raise ValueError('Frame time outside source video')
            out=p/'previews'/f'{a["id"]}-{t:.3f}s.jpg'
            if not out.exists():run(['ffmpeg','-n','-v','error','-ss',t,'-i',file,'-frames:v','1','-vf','scale=640:-2','-q:v','3',out])
            outputs.append({'file':str(out),'time':t})
    a['previews']=outputs;save(p/'assets.json',assets);return {'frames':outputs,'visual_status':a['visual']['status'],'note':'抽帧不等于已查看；实际检视后再review'}
def do_review(args):
    p,needs,assets,choices=state(args.project);a=assets[args.asset]
    if not args.visual_note.strip() or not args.rights_note.strip():raise ValueError('Record actual visual and usage evidence')
    if args.rights=='permitted' and not (a['rights'].get('name') and (args.license_url or a['rights'].get('url'))):raise ValueError('Permitted material needs a specific license name and URL')
    a['visual']={'status':args.visual,'notes':args.visual_note,'reviewed_at':now()}
    a['rights'].update(status=args.rights,notes=args.rights_note,reviewed_at=now())
    if args.license_url:
        if not url_ok(args.license_url):raise ValueError('Invalid license URL')
        a['rights']['url']=args.license_url
    if args.attribution:a['rights']['attribution']=args.attribution
    if args.tags:a['tags']=sorted(set(a.get('tags',[])+[s.strip() for s in args.tags.split(',') if s.strip()]))
    save(p/'assets.json',assets);return {'id':a['id'],'visual':args.visual,'rights':args.rights}
def do_choose(args):
    p,needs,assets,choices=state(args.project);u=next((u for u in needs if u['id']==args.unit),None);a=assets[args.asset]
    if u is None:raise ValueError('Unknown script unit')
    if u.get('purpose')=='unplanned':raise ValueError('Complete the semantic shot plan in needs.json first')
    if a.get('excluded'):raise ValueError('This candidate was excluded; choose another asset')
    if a['visual']['status'] not in VISUAL_READY or a['rights']['status'] not in RIGHTS_READY:raise ValueError('Visual match and usable rights must be reviewed separately')
    if u['purpose']=='evidence' and a['visual']['status']!='match':raise ValueError('An illustration cannot satisfy a factual evidence shot')
    if u['purpose']=='evidence' and (a.get('provider')=='pexels' or a['source'].get('authority')=='stock'):raise ValueError('Generic stock cannot establish a specific factual claim')
    if u.get('requires_official') and a['source'].get('authority')!='official':raise ValueError('This script unit requires an official source')
    file=checked_local(a);a['technical']=probe(file);start=end=None
    if a['kind']=='video':
        start,end=args.source_in,args.source_out;duration=a['technical'].get('duration')
        if not duration or start is None or end is None or not all(math.isfinite(v) for v in [start,end]) or not 0<=start<end<=duration+.01:raise ValueError('Choose a real, inspected source interval within the video')
    elif a['kind']!='image':raise ValueError('Source page is not yet a usable image/video')
    identity='C'+short('|'.join([args.unit,a['id'],str(start),str(end)]))
    choices[identity]={'id':identity,'unit_id':args.unit,'asset_id':a['id'],'source_in':start,'source_out':end,'reason':args.reason,'selected_at':now(),'usage_role':'illustrative' if a['visual']['status']=='illustrative' else 'matching'}
    save(p/'assets.json',assets);save(p/'choices.json',choices);return choices[identity]
def do_extract(args):
    p,needs,assets,choices=state(args.project);c=choices[args.choice];a=assets[c['asset_id']];source=checked_local(a)
    if a['kind']=='image':c['clip_path']=str(source);c['clip_sha256']=a['sha256']
    else:
        out=p/'clips'/(c['id']+'.mp4')
        if not out.exists():run(['ffmpeg','-n','-v','error','-ss',c['source_in'],'-i',source,'-t',c['source_out']-c['source_in'],'-map','0:v:0','-an','-c:v','libx264','-preset','fast','-crf','18','-threads','2','-movflags','+faststart',out])
        c['clip_path']=str(out);c['clip_sha256']=sha(out);c['audio']='muted';c['clip_technical']=probe(out)
    save(p/'choices.json',choices);return {'clip':c['clip_path'],'sha256':c['clip_sha256']}
def readiness(c,a):
    try:
        if a.get('excluded'):return False,'已排除'
        if a['visual']['status'] not in VISUAL_READY or a['rights']['status'] not in RIGHTS_READY:return False,'待核对画面或使用条件'
        if c.get('clip_path') and Path(c['clip_path']).is_file() and sha(c['clip_path'])==c.get('clip_sha256'):return True,'已取得片段' if a['kind']=='video' else '已取得图片'
        checked_local(a)
        return (True,'已取得图片') if a['kind']=='image' else (False,'已选段，待截取')
    except Exception:return False,'文件缺失或已变化'
def do_report(args):
    p,needs,assets,choices=state(args.project);records=[];cards=[];counts={'selected':0,'ready':0,'candidates':len(assets),'retained_candidates':sum(not a.get('excluded',False) for a in assets.values()),'excluded':sum(bool(a.get('excluded')) for a in assets.values()),'units':len(needs)};esc=lambda s:html.escape(str(s or ''),quote=True)
    statuses={'unreviewed':'待查看','match':'画面匹配','illustrative':'场景示意','mismatch':'不匹配','permitted':'使用条件已核对','user_supplied':'用户本期提供','restricted':'使用受限','unknown':'使用条件未知'}
    for u in needs:
        selected=[]
        for c in choices.values():
            if c['unit_id']!=u['id']:continue
            a=assets[c['asset_id']];ok,message=readiness(c,a);counts['selected']+=1;counts['ready']+=int(ok)
            item={**c,'ready':ok,'status':message,'kind':a['kind'],'file':c.get('clip_path') or a.get('local_path'),'source':a['source'],'rights':a['rights'],'visual':a['visual'],'technical':a.get('technical',{}),'renderer_compatibility':'image-reference' if a['kind']=='image' else 'studio-video-import'};selected.append(item)
        candidates=[a for a in assets.values() if u['id'] in a.get('unit_ids',[])];blocks=[]
        for a in candidates:
            own=[s for s in selected if s['asset_id']==a['id']];ok=any(s['ready'] for s in own);status='excluded' if a.get('excluded') else 'ready' if ok else 'selected' if own else 'review'
            local=a.get('preview_path') or next((f['file'] for f in a.get('previews',[]) if Path(f['file']).suffix.lower() in {'.png','.jpg','.jpeg','.webp'}),None) or (a.get('local_path') if a['kind']=='image' else None)
            preview=f'<a href="{esc(Path(local).as_uri())}" target="_blank" rel="noopener noreferrer" aria-label="打开素材预览"><img src="{esc(Path(local).as_uri())}" loading="lazy" alt="素材预览"></a>' if local and Path(local).is_file() else '<div class="placeholder">尚未缓存预览</div>'
            source=a['source'];link=f'<a target="_blank" rel="noopener noreferrer" href="{esc(source["url"])}">查看原始来源 ↗</a>' if source.get('url') else '<span>用户本地资料</span>'
            description=''.join(f'<p class="choice">选用：{esc(s["reason"])}'+(f' · 源片 {s["source_in"]:.2f}–{s["source_out"]:.2f}s' if s['source_in'] is not None else '')+f' · {esc(s["status"])}</p>' for s in own)
            if a.get('excluded'):description+='<p class="gap">排除理由：'+esc(a.get('excluded_reason'))+'</p>'
            for selected_clip in own:
                if a['kind']=='video' and selected_clip.get('ready') and selected_clip.get('clip_path'):
                    description+=f'<video controls muted preload="metadata" style="width:100%" src="{esc(Path(selected_clip["clip_path"]).as_uri())}"></video>'
            license_link=f'<a target="_blank" rel="noopener noreferrer" href="{esc(a["rights"]["url"])}">查看使用条件 ↗</a>' if a['rights'].get('url') else ''
            hidden=' hidden' if status=='excluded' else ''
            blocks.append(f'<article class="asset" data-state="{status}"{hidden}>{preview}<div class="body"><div class="tags"><span>{esc(a["kind"])}</span><span>{esc(statuses.get(a["visual"]["status"],a["visual"]["status"]))}</span><span>{esc(statuses.get(a["rights"]["status"],a["rights"]["status"]))}</span></div><h3>{esc(a["title"])}</h3><p>{esc(a["visual"].get("notes"))}</p>{description}<p class="small">{esc(source.get("author"))} · {esc(a["rights"].get("name"))}<br>来源日期：{esc(source.get("published_at") or "未核实")}<br>采集：{esc(source.get("collected_at"))}<br>{esc(a["rights"].get("attribution"))}</p>{link}　{license_link}</div></article>')
        records.append({'unit':u,'selections':selected,'candidate_ids':[a['id'] for a in candidates],'gap':u.get('fallback') if not any(s['ready'] for s in selected) else None})
        cards.append(f'<section><div class="unit"><span>{esc(u["id"])}</span><h2>{esc(u["text"])}</h2></div><p class="brief">{esc(u.get("visual_brief"))}</p><div class="grid">'+''.join(blocks)+'</div>'+('' if any(s['ready'] for s in selected) else f'<p class="gap">待补：{esc(u.get("fallback") or "继续寻找对应素材")}</p>')+'</section>')
    handoff={'schema':'script-to-broll-handoff/1','generated_at':now(),'project':load(p/'project.json'),'counts':counts,'units':records,'attempts':load(p/'attempts.json'),'integration_note':'本技能支持真实图片与视频的工程导入；交接文件就绪不等于已插入成片，需执行assemble.py并检查预览。'}
    save(p/'剪辑交接.json',handoff)
    with open(p/'素材清单.csv','w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f);writer.writerow(['文案ID','文案','镜头需求','素材ID','素材名','类型','原始来源','视觉状态','使用状态','已选用','文件','源入点','源出点'])
        for rec in records:
            u=rec['unit']
            for identity in rec['candidate_ids']:
                a=assets[identity];own=[s for s in rec['selections'] if s['asset_id']==identity] or [{}]
                for s in own:writer.writerow([u['id'],u['text'],u.get('visual_brief'),identity,a['title'],a['kind'],a['source'].get('url') or a['source'].get('locator'),a['visual']['status'],a['rights']['status'],bool(s),s.get('file') or a.get('local_path'),s.get('source_in'),s.get('source_out')])
    css='''*{box-sizing:border-box}body{margin:0;background:#f3f5f2;color:#1a3026;font:15px/1.6 system-ui,sans-serif}main{max-width:1180px;margin:auto;padding:32px 24px}h1{font-size:30px;letter-spacing:-1px}header p{color:#647267}.summary{display:flex;gap:14px;flex-wrap:wrap}.summary b{font-size:25px}.summary div{background:white;border:1px solid #dce4da;border-radius:12px;padding:12px 22px}nav{position:sticky;top:0;background:#f3f5f2ef;backdrop-filter:blur(12px);padding:14px 0;display:flex;gap:8px;z-index:2}button{background:white;border:1px solid #cbd7c7;border-radius:20px;padding:9px 17px;cursor:pointer;color:#294633}button.active{background:#234b35;color:white}.unit{display:flex;gap:15px;align-items:baseline}.unit span{color:#68816a;font-size:13px}.unit h2{font-size:20px}.brief{color:#617263}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:16px}.asset{background:white;border:1px solid #dce4da;border-radius:13px;overflow:hidden;min-width:0}.asset img,.placeholder{width:100%;height:210px;object-fit:cover;background:#e4ebe2}.placeholder{display:grid;place-items:center;color:#75836e}.body{padding:17px;overflow-wrap:anywhere}.body h3{font-size:16px;margin:12px 0 8px}.tags{display:flex;gap:6px;flex-wrap:wrap}.tags span{font-size:11px;background:#eff4ec;border-radius:4px;padding:3px 7px}.small{font-size:12px;color:#72806e}a{color:#28603c}.choice{background:#edf5e9;padding:9px;border-left:3px solid #6c985a;font-size:13px}.gap{background:#fff7e4;padding:10px 15px;color:#805e28;border-radius:6px}section{padding:18px 0 30px;border-bottom:1px solid #dce4da}.empty{font-size:14px;color:#70806c}footer{margin-top:35px;font-size:12px;color:#6a7964}[hidden]{display:none!important}@media(max-width:420px){main{padding:18px 13px}h1{font-size:24px}nav{flex-wrap:wrap}.summary div{padding:10px 15px}}'''
    summary=''.join(f'<div><b>{counts[k]}</b> {label}</div>' for k,label in [('units','个文案单元'),('retained_candidates','项保留候选'),('selected','项选用'),('ready','项文件就绪')])
    output='<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>文案找素材 · 素材分镜表</title><style>'+css+'</style></head><body><main><header><h1>文案找素材 · 素材分镜表</h1><p>出处、画面匹配和使用条件分别记录；无时间码的文案只给镜头建议。</p><div class="summary">'+summary+'</div></header><nav><button class="active" data-filter="all">全部候选</button><button data-filter="ready">文件就绪</button><button data-filter="selected">已选待截取</button><button data-filter="review">待确认</button></nav>'+''.join(cards)+'<footer>素材来源及署名以每项台账为准。此报告是选材交接，尚未代表素材已放入成片。</footer></main><script>for(const b of document.querySelectorAll("button[data-filter]"))b.onclick=()=>{for(const x of document.querySelectorAll("button"))x.classList.toggle("active",x===b);for(const a of document.querySelectorAll(".asset"))a.hidden=b.dataset.filter!=="all"&&a.dataset.state!==b.dataset.filter};</script></body></html>'
    attempts=load(p/'attempts.json')
    log='<details><summary>检索情况与未配置来源</summary>'+''.join('<p>'+esc(x.get('provider'))+' · '+esc(x.get('status'))+' · '+esc(x.get('query'))+' · '+esc(x.get('message') or x.get('error') or ('取得 '+str(x.get('found',0))+' 项候选'))+'</p>' for x in attempts)+'</details>'
    if any(a['provider']=='pexels' for a in assets.values()):log+='<p><a href="https://www.pexels.com" target="_blank" rel="noopener noreferrer">Photos and videos provided by Pexels</a></p>'
    output=output.replace('</header>','</header>'+log).replace('<button data-filter="review">待确认</button>','<button data-filter="review">待确认</button><button data-filter="excluded">已排除</button>')
    output=output.replace('a.hidden=b.dataset.filter!=="all"&&a.dataset.state!==b.dataset.filter','a.hidden=b.dataset.filter==="all"?a.dataset.state==="excluded":a.dataset.state!==b.dataset.filter')
    (p/'素材分镜表.html').write_text(output,encoding='utf-8');return {'report':str(p/'素材分镜表.html'),'handoff':str(p/'剪辑交接.json'),**counts}

def do_dismiss(args):
    p,needs,assets,choices=state(args.project);a=assets[args.asset];a['excluded']=True;a['excluded_reason']=args.reason
    save(p/'assets.json',assets);return {'excluded':args.asset,'reason':args.reason}

def parser():
    ap=argparse.ArgumentParser(description=__doc__);commands=ap.add_subparsers(dest='command',required=True)
    init=commands.add_parser('init');init.add_argument('--script',required=True);init.add_argument('--dest',required=True);init.add_argument('--mode',choices=['mixed','local','online'],default='mixed');init.add_argument('--speech-speed',type=float)
    def project_cmd(name):p=commands.add_parser(name);p.add_argument('project');return p
    scan=project_cmd('scan');scan.add_argument('--root',required=True)
    search=project_cmd('search');search.add_argument('--provider',choices=['commons','pexels','local'],required=True);search.add_argument('--unit',required=True);search.add_argument('--query',required=True);search.add_argument('--kind',choices=['image','video'],default='image');search.add_argument('--limit',type=int,default=3)
    add=project_cmd('add');add.add_argument('--file',required=True)
    fetch=project_cmd('fetch');fetch.add_argument('asset');fetch.add_argument('--scope',choices=['preview','source'],default='preview');fetch.add_argument('--max-mb',type=int,default=50);fetch.add_argument('--use-cached-preview',action='store_true')
    inspect=project_cmd('inspect');inspect.add_argument('asset');inspect.add_argument('--times')
    review=project_cmd('review');review.add_argument('asset');review.add_argument('--visual',choices=['unreviewed','match','illustrative','mismatch'],required=True);review.add_argument('--visual-note',required=True);review.add_argument('--rights',choices=['unreviewed','permitted','user_supplied','restricted','unknown'],required=True);review.add_argument('--rights-note',required=True);review.add_argument('--license-url');review.add_argument('--attribution');review.add_argument('--tags')
    choose=project_cmd('choose');choose.add_argument('--unit',required=True);choose.add_argument('--asset',required=True);choose.add_argument('--reason',required=True);choose.add_argument('--in',dest='source_in',type=float);choose.add_argument('--out',dest='source_out',type=float)
    extract=project_cmd('extract');extract.add_argument('choice');project_cmd('report')
    dismiss=project_cmd('dismiss');dismiss.add_argument('asset');dismiss.add_argument('--reason',required=True)
    return ap
def main():
    args=parser().parse_args();setup_path()
    try:
        if args.command=='init':result=initialize(args)
        else:
            project=Path(args.project).resolve();lock=project/'.materials.lock'
            try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
            except FileExistsError:raise ValueError('Workspace is busy; serialize catalog writes')
            try:
                os.close(fd);result={'scan':do_scan,'search':do_search,'add':do_add,'fetch':do_fetch,'inspect':do_inspect,'review':do_review,'choose':do_choose,'extract':do_extract,'report':do_report,'dismiss':do_dismiss}[args.command](args)
            finally:lock.unlink(missing_ok=True)
        print(json.dumps(result,ensure_ascii=False))
    except Exception as e:
        if args.command=='fetch':
            try:
                p,needs,assets,choices=state(args.project);a=assets.get(args.asset,{})
                note_attempt(p,{'provider':a.get('provider','unknown'),'stage':'fetch','asset_id':args.asset,'status':'rate_limited' if getattr(e,'code',None)==429 else 'failed','error':str(e)[:400]})
            except Exception:pass
        print(json.dumps({'status':'error','type':type(e).__name__,'message':str(e)},ensure_ascii=False));sys.exit(1)
if __name__=='__main__':main()
