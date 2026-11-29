"""Install isolated Python and Node runtime inside this skill; no account setup."""
import argparse,json,os,re,shutil,subprocess,sys
from pathlib import Path
from common import SKILL,setup_path
def execute(args):
 p=subprocess.run(list(map(str,args)),cwd=SKILL,capture_output=True)
 if p.returncode:
  message=p.stderr.decode('utf-8','replace')[-1600:];message=re.sub(r'https?://\S+','<package-index-url>',message)
  raise RuntimeError('Runtime setup failed: '+message)
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--with-asr',action='store_true');args=ap.parse_args();setup_path()
 if sys.version_info<(3,12):ap.error('Use Python 3.12+ for the pinned runtime')
 target=(SKILL/'.venv').resolve()
 if target.parent!=SKILL.resolve():raise RuntimeError('Unexpected virtual-environment path')
 if not target.exists():execute([sys.executable,'-m','venv',target])
 py=target/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
 if not py.is_file():raise RuntimeError('Incomplete local environment; inspect it before retrying')
 execute([py,'-m','pip','install','-q','--disable-pip-version-check','-r',SKILL/('requirements-asr.txt' if args.with_asr else 'requirements.txt')])
 npm=shutil.which('npm.cmd' if os.name=='nt' else 'npm')
 if not npm:raise RuntimeError('Node/npm are required')
 execute([npm,'ci','--ignore-scripts','--no-audit','--no-fund'])
 print(json.dumps({'python':str(py),'nodeRuntime':'installed','localASR':args.with_asr,'credentialsConfigured':False},ensure_ascii=False))
if __name__=='__main__':main()
