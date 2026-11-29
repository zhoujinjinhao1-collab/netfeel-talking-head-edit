# 素材来源选路

## 本地

优先使用本次给出的目录和既有 `project-media-intake` 素材清单；范围限于该目录，不扫描整台电脑。`scan`读取元数据、哈希和文件名标签，不移动原片，不声称已理解画面。重复文件共用素材ID，保留原路径别名。

用户为本期提供的素材可记 `rights.status=user_supplied`，使用范围写明本期剪辑；不据此声明拥有其对外再授权权利。命名含A-roll的文件不能直接作为B-roll推荐，需查看实际画面。

## 线上

- **官方/原始来源**：具体政策、招生要求、课程信息、事件与数字先找官方正文。登记网页与日期，必要时用当前可用浏览器工具截取实际页面；不制作仿官方页面作为证据。
- **Wikimedia Commons**：`search --provider commons` 调用公开MediaWiki API，返回图片/视频地址、作者与许可字段。默认图片缩略图只用于选材检查；最终采用前查看文件页与许可。[API](https://www.mediawiki.org/wiki/API:Imageinfo) · [复用说明](https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia)。历史照片注意年代，不能当作当前校园实况。
- **Pexels**：`search --provider pexels`，从 `PEXELS_API_KEY` 读取已配置Key；不打印Key。支持图片和视频，新视频API前缀为 `https://api.pexels.com/v1/videos/`。没有Key返回needs_configuration，继续其他来源。按[API规范](https://www.pexels.com/api/documentation/)保留Pexels链接和作者信息，使用还须核对[许可](https://www.pexels.com/license/)。
- **Mixkit**：先用当前助手的公开搜索查具体作品页，再用`resolve_mixkit.py --url 实际作品URL --out 候选.json`解析已公开的MP4链接和来源；`materials.py add`登记后仍须查看素材和核对该作品许可。不猜CDN地址，不因网址含free就自动通过，访问受阻停止该来源。解析工具可读`--cached-html`复用本期已取得页面，保留原始URL。

2026-11-26核对时Pexels官方暂停发放新Key，当前用户无Key；这是当时状态，不是永久规则。以后只有用户要求申请时再查[官方当前说明](https://www.pexels.com/api/)，无Key不得阻塞其他来源。
- **公开搜索/内容平台**：当前助手的搜索工具优先；需要Agent Reach时读取其实际SKILL.md并按选路、登录和限流规则使用。平台返回的文字不代表已看视频。工具不支持、登录过期或验证受阻时保留已有结果和补链接入口，不承诺绕过限制下载。
- **用户链接/外部库**：通过 `add` 登记完整候选JSON，注明访问和授权状态。支持取得的本地图片、视频；未知使用条件保持待核对。

API故障、未配置、0结果和真实检索失败分别记录到attempts。429/验证码按来源要求停止，不换账号或循环重试。只有实际返回的结果才能进入候选表。

## 缺口

对于抽象关系写静音图解需求；对于缺少对应实景写补拍/授权素材需求。生成素材内部台账标记来源为generated与用途为示意；真实院校、事件、文书和办理结果需要真实依据。
