# 制作接口

Python 3.10+即可完成项目、检索和报告；视频探测/抽帧/截取需要FFmpeg/ffprobe。所有路径可含中文和空格。初次项目输出目录必须新建。

```text
python scripts/materials.py init --script 文案.txt --dest 新素材项目
python scripts/materials.py scan 新素材项目 --root 我的素材目录
python scripts/materials.py search 新素材项目 --unit U001 --provider commons --query "University of Hong Kong Main Building" --kind image --limit 3
python scripts/materials.py search 新素材项目 --unit U002 --provider pexels --query "student application documents" --kind video --limit 3
python scripts/materials.py search 新素材项目 --unit U001 --provider local --query "校园 图书馆"
python scripts/materials.py add 新素材项目 --file 其他来源候选.json
```

`init` 提取TXT/MD/DOCX/SRT，生成 `project.json`、`needs.json`、`assets.json`、`choices.json`、`attempts.json`。DOCX仅取正文文字。每个单元形如：

```json
{"id":"U001","text":"文案原句","purpose":"scene","visual_brief":"拍什么能帮助理解","must_match":["指定学校"],"queries":["中文词","English words"],"suggested_seconds":3,"fallback":"缺失时需要的图解或补拍","start":null,"end":null}
```

用途purpose为evidence/scene/process/comparison/metaphor/presenter。证据用evidence；一般场景用scene。无实际时间码时start/end为空，不能把建议时长当准确时间。

`add`接受一个候选对象或列表，核心字段：

```json
{"provider":"official","title":"实际页面或素材名称","kind":"image","unit_ids":["U001"],"source":{"url":"https://example.org/page","author":"来源主体","authority":"official","published_at":"2026-01-01"},"download_url":"","thumbnail_url":"","local_path":"已取得文件的路径（可为空）","rights":{"status":"unreviewed","name":"实际许可名称","url":"实际许可URL","attribution":"署名要求","notes":"待核对说明"},"visual":{"status":"unreviewed","notes":"尚未查看"}}
```

网页链接没有图片时kind可为page，保留待截图状态。URL必须HTTP(S)。用户文件通过scan入库，字段source定位到原路径；作者和日期未知时留空，不能猜。

## 检视、选用与截取

```text
python scripts/materials.py fetch 新素材项目 素材ID --scope preview
python scripts/materials.py inspect 新素材项目 素材ID --times 0,3,6
python scripts/materials.py review 新素材项目 素材ID --visual match --visual-note "实际看到了什么" --rights permitted --rights-note "已核对的使用范围" --attribution "按要求署名"
python scripts/materials.py fetch 新素材项目 素材ID --scope source
python scripts/materials.py choose 新素材项目 --unit U001 --asset 素材ID --reason "与这句的关系" --in 3 --out 6
python scripts/materials.py extract 新素材项目 选用ID
python scripts/materials.py report 新素材项目
```

先看预览再写review；视频可先下载后抽帧检查。source下载要求使用条件已核对。公有预览缓存不等于拥有复用许可。`review`中的视觉状态为match/illustrative/mismatch/unreviewed；使用状态为permitted/user_supplied/unreviewed/restricted/unknown。permitted必须有实际许可名称、URL及说明；user_supplied只记录用户本期提供的使用范围。

`choose`要求文件真实存在且未改变、视觉已确认、使用状态可用于本期；evidence单元不能选illustrative。视频必须有已探测时长和合法入点/出点，不支持凭空生成时间码。自动选用由助手在同一任务中完成；要用户挑选时提供候选报告，不要求用户使用命令行。

`inspect`只生成/登记抽帧，不自动把视觉状态改为“看过”。可用当前助手的图像查看工具检视。`extract`输出静音片段，用于配合原口播；原声轨和原文件保留。无素材可选时，fallback显示在报告中。

元数据已明确不相关的候选，可用 `dismiss 项目 素材ID --reason 原因` 排除；台账保留记录，报告单独查看，不能把这种判断写成已看过完整视频。
图片已有合适的本地预览且许可已核对时，`fetch 项目 素材ID --scope source --use-cached-preview` 可以复用已取得的缓存，记录真实分辨率和派生方式；不再发起网络请求，不把缩略图冒充原始全尺寸文件。

`report`生成HTML（可筛选选用/待确认状态）、CSV（便于查看）、剪辑交接JSON（供下游使用）。台账和报告的任何“已就绪”都来自实际文件与review/choose状态，不能靠搜索标题或许可字段自动变绿。
