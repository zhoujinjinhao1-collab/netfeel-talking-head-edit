"""Create and render a short original demo using generated test media."""
import argparse
import subprocess
import sys
from pathlib import Path

from common import SKILL, need_tools, new_dir, run, save, setup_path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',type=Path)
    args=parser.parse_args()
    setup_path()
    need_tools('ffmpeg','ffprobe','node')
    target=new_dir(args.destination)
    scripts=SKILL/'scripts'

    def step(name,*arguments):
        subprocess.run([sys.executable,'-X','utf8',str(scripts/name),*map(str,arguments)],check=True)

    audio='sine=frequency=185:sample_rate=48000'
    run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=0x173e35:s=540x960:r=30',
         '-f','lavfi','-i',audio,'-t',5.5,'-c:v','libx264','-pix_fmt','yuv420p',
         '-af','volume=0.2','-c:a','aac',target/'generated.mp4'])
    step('prepare_talk.py',target/'generated.mp4',target/'prepared','--input-speed',1,'--target-speed',1.1)
    captions=[
        {'start':.1,'end':1.9,'text':'申请之前，先看什么？'},
        {'start':2.08,'end':3.25,'text':'先看适用条件。'},
        {'start':3.30,'end':4.80,'text':'再核对实际要求。'},
    ]
    plan={
        'targetSpeed':1.1,
        'audio':{'music':{'mode':'none','reason':'合成测试信号用于装配验证'},'sfx':[]},
        'semanticScenes':[
            {'start':0,'end':1.95,'action':'text','layout':'presenter','purpose':'question',
             'eyebrow':'写入与停顿','box':{'x':65,'y':150,'w':950,'h':600},
             'data':{'text':'先看什么？'},'beats':[{'text':'先看','at':.34},{'text':'什么？','at':.86}]},
            {'start':2,'end':4.85,'action':'link','layout':'paper','presenter':{'mode':'hidden'},
             'headline':'条件逐步展开','fontSize':85,
             'data':{'left':'适用范围','right':'实际要求','linkAt':3.38}},
        ],
    }
    save(target/'captions.json',captions)
    save(target/'plan.json',plan)
    step('register_sfx.py',target/'generated.mp4',target/'test-tick.wav',
         '--start',.14,'--length',.07,'--source','演示合成音','--use','程序生成测试音')
    import json
    cue=json.loads((target/'test-tick.json').read_text(encoding='utf-8'))
    cue['time']=.86
    cue['file']='test-tick.wav'
    plan['audio']['sfx'].append(cue)
    save(target/'plan.json',plan)
    step('match.py','--plan',target/'plan.json','--captions',target/'captions.json','--seed',29,'--output',target/'matched.json')
    step('assemble.py','--prepared',target/'prepared','--plan',target/'matched.json',
         '--captions',target/'captions.json','--dest',target/'editable')
    step('render.py','video',target/'editable',target/'demo.mp4','--segments',2)
    step('render.py','check',target/'demo.mp4')


if __name__=='__main__':
    main()
