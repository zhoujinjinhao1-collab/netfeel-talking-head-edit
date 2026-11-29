"""Resolve a supplied official Mixkit item into an unreviewed candidate."""
import argparse,html,json,re,urllib.parse,urllib.request
from pathlib import Path
import materials as m
def parse_page(url,page):
 parsed=urllib.parse.urlparse(url)
 if parsed.hostname not in {'mixkit.co','www.mixkit.co'} or not parsed.path.startswith('/free-stock-video/'):raise ValueError('Expected official Mixkit video item')
 links=sorted({html.unescape(u) for u in re.findall(r'https?[^\s"<>]+?\.mp4(?:\?[^\s"<>]*)?',page)});links=[u for u in links if urllib.parse.urlparse(u).hostname=='assets.mixkit.co']
 if not links:raise ValueError('No actual MP4 URL found')
 links.sort(key=lambda u:('-720.mp4' not in u,len(u)));title=re.search(r'<title[^>]*>(.*?)</title>',page,re.S|re.I);title=m.plain(title.group(1)) if title else parsed.path.strip('/').split('/')[-1];free='/license/#videoFree' in page
 return {'provider':'mixkit','title':title,'kind':'video','source':{'url':url,'author':'','authority':'stock'},'download_url':links[0],'rights':{'status':'unreviewed','name':'Mixkit Stock Video Free License' if free else '待核对具体作品许可','url':'https://mixkit.co/license/modal/videoFree/' if free else 'https://mixkit.co/license/','provider_reported':True,'notes':'实际查看作品页与许可后review；解析到链接不代表可用'},'visual':{'status':'unreviewed','notes':'只解析来源页，尚未查看视频'}}
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--url',required=True);ap.add_argument('--out',type=Path,required=True);ap.add_argument('--cached-html',type=Path);args=ap.parse_args()
 if args.out.exists():ap.error('Output exists; use a new filename')
 u=urllib.parse.urlparse(args.url)
 if u.hostname not in {'mixkit.co','www.mixkit.co'} or not u.path.startswith('/free-stock-video/'):ap.error('Expected official Mixkit item URL')
 if args.cached_html:page=args.cached_html.read_text(encoding='utf-8')
 else:
  req=urllib.request.Request(args.url,headers={'User-Agent':'NetfeelVideoStudio/1.0 (local media research)'})
  with urllib.request.urlopen(req,timeout=25) as r:
   if urllib.parse.urlparse(r.geturl()).hostname not in {'mixkit.co','www.mixkit.co'}:raise ValueError('Unexpected redirect')
   page=r.read(8*1024*1024).decode('utf-8','replace')
 row=parse_page(args.url,page);args.out.parent.mkdir(parents=True,exist_ok=True);m.save(args.out,row);args.out.with_suffix('.source.html').write_text(page,encoding='utf-8');print(json.dumps({'candidate':str(args.out),'visual':'unreviewed','rights':'unreviewed'},ensure_ascii=False))
if __name__=='__main__':main()
