"""Local timestamped speech draft; check takes and terms before use."""
import argparse,json,re
from pathlib import Path
from common import setup_path,new_dir,save,sha,need_tools,run
def stamp(t):
 n=round(t*1000);return f'{n//3600000:02}:{n//60000%60:02}:{n//1000%60:02},{n%1000:03}'
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('video',type=Path);ap.add_argument('dest',type=Path);ap.add_argument('--model',default='base');ap.add_argument('--language',default='zh');ap.add_argument('--terms',default='',help='Short known proper nouns only, comma-separated; never a full script');args=ap.parse_args();setup_path()
 from faster_whisper import WhisperModel
 import numpy as np
 if not args.video.is_file():ap.error('Source file not found')
 if args.dest.exists():ap.error('Use a new transcription directory')
 need_tools('ffmpeg');audio=np.frombuffer(run(['ffmpeg','-v','error','-i',args.video,'-vn','-ar','16000','-ac','1','-f','f32le','-'],raw=True),dtype=np.float32)
 if not len(audio):ap.error('Source has no decodable speech audio')
 terms=[x.strip() for x in re.split('[,，|]',args.terms) if x.strip()]
 if len(terms)>20 or any(len(x)>40 or '\n' in x for x in terms) or len(args.terms)>400:ap.error('Use a short proper-noun list, not a script')
 model=WhisperModel(args.model,device='cpu',compute_type='int8');segments,info=model.transcribe(audio,language=args.language if args.language!='auto' else None,word_timestamps=True,vad_filter=True,beam_size=5,initial_prompt='专有名词：'+ '，'.join(terms) if terms else None);out=new_dir(args.dest);rows=[]
 for s in segments:rows.append({'start':s.start,'end':s.end,'text':s.text.strip(),'words':[{'start':w.start,'end':w.end,'word':w.word,'probability':w.probability} for w in (s.words or [])]})
 save(out/'transcript.json',{'source':str(args.video.resolve()),'sha256':sha(args.video),'language':info.language,'status':'unreviewed_asr_draft','termHints':terms,'segments':rows})
 (out/'字幕草稿.srt').write_text('\n\n'.join(f'{i+1}\n{stamp(s["start"])} --> {stamp(s["end"])}\n{s["text"]}' for i,s in enumerate(rows))+'\n',encoding='utf-8-sig');print(json.dumps({'directory':str(out),'segments':len(rows),'reviewRequired':True},ensure_ascii=False))
if __name__=='__main__':main()
