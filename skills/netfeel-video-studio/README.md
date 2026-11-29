# 网感口播工作室 · 三库匹配

从真人口播制作竖屏视频。助手负责听稿、选段、写分镜和核对来源，本地工具负责粗剪、倍速、动效、混音、装配和导出。交付 MP4、SRT、素材记录和可拖动的 HTML/JS 工程。

- **风格库**按资料解读、观点评论或经验分享选排版和配色。
- **动效库**让字跟着台词逐步写入、贴纸分拍出现、条件画线扣合，或在重点词上做短震。人物推近有单独的时间和幅度。
- **音效库**含 12 个 CC0 声音。支持从本地 WAV 或参考视频切出一段自有音效，按实际台词或动作混入，并保存来源。
- **真实素材**支持图片和静音视频，记录使用条件和取用时段。没找到素材时可以完成真人和图解段落。

## 安装

下载[独立 ZIP](../../downloads/netfeel-video-studio.zip?raw=true)，解压后将其中的 `netfeel-video-studio` 目录移入 `~/.codex/skills/`。Windows 通常是 `%USERPROFILE%\.codex\skills\`。使用自定义 Codex 技能目录时放入对应的 `skills/`。

需要 Python 3.12+、Node.js 18+、FFmpeg/ffprobe，以及 Chrome、Edge 或 Playwright Chromium。打开技能目录后执行下面的命令。已有带时间码的字幕时，可省略 `--with-asr`。首次本地转写通常需要联网下载语音模型。

```text
python scripts/setup.py --with-asr
```

没有可用浏览器时，在技能目录执行 `npx playwright install chromium`。Linux 还可用 `npx playwright install --with-deps chromium` 准备浏览器系统依赖。

## 使用

在新会话上传口播，附定稿或本地素材目录。示例提示词可以直接复制。

```text
用 $netfeel-video-studio 剪辑我上传的口播。
先逐句粗剪，然后从适合本期主题的风格中抽选一套。关键词跟台词分拍写入，
观点转折可以短震重点文字，并在适合的表情处推近。字幕保持稳定。
优先用我提供且允许使用的真实素材和音效。每个音效检查实际混入后能否听见。
制作 9:16、1.1 倍速竖屏，保留原声和简体字幕。先交 25 秒样片。
```

解压后可在浏览器打开 [三库图鉴](assets/direction/atlas.html)，重播动作、切换灰色白模或账号风格，并试听对应声音。

给现成工程重抽时，可指定段落和新种子。手选声音和其他已确认段落沿用。脚本用法见 [三库与语义动作](references/direction.md)。本地测试可用已安装依赖的 Python 运行 `scripts/demo.py 新演示目录`，生成无用户素材的演示工程及 MP4。有运行环境后，整个示例可纯本地渲染。

公开包包含 MIT 代码、OFL 字体和 CC0 音效。所有素材许可和作者可在 [NOTICE](NOTICE) 和音效目录找到。用户自带参考声音的用途由各项目单独记录。
