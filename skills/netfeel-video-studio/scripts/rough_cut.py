"""Execute checked chronological take ranges without changing playback speed."""
import argparse,math
from pathlib import Path
from common import setup_path,need_tools,probe,sha,load,save,new_dir,run
def validate(edl,duration):
 rows=edl.get('segments',[]);last=0
 if not rows or not edl.get('reviewed'):raise ValueError('Supply assistant-reviewed source ranges')
 for row in rows:
  a,b=row.get('in'),row.get('out')
  if not all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) for x in [a,b]) or not 0<=a<b<=duration+.01 or a<last or b-a<.08:raise ValueError('Ranges must be finite, non-overlapping and in original order')
  last=b
 return rows
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('video',type=Path);ap.add_argument('--edl',type=Path,required=True);ap.add_argument('--dest',type=Path,required=True);args=ap.parse_args();setup_path();need_tools('ffmpeg','ffprobe');info=probe(args.video)
 if not any(s['codec_type']=='audio' for s in info['streams']):ap.error('Original voice required')
 rows=validate(load(args.edl),float(info['format']['duration']));parts=[]
 for i,r in enumerate(rows):
  a,b=r['in'],r['out'];parts+=[f'[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS[v{i}]',f'[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS,afade=t=in:d=0.004,afade=t=out:st={max(0,b-a-.004)}:d=0.004[a{i}]']
 parts.append(''.join(f'[v{i}][a{i}]' for i in range(len(rows)))+f'concat=n={len(rows)}:v=1:a=1[v][a]');out=new_dir(args.dest)
 run(['ffmpeg','-n','-v','error','-i',args.video,'-filter_complex',';'.join(parts),'-map','[v]','-map','[a]','-r','30','-c:v','libx264','-preset','fast','-crf','16','-threads','2','-c:a','aac','-ar','48000','-b:a','256k','-movflags','+faststart',out/'rough.mp4'])
 save(out/'edl.json',{'source':str(args.video.resolve()),'sourceSha256':sha(args.video),'segments':rows,'appliedSpeedMultiplier':1,'duration':float(probe(out/'rough.mp4')['format']['duration'])});print(str(out/'rough.mp4'))
if __name__=='__main__':main()
