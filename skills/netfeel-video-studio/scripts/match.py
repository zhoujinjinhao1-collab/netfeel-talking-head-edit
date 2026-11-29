"""Choose compatible visual, styling and audio options for a reviewed timeline."""
import argparse
import hashlib
import random
import re
from pathlib import Path

from common import SKILL, load, save


def classify(text):
    if re.search(r'政策|官方|学费|申请|招生|资格|文件', text):
        return '资料解读'
    if re.search(r'我认为|我的看法|误区|骗局|没那么简单', text):
        return '观点评论'
    return '经验分享'


def purpose(scene, words):
    if tag := scene.get('purpose'):
        return tag
    action = scene['action']
    if action in {'stop', 'strike', 'swap'}:
        return 'turn'
    if action in {'link', 'fit'}:
        return 'condition'
    if scene.get('source'):
        return 'evidence'
    if action in {'branches', 'timeline'}:
        return 'steps'
    if action == 'conclusion':
        return 'decision'
    if action == 'questions' or re.search(r'[？?]|怎么|为什么|是不是', words):
        return 'question'
    return 'explain'


def suggest_beats(scene):
    # Use only text that already exists in the reviewed plan. Native charts
    # retain all their structure and data even when a motion is selected.
    text = scene.get('data', {}).get('text')
    if not text:
        text = scene.get('data', {}).get('word')
    if not text:
        return []
    at=min(scene['start']+.10,(scene['start']+scene['end'])/2)
    return [{'text':text, 'at':scene.get('at',at)}]


def choose(options, seed, key):
    number = int.from_bytes(hashlib.sha256(f'{seed}:{key}'.encode()).digest()[:8], 'big')
    return random.Random(number).choice(options)


def match_plan(plan, captions, seed, content_type=None, only=None):
    library = load(SKILL/'assets/direction/catalog.json')
    content_type = content_type or plan.get('matching', {}).get('contentType') or classify(' '.join(c['text'] for c in captions))
    style_options = [record for record in library['styles'] if content_type in record['types']]
    if not style_options:
        raise ValueError(f'未知内容类型：{content_type}')
    scenes = plan.get('semanticScenes', [])
    if not scenes:
        raise ValueError('先填写至少一条 semanticScenes')
    if only is not None and not 1 <= only <= len(scenes):
        raise ValueError('--scene 使用 1 起编号')
    style = choose(style_options, seed, 'style')
    if only is not None:
        style = plan.get('matching', {}).get('style', style)
    assets = {item['id']:item for item in load(SKILL/'assets/sfx/catalog.json')['records']}
    audio = plan.setdefault('audio', {'music':{'mode':'none','reason':'保留原声与语义音效'}})
    cues = [cue for cue in audio.get('sfx',[]) if 'matchScene' not in cue or
            (only is not None and cue['matchScene'] != only)]
    previous = None
    matches = []
    for index,scene in enumerate(scenes,1):
        start,end = scene['start'],scene['end']
        local = ' '.join(c['text'] for c in captions if start <= (c['start']+c['end'])/2 < end)
        if only is not None and index!=only:
            existing = scene.get('direction')
            if existing:
                previous = existing['motion']
                matches.append({'scene':index,**existing})
            continue
        role = purpose(scene,local)
        if role not in library['motions']:
            raise ValueError(f'未知场景用途 {role}')
        choices = library['motions'][role]
        beats = scene.get('beats', suggest_beats(scene))
        compatible = [motion for motion in choices if
                      motion=='native' or (motion=='connect' and scene['action']=='link') or
                      (motion not in {'connect','native'} and beats and scene['action'] in {'text','stop'})]
        if not compatible:
            compatible = ['native']
        motion = choose([m for m in compatible if m!=previous] or compatible, seed, f'motion-{index}')
        anchor = scene.get('audioAt', scene.get('data',{}).get('linkAt',beats[-1]['at'] if beats else start+.12))
        scene['direction'] = {'purpose':role,'motion':motion,'beats':beats}
        if scene.get('reaction') and role in {'turn','decision','question'}:
            scene['direction']['reaction'] = scene['reaction']
        # A manual cue in the same scene takes precedence over a suggested one.
        occupied = any(start <= item['time'] < end for item in cues)
        if not occupied and scene.get('autoSfx',True) and role!='explain' and start <= anchor < end:
            selected = choose(library['sounds'][motion],seed,f'sound-{index}')
            gain=min(.14, assets[selected]['suggestedGain'] * 2.5)
            cues.append({'asset':selected,'time':anchor,'gain':gain,'matchScene':index})
        previous = motion
        matches.append({'scene':index,**scene['direction']})
    audio['sfx'] = sorted(cues,key=lambda cue:cue['time'])
    plan['matching'] = {'contentType':content_type,'style':style,'seed':seed,
                        'sceneSeeds':{**(plan.get('matching',{}).get('sceneSeeds',{}) if only else {}),
                                      **{str(i):seed for i in ([only] if only else range(1,len(scenes)+1))}},
                        'scenes':matches}
    return plan


def main():
    from build_base import read_captions

    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--plan',type=Path,required=True)
    ap.add_argument('--captions',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--seed',type=int,default=29)
    ap.add_argument('--type',choices=['资料解读','观点评论','经验分享'])
    ap.add_argument('--scene',type=int,help='仅重抽该段，1 起编号')
    args=ap.parse_args()
    if args.output.resolve().parent != args.plan.resolve().parent:
        ap.error('输出放在计划同目录，以便继续解析相对素材路径')
    result=match_plan(load(args.plan),read_captions(args.captions),args.seed,args.type,args.scene)
    if args.output.exists():
        ap.error('请指定新输出文件')
    save(args.output,result)
    print(f"{result['matching']['contentType']} · {result['matching']['style']['title']}")


if __name__=='__main__':
    main()
