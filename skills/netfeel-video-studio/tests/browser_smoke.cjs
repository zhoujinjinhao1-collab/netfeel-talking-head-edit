const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const {pathToFileURL,fileURLToPath}=require('node:url');
const {chromium}=require('playwright');
const project=path.resolve(process.argv[2]||''),reportFile=path.resolve(process.argv[3]||'browser-report.json');
const browserPath=process.env.CHROME||['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe','/usr/bin/chromium','/usr/bin/google-chrome','/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(p=>fs.existsSync(p));
(async()=>{
 const browser=await chromium.launch({headless:true,...(browserPath?{executablePath:browserPath}:{}),args:['--allow-file-access-from-files','--disable-gpu']});
 try{
  const page=await browser.newPage({viewport:{width:1080,height:1920}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto(pathToFileURL(path.join(project,'index.html')).href);await page.evaluate(async()=>{await READY;await document.fonts.ready});
  const model=JSON.parse(fs.readFileSync(path.join(project,'film.json'),'utf8')),count=Math.ceil(model.end*30),overflows=[];
  for(let i=0;i<count;i++){
   const t=i/30;await page.evaluate(async t=>{await renderAt(t);for(const im of document.images)await im.decode()},t);
   if(i%3===0){const found=await page.evaluate(()=>[...document.querySelectorAll('.st-scene h1,.st-display,.st-focus-question,.st-stop')].filter(e=>e.scrollWidth>e.clientWidth+3).map(e=>e.textContent));overflows.push(...found)}
  }
  let advances=true;const motion=[];
  for(const b of model.broll||[]){if(b.kind!=='video')continue;let hashes=[];for(const t of [b.start+.3,Math.min(b.end-.1,b.start+.9)]){await page.evaluate(async t=>{await renderAt(t);for(const im of document.images)await im.decode()},t);const src=await page.locator(`.st-real[data-asset="${b.selectionId}"] img`).getAttribute('src');hashes.push(crypto.createHash('sha256').update(fs.readFileSync(path.resolve(project,src))).digest('hex'))}advances=advances&&hashes[0]!==hashes[1];motion.push({selection:b.selectionId,distinctFrames:hashes[0]!==hashes[1]})}
  const actionData={swap:{left:'原来',right:'后来',verb:'转'},stop:{word:'先等等',sub:'问清条件'},questions:{items:[{text:'现在到哪一步',short:'阶段',at:0,icon:'ruler'},{text:'基础怎么样',short:'基础',at:1,icon:'exam'}]},strike:{text:'跟风选择',correction:'看自身条件'},fit:{left:'个人条件',right:'实际要求'},branches:{center:'选择路径',items:[{text:'方向一',at:0},{text:'方向二',at:.2}]},link:{left:'当前阶段',right:'下一阶段',verb:'衔接'},clock:{text:'开始时间'},timeline:{early:'较早准备',late:'较晚转轨',ticks:['阶段一','阶段二','阶段三'],lateAt:1,mergeAt:1.5,mergeText:'同一路径'},conclusion:{left:'同样选择',right:'结果不同',recap:['条件','时间']},text:{text:'先把问题问清楚'}};
  const actions=[];
  for(const [action,data] of Object.entries(actionData)){await page.evaluate(async ({action,data})=>{FILM.broll=[];FILM.semanticScenes=[{start:0,end:6,layout:'paper',action,headline:'动作验证',data,bodyY:200,presenter:{mode:'hidden'}}];await renderAt(2);await document.fonts.ready},{action,data});await page.screenshot({path:path.join(path.dirname(reportFile),'action-'+action+'.png'),type:'png'});actions.push(action)}
  await page.goto(pathToFileURL(path.join(project,'preview.html')).href);await page.evaluate(async()=>{await READY});await page.locator('#play').click();await page.waitForTimeout(350);const preview=await page.evaluate(()=>{const a=document.getElementById('sound');a.pause();return {duration:a.duration,currentTime:a.currentTime,error:a.error?.message||null}});
  const report={sourceFramePositionsChecked:count,overflows,motion,videoFramesAdvance:advances,actionsRendered:actions,preview,pageErrors:errors};fs.writeFileSync(reportFile,JSON.stringify(report,null,2));console.log(JSON.stringify(report));if(overflows.length||errors.length||!advances||preview.currentTime<=0||preview.error)throw Error('Browser inspection failed');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
