"""Report runtime and optional providers without exposing credentials."""
import importlib.util,json,os,shutil,subprocess
from pathlib import Path
from common import SKILL,setup_path
def report():
 setup_path();tools={x:bool(shutil.which(x)) for x in ['ffmpeg','ffprobe','node','npm']};modules={x:importlib.util.find_spec(x) is not None for x in ['numpy','fontTools','faster_whisper']};key=bool(os.environ.get('PEXELS_API_KEY'))
 if not key and os.name=='nt':
  import winreg
  try:
   with winreg.OpenKey(winreg.HKEY_CURRENT_USER,'Environment') as k:key=bool(winreg.QueryValueEx(k,'PEXELS_API_KEY')[0])
  except OSError:pass
 browser=any(Path(p).is_file() for p in [os.environ.get('CHROME',''),os.environ.get('BROWSER_PATH',''),r'C:\Program Files\Google\Chrome\Application\chrome.exe',r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe','/usr/bin/chromium','/usr/bin/google-chrome','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']);playwright=False
 if tools['node']:playwright=subprocess.run(['node','-e',"require('playwright')"],cwd=SKILL,capture_output=True).returncode==0
 return {'tools':tools,'python_modules':modules,'browserFound':browser,'playwright':playwright,'providers':{'local':'ready','commons':'public_api_requires_live_check','mixkit':'public_item_page_requires_live_check','pexels':'key_present_not_verified' if key else 'not_configured_optional'},'renderRuntimeReady':all(tools[x] for x in ['ffmpeg','ffprobe','node']) and modules['numpy'] and modules['fontTools'] and browser and playwright}
if __name__=='__main__':print(json.dumps(report(),ensure_ascii=False,indent=2))
