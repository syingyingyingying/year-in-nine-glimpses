# YING | Year In Nine Glimpses · 年度九格

**把你的故事塞进九张图片里。**

这一年，你过得也很丰富嘛！记得多多记录生活，感受生命的美好。

Turn your photos into nine glimpses of a life worth remembering.

> **P60 development preview (2027-01-02)** | Local desktop and CLI + experimental WeChat Mini Program | Python + Pillow | No API key required. Optional offline SigLIP classification with batch photo review; no API key.

### 先看成品，再讲自己的故事 / Try before importing

<img src="docs/mini-sample-p54.jpg" alt="Three actual 9:16 mini-program canvas renders with eight CC0 sample images" width="700" />

*P54 小程序一键体验：8 张公开 CC0 照片、3 段虚构示例、3 张实际画布输出（桌面 Canvas 适配验证，不是微信真机截图）。[素材许可与出处](miniprogram/demo/README.md)。*

- **小程序开发预览**：用微信开发者工具打开 `miniprogram/`（需具备自己的合法 AppID 才能进入正式开发及真机验收），空白草稿点击「先看看成品」。不读私人相册、不联网，不覆盖已有草稿。示例可以试改文字、比例、构图；结束体验后再加入自己的照片。[开发与验收说明](miniprogram/README.md)。
- **桌面/CLI**：已有 Python + Pillow 即可离线体验；详见下方 Quick start 和 [原创插画演示命令](LOCAL.md#先看一遍演示)。支持年度、季度、月度、旅行和任意主题，不必固定九张。
- [早期 87 张公开照片九图演示](docs/public-demo.jpg)（[素材许可](docs/public-demo-credits.md)）。这些都是公开或虚构测试，不是开发者的私人相册。


## 为什么做这个项目？

照片不仅仅是日期、地点和像素。同一年的生活可以有时间线、四季、颜色、人际关系、反差、兴趣、美食和成长这些不同的阅读方式。YING | Year In Nine Glimpses 的目标是让每张海报有自己的叙事和设计，而不是九个一模一样的拼图模板。

```mermaid
flowchart LR
    A["照片 + 可选说明"] --> B["素材整理 / 去重"]
    B --> C["九个主题 / 文案审核"]
    C --> D["全局选图 / 版式"]
    D --> E["逐页渲染 / 验收"]
    E --> F["9 张高清图"]
    C <--> U["用户确认"]
    D <--> U
```

## 九种可以组合的视觉语言

| 视角 | 设计方向 |
|---|---|
| 年度封面 | 彩色剪贴与大幅主图 |
| 月份回顾 | 手账或台历 |
| 阶段变迁 | 电影胶片 |
| 地点与轨迹 | 邮票、地图、车票 |
| 春夏秋冬 | 四季色卡与画册 |
| 人物与友情 | 合照照片墙 |
| 身份与反差 | 编辑杂志、VS 对照 |
| 美食与自我奖励 | 手绘菜单、小票 |
| 成长与解锁 | 游戏存档、通关报告 |

每个用户都可以更换主题。天气、心情、首次体验、年度最难忘、真实数据、年度关键词、日常活动等也可以成为独立板块。我们不自动编造统计，不把角色、年龄、城市或经历写成固定模板。

## 当前内容

- [Agent Skill](skill/year-in-nine/SKILL.md)：从素材审计、文案审核到九图生成的工作流。
- [设计与验收标准](skill/year-in-nine/references/design-and-qa.md)：视觉语言、构图、裁剪、去重、隐私、逐页验收。
- [开发交接与路线图](CODEX_HANDOFF.md)：开源引擎的模块、数据结构、测试与里程碑。

### 使用 Skill 草稿

在支持 Agent Skills 的环境中，将整个 `skill/year-in-nine/` 作为一个独立 Skill 供代理使用（遵循该环境的安装方式）。或者直接让代理读 `SKILL.md` 与关联参考文档，再提供自己的照片和说明。

此时代理仍需要可用的照片读取和本地图片渲染工具；见 [本地 CLI](LOCAL.md)。

## Quick start / Try it locally

```bash
git clone https://github.com/syingyingyingying/year-in-nine-glimpses.git
cd year-in-nine-glimpses
python -m pip install -r requirements.txt
python doctor.py
python studio.py
```

For CLI instructions and the fully synthetic demo, see [LOCAL.md](LOCAL.md). Studio requires Tkinter; on systems without Tkinter, use the CLI. Optional HEIC/HEIF support requires pillow-heif. Windows 默认微软雅黑；Linux/macOS 尝试可用简体中文字体（如思源黑体 SC）。使用 doctor.py 检查实际字体、CLI、窗口显示和可选 HEIC/离线识图支持。如果需要，可设置 NINE_FONT、NINE_BOLD 指向本机字体。不会自动安装字体或联网。

**Verified development milestones:** unit tests; 60 / 120 / 200 photo regression runs; 200-photo semantic-label demo used agent-reviewed labels, not a built-in recognition model. Automated checks do not replace a visual review on a phone.

### YING 不只是一款拼图工具

核心是**从真实的照片和本人备注，发现这一年的故事**：

1. **年度发现**：哪些月份留下更多记录、走过哪些已填写地点、四季分别有哪些事件、哪次是本人标记的首次体验、哪些不同画面能形成有依据的反差。
2. **讲故事的方式由你选**：轻松有梗、温柔有共鸣、清爽纪实；也可以把友情、探索、成长或日常放在回顾优先级中。YING 不擅自推断价值观、情绪或人物关系。
3. **让发现真正变成图文**：可把选中的故事标题应用到建议页，也可在单页按四季、地点、事件或已审核的类别分组，形成真正有内容依据的结构。时间不明、地点不明均显式保留，不编造。
4. **保留真实细节**：用户自己的照片说明、第一次、相聚与离别、奖励自己的故事，是最有温度的素材。数字只是回忆的入口，不是人生KPI。一起经历的照片可以批量补记；只记得月份就填月份，不凭空捏造具体日。

### 当前可用的主要编辑能力

- 整页排版对比，以及只重排有变化的页；照片快速换图、加图、移除和跨页交换。
- 7种相框、5种组合风格、6类可独立设计的文字、11种情境贴纸；自定义设置优先于主题默认，贴纸自动避让内容。
- 手动选区裁剪并恢复整图，4种输出比例独立保存。支持九图 PNG/JPG 分享副本及可选 ZIP，只包含成品。所有操作都可预览，不修改原始照片。
- 首次运行可用 `doctor.py` 检查 Python、Pillow、实际中文字体和窗口显示。60张原创演示可离线生成九图。

开发状态：核心渲染与本地命令行已实测；桌面界面已集成，实际 Windows/macOS 窗口操作仍待独立验收。项目不自动发朋友圈或上传私照。

## Roadmap / 开发路线

- [x] 核心策划、审稿与视觉设计规范
- [x] Skill 草稿与质量检查准则
- [x] 本地图片导入、EXIF、素材索引和重复组检测
- [x] 全局选图与可复现的九页渲染引擎
- [x] 60 / 120 / 200 素材的测试及视觉回归（P0；高密度版仍需进一步打磨）
- [x] Local Studio, photo-level review, page edits and export (P1-P2 preview)
- [x] Optional agent-assisted visual-label import and explicit approval (P3)
- [x] 月度、季度、旅行与自由张数回忆册（本地与小程序开发预览）
- [x] 小程序无需相册授权的公开素材体验（P54）
- [ ] 微信真机体验、合法 AppID 与发布审核；互动年度报告、动态视频仍待探索

## Privacy / 隐私原则

- Local-first: keep your original photos and project metadata under your control.
- A user chooses what may appear in their report, including people, captions and privacy redactions.
- No private user photos, personal chat logs, real ID cards, API keys, private paths, or generated personal reports belong in this public repository.
- Public examples must be synthetic, original, or properly licensed. The project does not auto-post to social media.

**输出目标：** 9 张独立的高清 PNG，默认 9:16（1080×1920），也可无拉伸重排为 3:4、4:5、1:1。优先保留完整照片，支持独立页编辑、手动可逆裁剪、风格、文字及贴纸。

## English summary

YING | Year In Nine Glimpses is an early-stage, local-first open-source project and reusable Agent Skill for transforming personal photo collections into nine visually distinct recap posters. The workflow emphasizes user-approved facts and captions, thoughtful global photo selection, no unnecessary duplication, user-approved non-destructive cropping, diverse layouts, editable plans, and export verification. Run nine.py locally with Pillow.

Contributions that improve the story planner, design systems, deterministic rendering, accessibility, localization, licensing, testing, and privacy are welcome.

## License

[MIT](LICENSE) for this repository's code and documentation. Fonts, icons, images, third-party tools and their outputs retain their own licensing terms; do not redistribute assets without appropriate permission.

### Density benchmark / 高密度 P0

The current offline engine can export 200 photos in nine posters. Dense pages use editable event sections and aspect-ratio-aware layouts instead of a fixed per-page photo cap. The resulting page previews, source credits and QA report are kept locally; only appropriately licensed material may be redistributed. Exact caption edits and single-page export are verified. High-density hero sizing and phone-size captions remain quality iteration items.

## P1 local preview

Run python studio.py for a local desktop workflow: import a photo folder/ZIP, optionally provide date/caption/tags, review each page and title, select its lead, then approve the nine PNG exports. No network or API key is required. Theme inference uses available dates and supplied text metadata only; it does not identify objects or people in an unlabelled image.

### P2 photo review

The local Studio now provides a photo-level review window: search files, preview images, edit captions independently, confirm date/tag/city/event/people/priority/page preferences, exclude a photo without deleting it, and replan only after confirmation. Undo restores an immutable project snapshot. Local color, luminance, saturation, resolution and edge-energy metadata are only quality cues, never semantic object recognition or face identity.

### P3 agent-assisted visual categories (preview)

Optional offline exchange: python vision.py sheets PROJECT NEW_FOLDER; a vision-capable agent can review the local contact sheets and supply hash-bound JSON labels; python vision.py suggest PROJECT LABELS.json checks and stores pending suggestions without modifying the draft; python vision.py approve PROJECT LABELS.json explicitly accepts them and recomputes the plan. The engine never sends photos to a model or external service. User captions/dates/locks remain authoritative. Without visual labels, the engine does not infer image semantics.

## P4 · Story & annual report preview

The story layer summarizes **selected photos**, not the user's entire life:
- Valid dates and missing dates, months ranked by photo count (not happiness).
- User-supplied city, event, first-experience and keyword labels with supporting photo IDs.
- Approved visual categories and measured colors, explicitly separate from personal facts.
- Optional page title/subtitle drafts in playful, plain or warm voice; review in the local Studio under the story button. The rule-based draft is not a language model.
- Export a private story brief and import a user-approved draft. Validate source IDs and the exact project fingerprint. No automatic upload or external API.
- Approve one or several page drafts after actual-render checks, and undo the last change safely. Photos, photo captions, allocation and existing exports remain untouched.

See LOCAL.md for CLI instructions. Missing dates, emotions, relationships and life events are never inferred from pixels.

## P5 · Local image classification (optional preview)

YING now supports a real optional, CPU-only SigLIP ONNX model. It creates image-category suggestions in a local JSON file; a person can edit/decline categories and explicitly approve them before replanning. No photo or caption is sent to an API. Uncertain images remain unlabelled/unknown instead of being guessed. Existing manually approved labels are not overwritten unless a user explicitly requests a new suggestion pass.

**Measured diagnostic benchmark** (200 public example photos compared with earlier visual-review labels; not an independent generalization benchmark): initial prompt version matched 118/200 top labels; revised prompts matched 148/200. On 50 calibration photos we selected a conservative logit margin of 2.0. On the other 150 photos, 88 received a suggestion, 79 of those matched a reference label (89.8%); 62 were deferred. This is a selective match rate, not 89.8% overall accuracy. No identity, emotion, exact place, dates, or life events are inferred. Model suggestions require review.

See [LOCAL.md](LOCAL.md) for the separate download and optional dependencies. Model weights are not included in this repository. Base model: [Google SigLIP](https://huggingface.co/google/siglip-base-patch16-224) (Apache-2.0); [pinned ONNX conversion](https://huggingface.co/Xenova/siglip-base-patch16-224/tree/4649052661e53c7000355844105f8a1792088239). Output is experimental, and classification can be wrong, especially for ambiguous activities and overlapping subjects.

## P6 · Batch photo review / 批量看图审核

- Eight large thumbnails per page; filter by suggested category or review state, search by file name, and open a larger photo preview.
- Nothing is pre-approved. Select the photos you have looked at, then accept their individual suggestions, assign 1–3 corrected categories together, or skip their labels without removing photos from the album.
- Save a private JSON checkpoint and resume from the photo-review window without rerunning the model. Suggested categories and human decisions are stored separately.
- Reject stale checkpoints if the photo inventory changes; verify photo hashes before applying the confirmed subset. Existing exports are never replaced, and the previous draft is recoverable.
- Chinese controls, no API calls. Category accuracy is unchanged; this release improves human review, not the underlying classifier.

See [LOCAL.md](LOCAL.md) for the workflow.

## P7 · Adaptive poster layout / 自适应构图

新生成的密集海报不再只比较横排：封面、旅行、人物、色卡、反差等主题可以尝试左右并排和错落组合。选择同时考虑实际照片像素面积、最小可读尺寸和主图优先级；不裁掉照片内容，不改已经确认的文案或分类。部分标题可根据本机字体使用宋体、楷体或展示字体，未安装则回退。已保存的旧版式保持原样。

同一批公开测试素材重跑（87 张与 200 张）：九图均无遗漏、无重复，主图为最大照片分别 9/9 和 9/9；平均照片面积占比分别 57.3%→59.0%、59.9%→61.2%。个别小照片略缩小（最短边分别 122→115 px、91→85 px）；自动指标不代替审美检查。17 项自动化测试通过。识图模型未改，桌面交互仍待实机验证。

## P8 · Choose a composition / 本页版式对比

在 Studio 选择“对比本页版式”，可以同时预览当前版式、横向画册、错落双栏、主图放大、均衡相册等实际渲染结果。每个候选都用同一批照片、相同文案、相同主图，显示照片占比与主图是否最大；不适用或完全重复的候选自动隐藏。均衡相册可以牺牲主图大小让其它照片更显眼。只有选定后才保存本页，历史成品和其它八页不变，旧草稿留有快照。可通过 CLI 使用，参见 LOCAL.md。

19 项自动化测试全部通过；87 张公开素材真实对比四种版式并选择主图放大，单页重新导出后其它八张 PNG 的 SHA256 完全相同，仍为 87/87 张、零重复。桌面按钮已接入真实逻辑，但本机交互显示尚待实机验收。

## P9 · Quick photo refinement / 局部照片精修

Studio 新增照片精修入口：追加本地照片到素材池；换图、添加、移出、跨页移动、交换、修改照片说明。无需重新导入全部相册，修改前真实预览，确认后只调整受影响的页面。移出只是退回素材池，不删除原图；重复、禁用与锁页冲突会阻止保存。可撤回最近一次精修。全套导出会自动重用未改变且哈希已验证的旧图，修改多页也不会强制重渲染整个相册。

22 项自动化测试通过；87 张 CC0 实例交换第 1 和第 6 页的一张照片，七张其它 PNG 的哈希完全一致，仍为 87/87 张且零重复。追加新照片不改变已有排版；可从素材池选择加入。桌面交互界面已接入，但仍待有显示器的实机复验。

## P10 · Frame and type editor / 相框与字体精修

单张照片或整页可切换原版、白色相纸、邮票齿孔、复古胶片、彩色撞色、手账胶带、极简细线。相框绘制在照片外边缘，完整保留图像；可预览实际占比。每页标题可选择系统字体搭配或直接选择本地 TTF/OTF/TTC 文件，真实显示实际字体名。缺失字形拒绝导出而不生成乱码。所有设置先预览再应用，只修改本页，不重写其它页面。

实际公开素材四种相框/字体组合已渲染；包含系统思源宋体、思源黑体及可选站酷快乐体、马善政毛笔体。可选字体由用户本地提供，不随 MIT 代码分发。24 项自动化测试通过；87 张素材修改第 1 页后其余八张 PNG 哈希一致。桌面视觉交互仍待实机复验。

### P11 · Multi-aspect export / 多比例独立导出

在 Studio 中选择 **其他比例**，可预览当前页后导出 3:4（1080×1440）、4:5（1080×1350）或 1:1（1080×1080）。不是对竖屏成品裁切、拉伸或添加黑边：以原始照片及文案为基础，重新计算照片尺寸、分组与位置，保留整张图、主图、相框和标题字体。原 9:16 草稿与版本不变。九张独立导出到项目的 `ratios/<比例>/vXXXX/png/`；如任何页面无法安全容纳全部内容，则停止该次输出并提示页码，不自动删图。CLI 示例见 [LOCAL.md](LOCAL.md)。

The default 9:16 master is untouched. Preview a real reflow for 3:4, 4:5 or 1:1; each export has its own version, layout and QA report. The source photos and captions are not cropped or discarded. A crowded page may require manual edits or a taller ratio.

下一步设计方向：按主题变化的标题位置、字体角色（标题／注释／日期／英文）、可预览的局部裁切与更丰富的原始手账元素；默认保留全图，用户明确选择才裁切，不自动遮挡人物。保持九页不同视觉重心，不做通用海报编辑器。

### P12 · Selective photo crop / 自选裁剪

Studio 中选择“照片裁剪 / 恢复整图”，在原图上拖动矩形选区，预览实际整页效果，确认才保存。照片的源文件不动；仅记录竖正后的像素坐标。允许用户主动突出人物或移除无关背景，默认完整保留照片，不自动裁剪。移动、交换、重新分配及多比例导出均按同一素材已确认的选区处理；可随时恢复整图。其它八页保持不变，原成品不会覆盖。

The photo crop is explicit, local, reversible and shared by the chosen asset across aspect ratios. The engine uses the cropped dimensions to reflow, and applies previously authorized privacy regions in original coordinates before cropping. For uncropped photos all prior full-frame behavior is retained.

### P13 · Typography roles / 分角色文字设计

Studio 新增“文字设计”：主标题、副标题、照片批注、英文标签/年份、分区小标题、页内/页末注释（按页面实际内容提供）均可独立选择字体、颜色、字号比例与安全区内的左／中／右对齐。支持系统字体及本地 TTF/OTF/TTC；预览显示实际字体、实际字号、低对比度与缩小警告。确认后仅修改本页，可按角色恢复原版；多比例重排继承该页文字设置，不改变原图和旧成品。已有相框/标题字体工具仍可用。

Each available text role is independently editable. The engine fits text inside the existing safe box rather than covering the photos; it reports actual font family and size, warns about approximate low-background contrast, and rejects missing glyphs or overflow. The UI previews before approval and never requires a paid font.

### P14–P16 · 组合风格、贴纸与首次运行

五款原创建议主题（奶油手账、复古胶片、邮票旅行、撞色杂志、极简画册）同步改变底纸、相框、配色、文字默认及装饰标记；在同一页真实对比，保留个人精修。11 款原创情境贴纸按用户指定大致区域与大小寻找留白，不遮照片和标题，紧凑页面可缩小或安全停止。首次运行前执行 `python doctor.py`，会报告实际简体中文字体、Pillow、Tkinter 类别及可选依赖，不执行安装和联网。Linux 无字体环境变量时已实测发现 Noto Sans CJK SC，并生成60张原创样本的九幅成品；Windows/macOS实际交互未验收。

### P17–P19 · 把故事放在第一位

- P17：分享九图，支持既有任意比例版本的无损 PNG 或高质量 JPG、可选 ZIP，核验九张哈希/尺寸并只输出 01–09 图像；不会带出项目原图、备注及定位信息。
- P18：本地年度发现，依据本人填写的时间、地点、事件、首次与奖励标签、照片说明和已审核的画面分类挖掘故事。提供三种语气、五种回顾优先角度、南北半球季节、支持照片及实际海报预览。照片最多的月份不是最快乐的月份，未知不补造。
- P19：选中本页后，可按四季、城市、事件或已确认类别组织内容，将真实照片和对应备注组合成有叙事的四季手账、地点相册等。保留照片分配和原说明，不改变其它八页；若相关证据改变需要重新确认。可恢复普通构图。在测试中，87张公开照片的12条明确虚构示例日期/事件被正确归入四季，75条未知日期不被补造。真正的个人年度报告应基于用户自己的实际资料。

### P20 · 一段回忆，一次补记

选中多张属于同一事件的照片，批量补充真实月份、地点、事件和标签，先检查已有记录与拟修改清单，再确认。个人照片原说明不被覆盖，默认只补空白，精确日期不会被批量月份覆盖。仅知道月份即可参与四季和月份回顾，但绝不自动构造具体日期。当前九页的照片分配不变，年度发现基于新增证据刷新。

### P21 · 九种视角，不套同一份总结

年度发现中的“九角度整册策划”会根据现有照片证据与本人选择的回顾重点，匹配不同主题到九页；全册最多一个同类主题，反差需要同页两张支持照片，四季需要同页至少两个季节。没有足够证据的页保留原样，不编经历、不强行凑九个发现。对照当前文案与建议，勾选、真实渲染预览、确认后才修改选中的标题和副标题；照片、主图、原说明、构图及旧导出都不变。当前阶段不自动重分配照片，仍可独立调整主题分组。

### P22 · 让照片走向自己的故事

在年度发现中选择回顾重点，再打开“按故事重新选片”。自主选择参与的页面，按已知照片证据交换位置；封面、主图、锁页、优先照片、已有已确认故事和手工分组不动。每页数量不变，原照片说明随照片移动，所有照片仍各出现一次。新旧真实排版、原文与建议、进出照片数量及可核实依据一并呈现。仅在整批确认后保存，可使用撤回最近照片精修恢复；原始素材和旧导出不会修改。缺乏证据不强行重排，也不猜测经历。

### P23 · 让故事决定视觉语言

年度发现中的“让故事决定风格”：不是给九页随机换模板，而是结合已确认故事和本页真实证据，推荐旅途明信片、四季色卡、友情相片墙、人生存档卡、觅食小票、胶片或留白画册等。新增四套原创视觉组合；已确认或已有不同手动风格的页不被覆盖。地点、四季等只有分组依据与实际排版都通过检查才重新分组。默认不改文案，用户可选择同时采用有据的建议标题。真实新旧对比后确认，原图、已有单张相框、每页照片及其说明保留；密集页可预览窄边框以保留图片面积；可撤回。

### P24 · 从素材到年报的制作向导

新建项目后自动打开制作向导，也可随时从 Studio 打开。显示真实导入、去重与未选素材数量、有效月份、原说明、可用故事角度、已应用风格及各比例成品状态，给出下一步入口。没有日期或备注并非错误，可以跳过直接做相册。导出版本不仅核验九张成品的哈希、尺寸及元数据，并区分当前草稿与历史版本；分享默认优先当前，选择旧版需明确确认。所有操作只在本地，不自动发布。

### P25 · 九图排版体检

制作向导中的“排版体检”逐页真实渲染，指出小图（含照片编号）、主图是否最大、照片占比、实际字号、估算文字对比度与贴纸缩小情况。阈值是手机阅读提示，不是审美评级；有意留白可以保留。对有提示的页面可比较既有安全构图，只有确实改善相关问题且没有明显损害其他指标、照片和可见文字不减少才推荐。应用前真实新旧对比，可撤回；不自动移动、裁剪、删除照片或改文案。九页原始资料、旧成品与其它页保持原样。

### P26 · 先讲故事，再收到自己的回忆礼物

“讲故事 · 自由成册”是与传统九图并行的入口：选照片文件夹或 ZIP，选择年度、季度、月度、旅行或任意阶段；像聊天一样讲时间线、想记住的人和事、自己的感受。可输入 1–24 张成品，或让系统依素材量自动选择。既支持“6月12日：……”也支持“四月赏花，七月去海边……”的明确时间短语；可选起止月份或日期，透明统计筛除及保留未知时间的照片；原话不改写，日期仅用于筛选，只有本人确认或与已有地点/事件/照片说明等相符的依据才关联照片，其余照样排版、但不推断照片里的事件。按故事组织设计，自动选择多种视觉方向、真实预览所有成品。单次确认保存为独立回忆册，不覆盖原九图或原件。完整输入留在私人故事文件，图片目录只有成品。

### P27 · 让照片主动引出你的故事

自由成册中的“跟着照片聊几句”会从实际日期、本人填写的地点或事件、已审核画面类别及其他照片中给出少量可跳过的回忆问题。用户写自己的回答，可以关联缩略图、明确确认整组、或从全部照片分页挑选。本人确认的照片关联优先于原说明；日期只筛选候选；即便没有 EXIF，也能按真正的记忆组织画面。不勾照片也可以只留下原话，不推断其具体对应。已有回答可查看、修改或移除，一次真实预览后保存，不增删原始照片，也不上传。


### P28 — 先让第一份回忆礼物可靠

照片访谈和自由文字在当前项目中保存私人草稿；关闭后可继续上次没写完的话，已有回忆可单独修改关联、也可选择不关联。时间只帮助找候选照片，不再把同日照片自动归为同一事件。确切本人关联优先；没有本人关联或相符的已有说明时，原话在海报上标明未关联照片。


### P29｜让真正的回忆成为主角

自由成册优先用用户已关联的回忆内容决定视觉主题，并以关联照片作为主图。没有关联时，优先已有照片说明，再参考可信视觉标签；未关联的原话不替照片决定主题。同一主题跨页可保持连续视觉语言，而不是为了不同而强行轮换。主题来源和主图编号写入本地成册核验记录，不上传任何照片。


### P60 | Trim distractions, only when you choose

Photos remain fully visible by default. On a single-story poster, choose a photo, adjust its four edges from 0–25% while viewing a shaded keep/discard guide, then explicitly apply the trim. The renderer uses the actual source rectangle and reflows that single poster without distorting the aspect ratio, deleting the picture or altering any stored source image. An original image can be restored at any time; crops are bound to exact source digest, ordered page contents and output ratio, and never automatically migrate to new pages. Measured geometry and selected-hero protection reject damaging edits. 135 automated tests passed, including exact source coordinates, cancellation and storage failures. All three stories in the eight-CC0-photo demo were edited and restored in both ratios; eight originals per run retained exact SHA-256, other posters and restoration were byte-identical PNGs, zero album writes. [Actual optional crop comparisons](docs/p60-optional-crop.jpg). Native-device preview controls remain to be tested in WeChat.

### P59 | Make the photo that matters the actual hero

Choose a visible photo on the finished single-story poster and let YING search ordered hero-band, row and column arrangements. For a new manual selection, the chosen photo must be within 98.5% of the largest image area, at least 82% of the prior total image coverage must remain, and the smallest other photo must pass measured readability protection. No crop, reordering, source-star edits, or silent deletion. If the selected proportions cannot meet the guard, the original poster stays intact. Dense/structured pages and mixed group-focus walls retain their own layout priorities. A manual hero is page-local and reversible; restore automatic layout and photo order exactly. 131 automated tests passed; ten attempts on eight CC0 sample photos across both ratios yielded seven accepted selections and three protected rejections, with identical unaffected/restored PNGs and zero album writes. [Three actual 9:16 before/after comparisons](docs/p59-hero-choice.jpg). Native-device testing remains pending.

### P58 | Make a finished poster feel like yours

Choose a curated colorway by its swatches directly beside any single-story page, or return to photo-led automatic colors. Three to four original options per theme change the paper, ink, frame and accents without filtering photographs, changing their crop, rewriting the story or moving photos. Preferences are bound to the exact ordered photo identity, theme and aspect ratio; compact story pages retain their independent section colors. Only the selected poster is redrawn and its previous save receipt reset. 128 automated tests passed; all three sample stories were rendered through the actual Page flow in both ratios, with 20 manual colorway selections. Unaffected pages and automatic-color restoration were byte-identical PNGs, with no album writes. [Actual colorway comparisons](docs/p58-page-colorways.jpg). Native-device verification remains pending.

### P57 | Refine the displayed story from the finished poster

Edit the main title, optional chapter, displayed story paragraph, section quotes and closing line directly on the currently previewed poster. These are page-local author-approved display edits; the original memory text, photo captions, layout grouping, and other pages remain intact. The exact photo identities, ratio and unedited source words bind the draft choice, so changed source stories or page splits do not inherit a stale edit. Structural month, route, season and contrast headings remain unchanged. Restore the original displayed words with one click, review actual geometry before saving, and re-render only the affected page. Previously saved album copies are never deleted. 124 tests passed; the actual Page flow with eight CC0 sample photos rendered both aspect ratios, two unaffected pages per ratio were byte-identical, restoration was byte-identical, and a compact four-month page retained its sections. [Sample before/after and edited timeline](docs/p57-page-copy.jpg). Native-device verification remains pending.

### P56 | Design the paper, not just the photo grid

Six different editorial heading treatments and twelve original theme-specific vector ornaments now give single-story posters more distinct identities: friendship envelopes, travel tickets and compass, menu receipts, chapter badges, botanical shapes and scrapbook stars. Only measured free space is used; every photo and caption has a protected region. Crowded pages skip decoration, and no decorative words or false achievements are added. Timeline, season, route and contrast pages use their own lighter title treatments without changing their layout. [Six actual Canvas-rendered styles](docs/p56-editorial-styles.jpg). 119 tests passed; 12 before/after real single-story render pairs in both ratios had identical image geometry and 48 photo interiors pixel-identical; eight real structured-page renders also matched previous preflight geometry. Native device testing remains pending.

### P55 | Paste a whole timeline, confirm the photos once

Already written a year's story in your notes? In the mini-program, every photo has its visible reference number. Paste each chapter as `1-3,5 || 1月｜跨年 || 你的原话` (single full-width bars inside the chapter title retain the timeline / season / route syntax). Inspect the numbered photos and text together, then confirm all new memories in one operation. Existing memories and captions are not rewritten; duplicate, already-linked, missing or out-of-range photos are rejected. The unconfirmed draft survives relaunch; changed photo identities or associations require an explicit recheck. 116 automated tests passed, including 60 simulated photo entries linked to 12 months in one confirmation. The same entry produced this [eight-image, four-month timeline in both real desktop Canvas ratios](docs/p55-batch-timeline.jpg). Native WeChat device testing is pending.

### P54 | Try the story-to-poster experience without personal photos

The mini-program now loads eight embedded CC0 photos and three clearly labelled fictional sample memories directly into an empty draft. It renders three posters through the same planner and preview flow as a personal project, without an album request or network request. The example is saved as an explicitly marked local demo, may be edited and switched between ratios, and can be cleared before importing private photos. Existing personal drafts, unsaved words and future notes are protected; file integrity and storage failures roll back all newly written example copies. No automatic album export. 112 automated tests passed; the actual desktop Canvas adapter rendered all three pages in both ratios (8/8 images, no repeats, no album writes, successful demo cleanup). Native WeChat execution and package size validation remain pending.

### P53 | Change the actual composition, not the photos
- A finished ordinary poster can offer a second layout when the solver finds meaningfully different placement while preserving story order, original aspect ratios, readable images and starred prominence. Alternatives maintain at least 90% of the original photo coverage and a bounded minimum-side loss; no alternative is offered for dense or distinct focused/semantic layouts.
- Switch directly in the full-size preview, restore the recommendation in one tap, and recover the choice on reopening the same ratio/story/photo identities. Only the changed page's proof and album receipt are reset. No source photo or text changes.
- 109 mini-program tests passed. Twelve documented CC0 photos made four actual canvases per ratio; 2/4 pages offered an alternative at 9:16 and 3/4 at 3:4. Tested one switch in each ratio, visually inspected the changed compositions, verified the three remaining PNGs byte-identical, and restored the original PNG byte-identically. No album writes; native-device testing remains pending.

### P52 | Fix a caption right from the finished poster
- Edit all captions on the currently viewed poster beside their actual photos. Apply only to that page, keeping every photo identity, story boundary, other page, and confirmed album receipt intact.
- Preflight before persisting; cancel, invalid text, failed geometry, and failed local storage leave the existing preview untouched. The modified page is rendered again and only its proof and save receipt are invalidated. If its previous version was saved to the album, warn that the old file remains there.
- 106 mini-program automated tests passed. Using nine documented CC0 photos and the actual Page flow with a desktop canvas adapter, both 9:16 and 3:4 produced three pages each: the two unchanged full-size PNGs were byte-identical before/after, a changed page rendered the new caption, only one proof was regenerated, and no album writes occurred. Native device verification remains pending.

### P51 | See the finished booklet before saving
- Generate a real, full-design proof sheet from rendered pages in one action. Small 360px-wide, ratio-correct JPEG snapshots show the photo layout, not just source thumbnails. Tap a page to inspect the full-size canvas.
- Process one canvas at a time; stop or retry missing previews without changing the draft, album status or original photos. Restore the page you were viewing, keep all snapshots temporary, and never save them to the phone album.
- 100 mini-program automated tests passed. Nine distinct [public CC0 source photos](docs/p48-demo-manifest.json) rendered via the actual Page flow with a desktop Canvas adapter: three pages per ratio, six genuine snapshots, restored original selection, zero album writes. Native WeChat-device rendering and snapshot API behavior remain to be validated.

### P50 | A year interpreted by its author, not by a template
- Optional guided memory prompts: first experience, unforgettable moment, joyful highlight, reward yourself, contrast/turning point, thank-you, ordinary day, exploring new places. Pick a cue, tell the real story in your own words, and choose whether to include a small measured story label. No guessed event, ranking, feeling, or year-long count.
- Cue choice survives a relaunch and can be changed or removed without changing the original quote, photo assets, order, caption, or selected visual theme. Labels are placed outside photos in their own measured region; continuations do not duplicate a label. The book review shows exact counts of tagged memories and identifies the labels page by page.
- 96 mini-program automated tests passed. Six real public CC0 compositions across 9:16 and 3:4 (12 canvases) confirm the selected labels, original photo ratios/order and text/photo non-overlap; the 12-photo dense example retains a minimum 166/153 px edge. The native device and app review are still pending. This is a development preview, not a released mini-program.

### P49 | A real nine-post dense album, with a readability floor
- Optional dense mode raises the per-page ceiling from 8 to 12; the normal mode is unchanged. Bounded adaptive rows and columns fit original aspect ratios and measured caption bands. Every page with more than eight photos must satisfy a 150 px minimum photo edge, otherwise fixed-count generation refuses rather than cropping or deleting.
- Automatic mode splits only the page that fails geometry, preserving other content and updating total page count; if the dense fallback would exceed a valid normal plan, use the normal plan and explain why. No fixed count is silently changed.
- 92 tests passed. With distinct CC0 photos/public captions: 108 photos actually fit nine 9:16 pages (minimum 150 px); 120 photos fit 11 vertical pages (minimum 155 px) rather than the prior 15. At 3:4 the same two collections required 12 and 15 pages respectively, with the latter reverting to normal. All 47 final canvases inspected; no lost/duplicated photos or distorted aspect. Not a promise that every 108-photo set fits nine, or that mobile performance is validated.

### P48 | Double the mini-program photo capacity, without squeezing out memories
- Up to 120 compressed local photos and 1–24 output pages (8 per page remains the safe capacity). The automatic planner uses no fewer than the mathematical minimum; nine remains a flagship option for up to 72 images. Explicit impossible counts are flagged, never silently reduced or padded. Local copy budget remains 100 MiB, and actual device limits may be lower.
- Show the minimum page count and stored size while importing; lazy load photo thumbnails, verify each imported file's digest and size before committing. Corrupt copies are discarded without changing valid earlier material.
- 86 automated tests passed, including 120-photo native-entry batch import/relaunch, count recovery and byte-limit/corruption protection. Real [120-image CC0 stress sample](docs/p48-demo-manifest.json): 12 illustrative groups with 120 captions, 15 pages in each ratio, 30 actual canvases, exact coverage and order. Smallest photo side 145 px (9:16) and 123 px (3:4); 3/4 pages flagged below 150 px. Device performance remains unverified.

### P47 | The user's story, the user's visual voice
- Each saved memory exposes the automatically recommended visual theme and an explicit six-theme choice. Override colors, title family and frame treatment without rewriting the memory, then return to the automatic recommendation whenever desired. Story text, captions, photo associations, ordering and other memories remain intact.
- Special layouts (four seasons, time line, travel route, contrasts) retain their semantic grammar; the review shows actual page grammar. Four-season title measurement now uses the actual serif font.
- 82 automated tests passed; six author-selected styles on the identical four CC0 photos in both ratios produced 12 distinct real canvases, unchanged photo order, aspect and quote. Style does not force a different geometry; real device remains pending.

### P46 | Save the whole booklet to the phone in one action
- Sequentially render and save all unsaved posters at the selected full-resolution ratio. Count only successful album callbacks, skip confirmed saves in the current generation, and allow stopping after the current in-flight operation.
- A missing image is flagged and other pages continue; a canvas export or album write failure pauses subsequent writes. Retry only unconfirmed pages. Single-page save remains available, and repeated confirmed page saves require an explicit choice.
- 79 automated tests (6 added) include a nine-page 3:4 full-resolution export, permission denial, failed writes, partial success, retry, and cancellation. Export progress is session-only, not a guarantee across relaunch or regenerating; native album device tests remain pending.

### P45 | Review the complete book and jump directly to any page
- A whole-book review shows photo coverage, unlinked fragments, page titles, source thumbnails, independent story blocks, and pages with tiny-image warnings or a render failure. Source thumbnails are labeled as materials, not the finished posters.
- Open any page directly instead of advancing through the entire book; distinguish planned geometry from successfully rendered pages. Failed decoding cannot export a stale canvas; revisit to retry. Reset review when returning to editing or regenerating.
- 73 automated tests passed. Two CC0 story layouts in both ratios (4 actual canvases) yielded exact agreement between planned minimum photo edge / coverage and real rendering; 9:16 140 px warning correctly surfaces for the dense month page. Device acceptance pending.

### P44 | Move photos between stories without recreating memories
- A dedicated batch-move workspace reuses the photo filters. Select photos across memories, choose an existing story or the unlinked fragments collection, review origin counts, and explicitly confirm. Append to the destination in selection order; no photo files, captions, focus flags, or story wording are altered.
- Refuse moves that leave a source memory without its last photo. Cancel, same-destination choices, and failed storage are non-destructive. Undo the latest move in the same session while its exact membership is still valid; later text and caption edits survive undo.
- 70 automated tests (6 added), including mocked native entry, mixed-source transfers, all photos preserved in preview, last-photo protection, cancellation, relaunch persistence, stale undo and failed-write rollback. Native device acceptance remains pending.

### P43 | Find and select photos without scrolling through the whole year
- Filter the photo library by unlinked, linked, selected, no caption, focus/star, or missing. Counts and original caption numbers stay consistent; selection survives changing filters and restarting the draft.
- Select only eligible visible photos at once, or deselect just the visible selection. Hidden selection is explicitly counted and retained. A photo already linked to another story cannot accidentally enter a new story, and incomplete selections are not silently discarded.
- A mocked native-entry 60-photo workflow selected the remaining 44 unlinked images in one action rather than 44 taps. All 60 survive planning in their original order without duplicate or changed story text. 64 tests passed; original rendering regressions passed, real-device UI pending.

### P42 | Replace a photo without rebuilding the story
- Replace a specific photo from the album in the mobile studio. The story and photo order, selected slot, and emphasis survive; explicitly choose to retain or clear the old caption. The new local copy is verified before switching.
- Restore the immediately preceding photo and caption even after relaunch; repair a missing local copy without relinking the story. Duplicate images, stale batch captions, invalid copies, and failed writes are safely rejected.
- 59 automated tests including the actual mocked mobile entry workflow, failure cases and undo restoration. Device testing remains pending; no album originals are deleted or uploaded.

### P41 | Give important people and group photos room together
- Mark any number of locally selected photos as focus images, individually or in a batch; remove the mark at any time. This is an author preference, not face recognition or a relationship claim.
- Compare safe layouts using the area of the entire focus set rather than a single hero. Keep photo aspect ratio, captions, reading order, original files, and an explicit star. Where a safe improvement is unavailable, retain the existing layout.
- Six mixed public CC0 photo sets in both aspect ratios (24 before/after canvases): seven of twelve paired cases enlarged the marked area by 13.8–141.8%, five retained the original layout. 50 automated tests passed; device acceptance remains pending. See [mini-program notes](miniprogram/README.md#p41-多张重点图一起放大).

### P40 | Repair story and photo order without starting over

已保存的回忆可点击序号直接移动到指定位置，并撤销上一次故事移动；回忆内已选图片以编号缩略图条显示，可直接调整位置。顺序会在本地草稿中保存，照片 ID、图注、星标、原话与未保存编辑不变。无需删除后重建错序的时间轴或路线。45 项测试通过，包括模拟微信 Page 入口修正乱序、再次打开草稿、生成预览以及存储失败不改原数据；真机交互仍待验。[小程序详情](miniprogram/README.md)。

### P39 | Route postcards from confirmed places

按本人保存顺序填写「地点｜城市名｜小故事」，2–4 个完整站点/最多八张照片自动编排成有站号、票根边缘和路线连线的旅行页。同一地点再次到访保留为独立站点。仅显示本人录入地点和回忆顺序，不读取地图/GPS、不猜城市或距离；标明为非地理比例路线示意。40 项测试及 6 张公开样片两种比例实渲通过，微信真机仍待验收。[小程序详情](miniprogram/README.md)。

### P38 | Author-confirmed monthly timeline

明确按顺序保存「1月｜…」「3月｜…」等本人确认的月份标题后，可把 2–4 个完整月份合为带真实阅读方向的时间轴/日历式故事页，最多八张照片；不猜年份、日期、空缺月份，不自动重排。图文独立、原比例、图注保留，密集时仍提示增加张数。38 项测试和 6 张公开样片两比例实渲通过，微信真机仍待验收。[小程序详情](miniprogram/README.md)。

### P37 | Aspect-aware photo composition

自适应列宽根据真实宽高比、图注空间与星标选择计算，在保留原版候选的基础上减少空白；四季区块可进一步独立调整比例。照片不裁切、不变形、不重排故事。36 项测试通过；公开测试素材同输入新旧实渲对比：9:16 四季案例照片面积占故事区域 39.5%→45.9%，3:4 八图案例占有效图片区 55.8%→63.4%、最短边 113→177px。仅为样例实测，不代表所有素材；真机待验收。[小程序详情](miniprogram/README.md)。

### P36 | From memories to the next chapter

新增选填的「下一章」：还想继续、想去尝试、允许放下、第一小步。记录的原话默认只存在本地草稿，主动开启才加入最后一张海报，不生成额外页面，不自动设定分数、目标或截止时间。34 项自动测试、两种比例的公开样片实渲均通过；真机仍待验证。另改善中文句末标点断行。[小程序](miniprogram/README.md)。

### P35 | Story grammar

本人按顺序保存「春｜…、夏｜…、秋｜…、冬｜…」时可合成四季画册，四块分别使用独立照片、标题、原话与颜色；「A面｜…、B面｜…」可形成专门的反差对照版式（横/纵自适应）。不推测日期、身份或反差关系。29 项自动测试及四张公开样照实渲通过；微信真机待验收。[小程序](miniprogram/README.md)。

### P34 | Story-led color and contrast

六种故事材料下的 19 套适配配色，使用本地离屏画布提取小尺寸色相统计（主图加权）选择，而非给整册机械换色。清晰的深浅标题块与框边亮色点睛，正文/标题/图注颜色组合通过 4.5:1 对比度测试；原照片、文案、几何不变。25 项自动测试通过，60 张 CC0 照片九图在两种比例实渲18张；微信真机仍待验证。[小程序 P34](miniprogram/README.md)。

### P33 | Photo-level storytelling

图注与照片 ID 绑定，支持单张编辑和按当前编号批量填入；相冲突的说明、越界编号或变化的照片顺序不会静默改写。渲染为每张照片预留独立图注带，故事之间自动比较上下与左右结构。21 项自动测试通过，60 张照片/60 条图注/12 段故事九图测试通过。参见[质量标准](docs/story-quality.md)及[小程序](miniprogram/README.md)。

### P32 | Nine-page story spreads

九张回忆礼物：允许相邻回忆在一页独立分区，保留标题、原话及原图对应关系；跨页只在首段展示原话。首张显示实际照片数、回忆数、成品数。生成前预检查全册，放不下提示增加页数而不截断；自动模式可安全增加张数。60 张混合比例模拟记录、12 段回忆和两种比例的九页全覆盖测试通过，另用 60 张不同 CC0 公开照片实渲并检查两种比例（18 张）；小程序入口流程亦有模拟测试。详见[开发预览](miniprogram/README.md)。

### P31 | Story-led mini-program composition

小程序根据照片实际比例、星标主图与照片可读尺寸比较横向、上下独立分区、等宽/不等宽双栏构图；六种故事主题绘制不同的边框和纸面细节。保留全部照片像素比例与用户原话，装饰不遮画面。11 项 Node 自动测试及两种比例公开样照 Canvas 渲染通过；不是微信真机验收。

### P30 | WeChat Mini Program development preview

新增原生微信小程序开发预览，与桌面版并行。支持本地照片分批导入、明确关联真实故事、草稿恢复、两种比例、自动分组与画布预览、逐张保存。仅为开发原型，微信开发者工具和真机验收及正式 AppID/平台审核仍待完成。[小程序开发与上线清单](miniprogram/README.md)。
