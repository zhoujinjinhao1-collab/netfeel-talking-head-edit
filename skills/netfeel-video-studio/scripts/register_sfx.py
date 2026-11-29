"""Prepare a user-supplied sound in a portable, traceable format."""
import argparse
import math
import tempfile
from pathlib import Path

from common import need_tools, run, save, setup_path, sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    parser.add_argument('output',type=Path,help='Path to a new WAV file')
    parser.add_argument('--start',type=float,default=0)
    parser.add_argument('--length',type=float,required=True)
    parser.add_argument('--use',required=True,help='Permission or use condition, such as a private preview')
    parser.add_argument('--source',required=True,help='Source title, URL or project identifier')
    args=parser.parse_args()
    output=args.output.resolve()
    sidecar=output.with_suffix('.json')
    if output.suffix.lower()!='.wav' or output.exists() or sidecar.exists():
        parser.error('Specify a new .wav path without a matching .json')
    if not math.isfinite(args.start) or args.start<0 or not 0.02<=args.length<=3:
        parser.error('Start must be nonnegative; length must be 0.02–3 seconds')
    setup_path()
    need_tools('ffmpeg')
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='sfx-',dir=output.parent) as work:
        prepared=Path(work)/'clip.wav'
        envelope=f'afade=t=in:d=0.004,afade=t=out:st={args.length-.012:.4f}:d=0.012'
        run(['ffmpeg','-n','-v','error','-ss',args.start,'-i',args.input,'-t',args.length,
             '-vn','-af',envelope,'-ac','2','-ar','48000','-c:a','pcm_s16le',prepared])
        if prepared.stat().st_size<=100:
            raise ValueError('Requested source range is empty')
        cue={
            'file':str(output),'sha256':sha(prepared),'title':args.input.stem,
            'gain':.16,'time':0,
            'source':{'title':args.source,'file':args.input.name,'use':args.use,
                      'start':args.start,'requestedLength':args.length},
        }
        prepared.rename(output)
        save(sidecar,cue)
    print(sidecar)


if __name__=='__main__':
    main()
