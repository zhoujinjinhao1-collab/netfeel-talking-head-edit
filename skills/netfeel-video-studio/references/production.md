# 工程接口与检查

## 运行环境

Python 3.12+，FFmpeg/ffprobe，Node 18+，Chrome/Edge或Playwright Chromium。优先使用本技能`.venv`中的Python运行`doctor.py`。首次用系统Python运行`python scripts/setup.py --with-asr`，它在本技能目录建立隔离Python环境并按锁定版本安装Python/Node依赖，不写全局包。Windows解释器为`.venv/Scripts/python.exe`，其他系统为`.venv/bin/python`，后续命令中的python均指它。缺浏览器时可`npx playwright install chromium`，或设置CHROME为已有浏览器路径。不要关闭用户其他程序。

所有CLI路径都可含中文与空格；输出目录和成片文件名必须新建。工具脚本执行确定动作；助手负责逐句选take、检视素材、许可、事实和分镜。

## 原话与粗剪

```text
python scripts/transcribe.py 原片.mp4 转写新目录 --model base --language zh
python scripts/rough_cut.py 原片.mp4 --edl 核对后的EDL.json --dest 粗剪新目录
python scripts/prepare_talk.py 粗剪新目录/rough.mp4 倍速新目录 --input-speed 1 --target-speed 1.1
```

EDL形如`{"reviewed":true,"segments":[{"in":1.2,"out":7.5,"reason":"保留完整的一遍"}]}`。in/out是原片秒数，严格递增、不重叠、不重排。粗剪只删选段，速度随后单独处理。若输入已1.1倍，声明`--input-speed 1.1`，其应用倍率应为1；不要凭语速猜已有精确倍率。

字幕用实际倍速底片的时间码，经助手核对为JSON数组`[{"start":0.1,"end":2.2,"text":"实际说过的原话","highlights":["原话"]}]`或SRT。本地ASR输出草稿和逐词时间，不自动视为定稿。base可能把课程或院校名识别为普通词，先核对再检索；可用`--terms "DSE,A-Level"`传短专名词表，或换更准确的模型/短窗复核，不把整稿作为提示。无素材目录也可继续公开检索，不扫描整台电脑。

## 真实素材交接

用`materials.py`完成needs规划、检索、预览、review、choose、extract、report。图片也执行extract以保存文件摘要；视频必须提取已查看的源入点/出点。

素材项目输出`剪辑交接.json`。同一任务内直接传给assemble，不让用户搬文件或填技术表。素材就绪只代表选段文件可用，不能宣称已经进入成片。

## 编排计划

基础字段如下。scene时间均为最终成片秒数，示例标签为虚构结构示例，不是成片必须出现的台词：

```json
{
  "targetSpeed":1.1,
  "camera":{"anchor":[540,900],"keys":[[0,1.015],[2,1.015],[2.2,1.08],[3.5,1.08],[3.7,1.015],[6,1.015]]},
  "scenes":[],
  "notes":[],
  "audio":{"music":{"mode":"none","reason":"原声与轻量动效"},"sfx":[{"time":2,"name":"join","gain":0.03}]},
  "semanticScenes":[
    {"start":0,"end":3,"layout":"presenter","action":"fit","at":0.2,"headline":"先看匹配","box":{"x":65,"y":90,"w":950,"h":400},"bodyY":150,"data":{"left":"个人条件","right":"实际要求","fitAt":0.4}},
    {"start":3,"end":6,"layout":"paper","action":"branches","headline":"再看方向","bodyY":220,"data":{"center":"选择","items":[{"text":"方向一","at":3.2},{"text":"方向二","at":3.6}]},"presenter":{"mode":"window","rect":{"x":610,"y":850,"w":400,"h":560},"crop":{"width":540,"x":-70,"y":-170}},"note":"示意关系，非结果保证","noteY":650,"source":"实际来源与适用条件","sourceY":1200}
  ],
  "placements":[{"selection":"交接中的选用ID","start":3.2,"end":5.7,"x":65,"y":720,"w":500,"h":330,"fit":"contain","rotate":-2,"label":"对应实景","required":true}]
}
```

semanticScenes按时间排序、不重叠。layout是presenter/paper/dark；presenter模式full/window/hidden。窗口crop必须按本条真实人脸校准；默认矩形裁切不是抠像。box/bodyY/noteY/sourceY/subtitleY按实际构图调整，尤其不要让图解、来源和嘴部争位。headline/fontSize、eyebrow、note和source都为可编辑文本。

action及data字段：

| action | data |
|---|---|
| swap | left/right/verb/verbAt，标签换轨 |
| stop | word/sub/subAt，刹车与追问 |
| questions | items:[text,short,at,icon]；icon为ruler/exam/map/question |
| strike | text/correction/strikeAt/correctionAt，语义否定 |
| fit | left/right/fitAt，拼合匹配 |
| branches | center/items:[text,at]，最多四方向 |
| link | left/right/verb/linkAt，连接 |
| clock | text，时间变量 |
| timeline | early/late/ticks/lateAt/mergeAt/mergeText，准备过程 |
| conclusion | left/right/operator/recap/recapAt，落锤与回收 |
| text | text；scene.font可选serif，rotate可选 |

data中的at类字段都是绝对成片时间，不能用源片时间。动画无需填满每个间隙；关键信息要有足够阅读时间。

placements绑定交接的真实选用ID。含start/end/x/y/w/h；视频默认正常速度、静音，playbackRate独立于口播。时长不足报错，不自动循环或长时间冻帧。可选credit、fit:contain/cover、zoom:[1,1.08]、rotate，以及marks:[{type:underline/circle,start,end,x,y,w,h}]，标注坐标为素材框内0–1。图片推拉仍是图片。

required默认true；已知可缺的项设false，未就绪时跳过并写素材缺口，其他项继续。不把未核对选用放进时间线。工程保存源记录与文件摘要，原文件不改动。

轻音效支持`{"time":2,"asset":"paper-turn","gain":0.035}`，`asset`取自`assets/sfx/catalog.json`。用`name`可继续调用tick/click/pop/swish/impact/paper/erase/join/stamp/stop。每个事件使用一个入口，`time`按成片时钟，`gain`通常0.025–0.05。详见[音效选用](sfx.md)。工程保留独立音效轨、实际使用的WAV和来源记录。普通原声阶段不用配乐。用户另要背景音乐时绑定真实文件及来源。

## 装配与导出

```text
python scripts/assemble.py --prepared 倍速新目录 --captions 核对字幕.json --plan 编排.json --handoff 素材项目/剪辑交接.json --dest 新工程
python scripts/render.py stills 新工程 新检查目录 --times 0.5,2.5,4.5
python scripts/render.py video 新工程 新成片.mp4 --segments 2
python scripts/render.py check 新成片.mp4
```

无素材交接时省略handoff且不编排placements；语义图解和真人可独立完成。需要样片可用`assemble.py --end 完整句末秒数`，计划中的语义场景/素材应落在样片内。长片分批组织分镜，渲染器默认两段，每个编码器两线程。

工程内preview.html是播放/拖动入口，index.html用于逐帧渲染；config.js为运行数据，film.json为同步快照。修改两份数据保持一致，重导到新文件；声音变化要重新混音。studio.js/studio.css为语义层，scene.js/style.css为基础字幕与镜头。不要在导出期间改工程文件，渲染会核对摘要。

最后检查实际MP4的来源、术语、条件、字幕、素材帧推进、音画同步与完整结尾。分别报告抽帧、ASR、技术核验和实际试听，不相互冒充。交付来源和缺口；除非用户要求，素材库的完整源文件不作为独立素材商品分发。
