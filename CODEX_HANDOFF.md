# Codex 开发交接 · Year in Nine

## 角色与目标

你是这个开源项目的开发者。创意是「上传自己的照片，解锁个人生活通关报告」，首个真实可交付的功能是，一批照片及可选说明 → 9 张具备真实故事、独立设计、有审美、有创意的移动端海报。不要只做拼图工具。项目可逐渐扩展到月度、旅行、毕业、交互网页和短视频，但第一版只做九图。

先完整阅读 skill/year-in-nine/SKILL.md 和 references/design-and-qa.md。不要提前发布网站、创建付费服务、安装系统级组件或向第三方上传私人照片。公开版本只允许通用代码、许可已核实的字体/图标和明确授权或原创合成的样例。私有用户素材、原始说明、标识符及生成的私人报告都留在本地忽略目录。不得将私人资料加入公开仓库；新增部署、对外发布或付费服务仍需授权。

## 架构建议（不是已有实现）

Skill 是策划、协作和审核的操作协议；开源 engine 是确定性执行层，二者解耦。禁止将整套多轮决策写成一个不可追溯的大模型提示。可先采用 Python CLI + Pillow/SVG（依赖和字体在项目内清晰声明），再加可选本地 Web 前端（此后可考虑 React）。内容分析与文案 AI 模块可替换、可关闭；没有 API Key 时仍可借手工标签和模板完成全部渲染。不要强绑付费 API。复杂技术选型先验证实际收益，网络查询只读必要的官方文档与许可。

```
year-in-nine/
  README.md                  # 用户可读的体验、安装和隐私说明（开发完成后）
  LICENSE                    # MIT（项目代码与文档）；依赖各自许可
  skill/year-in-nine/
    SKILL.md
    references/design-and-qa.md
  engine/
    ingest/                  # 解码、预览、EXIF、素材归档、去重
    classify/                # 可选视觉/文本标签，来源与置信度
    story/                   # 时间线、主题与文案计划
    allocation/              # 全局去重、照片权重与页面配额
    layout/                  # 响应式版式、裁剪、安全区域、风格库
    render/                  # PNG + 图层或可编辑描述
    qa/                      # 自动及人工复核支持
  assets/                    # 原创/许可明确的矢量和字体
  examples/                  # 公共合成测试素材，不得包含真实用户信息
  tests/                     # 测试样本、视觉快照、边界与回归
  .gitignore                 # 输入、缓存、项目输出、日志、密钥、原始 EXIF 等
```

先定义最少的项目数据格式，与 UI/CLI 解耦。
- assets.json：asset_id, sha256, duplicate_group, width, height, exif_orientation, captured_at, date_source, optional tags, user_caption, notes, priority, face_or_subject_boxes, privacy_regions, allowed_crop, user_excluded。所有私人路径/元数据存入本地项目，不进 Git。
- brief.json：用途、周期、希望主题、风格、文字风格、输出比例、照片复用上限、用户已确认/未知事实、禁止项、关键主图。
- board_plan.json：board_id/顺序、主题和设计系统、标题/副标题、已锁定文字引用、photo_id+crop/position/scale/rotation/z_order、标签、插画、视觉优先级、状态（draft/review/approved）。
- revisions.json：同页版本、父版本、修改请求、锁定项、确认日期、渲染哈希。任何已渲染输出不能替代工程源。
- qa.json：页数、尺寸、哈希、去重、图片/文字边界、裁切检查、隐私检查、未选素材及理由。自动指标与用户审美验收分离。

## 开发顺序和里程碑

### P0：可运行的最小闭环（本地优先）
1. 输入目录/ZIP和可选 csv/json 说明，稳定编号、修正 EXIF、提取日期（来源分离）、检查文件可读性、重复检测、生成联系表。不删除用户原件；ZIP 路径穿越和过大解压防护。
2. 导出可编辑的素材索引，允许用户改拍摄时间/说明/优先级/禁用项。
3. 九个可选主题的策划模板和可编辑板块计划；默认覆盖月份、季节/色彩、地理、友情、反差、奖励/食物和成长，但主体从用户照片中来。提供完整文案草稿供人工确认，所有文案保留修改后的原字句。
4. 全局分配和可复现排版，默认一张素材只上一次、保护主图、可变大小、混合横竖图。实现至少三种确实不同的构图机制后拓展到九套；不得用同一格子仅换背景色充数。
5. PNG输出9张、1080×1920、排序01–09，附预览联系表与QA。支持只改一张、重渲染指定页，其余不变。保护原图、隐私区域处理、清除导出元数据。

### P1：像真正可用的产品
- 统一数据读取后支持60、120、200+素材；不是硬分每月5张。以清晰度和用户主图需求定容量，无法同时满足时提示取舍，不做假完成。
- 加入生成式策划或视觉标签插件（可关闭/可选择本地），把事实来源、未知项和机密区域标出来；不把模型输出当作已确认的照片故事。
- 可视化逐图编辑：拖放换图、锁定素材、主图加大、修改裁切、文字审稿、选择字体/风格、重排、回退、局部生成。
- 增加风格库、节奏丰富的构图、真实主题图标、字体许可与字形检测、导出适合手机预览的 PNG。必要时输出可编辑 SVG 或布局 JSON，不强制多余格式。
- 可导入真实状态/行为/旅行记录，统计必须追溯数据，不编造。附“最”“第一次”“心情”“颜色”等可自选主题，展示可靠证据或用户主观确认。

### P2：后续另行确认
月度年报、交互式年度报告、地图动画、竖屏短视频和实况素材支持。视频必须是有节奏/镜头设计/主题转场的成片而非幻灯片；音频授权另行处理。公开部署、用户账户、云端同步等功能必须在有需求时才设计，不在 MVP 默认引入。

## 验收（每阶段交付实物）

- 模拟素材组：60（12月均衡）、120（月份不均衡，含重复/连拍）、200+（混合方向、多主题且存在未确认日期、敏感二维码或证件模拟图、同一人的合照与自拍）。测试照片须为合成或明确许可，别用真实私人照片做公开 fixture。
- 自动测试：导入无损，文件错误与边界处理；EXIF方向正确；重复组被约束；禁用/隐私规则；日期不明不被虚构；确认文案在渲染后无篡改；无越界；断言九张尺寸与顺序；哈希可复现；只修改第N页时其它页内容与哈希不变；输出目录无输入隐私内容。
- 视觉回归：同一输入不同主题不是同一种模板；逐张查看手机缩放预览和完整图；字体不同但都清晰，未出现方框字，颜文字有正确字形。主角照片更大、横图合照完整、标签不遮脸和食物、图标合理。
- 用户体验：一键生成只是快速路径；用户可审稿再生成、指定主体/照片、撤销、按页重做。给一个真正端到端跑通的演示，用合成数据输入，输出九张可打开图片，不只提交代码或 README。
- 质量分：技术正确与私密安全为硬门槛；内容贴合、创意、照片利用率、图层与视觉层次、字体设计、可编辑性按1–5评估，不声称机器评价替代人工审美。
- 遇环境问题，先诊断路径、实际文件、字体和依赖，自行处理可逆问题，验证复测。汇报真实结果、已测试的用例、尚未验证项，不能用伪进度。

### P6 batch review (2026-12-31)
`review_session.py` implements explicit per-photo decisions, suggested-category/status filtering, private checkpoint/recovery, asset-list binding and selected-image hash checks. `model_review.py` shows 8 thumbnails at a time with category correction and explicit approval; `review_ui.py` opens saved checkpoints. A checkpoint cannot be passed directly to `vision.py approve`. No model prompt, threshold, or routing algorithm changes. Preserve manually accepted facts and original photos.
QA: 15 regression tests, 200 licensed public-photo fixture (119 suggestions / 81 uncertain; 8 simulated explicit decisions and 200 images rendered with no omissions or duplicates). This does not report improved classification accuracy. Desktop interactive visual smoke test is pending where a working display is available; cloud was headless. Do not call the new UI fully desktop-tested until that check.

### P7 adaptive layout (2027-01-01)

New auto-generated dense pages opt into layout_revision=2. Candidate section layouts consider paired panels and full-width rows; photo area, smallest photo dimension and lead prominence guard the layout decision. Color cards use four or more sections; travel and friendship use the open paper treatment. Optional local title font profiles fall back to the normal installed CJK font. Existing plans without layout_revision retain their layout behavior. No classifier, allocation, crop, or privacy logic changed. Regression: 17 tests, including deterministic geometry across 8/12/22 photos and all styles. Replayed same 87 CC0 and 200 licensed internal fixtures: all unique, no omissions, 9/9 lead largest; average actual photo area 57.3→59.0% and 59.9→61.2%. Minimum photo sides decreased to 115 and 85 px respectively; note the tradeoff. Desktop interactive smoke test still pending. Further work: independent classification test and user-editable composition choices, then visual refinement.

### P8 composition comparison (2027-01-01)

`layout_choices.py` compares rendered alternatives on exactly the same selected photos and captions; supports current/auto/rows/paired/hero/gallery, hides exact visual duplicates and layouts that cannot satisfy safe geometry. Gallery permits a smaller lead. Apply recomputes the chosen layout, uses current asset/plan digest plus rendered pixel hash to reject stale or changed proposals, and snapshots the original plan. Changes target page only; manual notes, credits or authored sections are never discarded. Studio invokes the same functions in the worker thread, adds a modal preview and applies only the explicit selection. CLI compare/apply tested with the 87-photo CC0 fixture; after choosing hero for page 1 and re-rendering only that page, other 8 PNG hashes identical, all 87 distinct photos retained. 19 automatic tests passed; desktop visual smoke test still pending. No external services or model changes.

### P9 quick photo refinement (2027-01-01)

`photo_edit.py` previews and applies replace/add/remove/move/swap/caption locally, verifies whole-plan uniqueness and locks, recomposes only changed pages, keeps image IDs and metadata intact, snapshots/undo with current-plan digest binding. Import appends 1–50 files to the unused pool with exact and normalized duplicate checks; near-duplicate groups use the existing heuristic. Source originals and other pages stay untouched. New photos do not automatically join the report. `quick_edit_ui.py` uses the same validated functions and real image previews. `nine.render` supports multiple changed pages and auto-reuse of verified unchanged exports. 22 tests cover operations, incremental import, duplicate/locked/empty rejection, stale approval, undo, and partial render equivalence. Actual 87 CC0 fixture: pages 1/6 swap, seven unaffected export hashes identical, all 87 remain unique. UI interaction not yet visually desktop-tested. No external processing, no classifier changes. Scope remains a high-quality annual nine-image report, not video or website.

### P10 visual refinement (2027-01-01)

`visual_styles.py` supplies six original border treatments plus native, safe padding and photo-edge pixel preservation; both sparse editorial and dense album renderers use the same options. `style_editor.py` previews/apply page-wide or per-slot border and page title font; custom local TTF/OTF/TTC recorded with file digest, title rendered with actual font, no automatic download. `style_ui.py` selects both and uses verified preview. Photo swaps/moves carry the selected photo frame; replacements keep the outgoing frame. 24 tests pass, real 87 CC0 fixture cover change with custom ZCOOL KuaiLe and colored border: 8 other PNG hashes identical. Preview comparison shows actual Noto Serif/Sans CJK SC, ZCOOL KuaiLe and Ma Shan Zheng. Optional public font sources OFL-1.1 documented, not included in Git. No personal assets or network requirements. Desktop real interaction still pending. Next: larger design system and editable photo-text positions within nine-page workflow; no expansion to video/web/miniprogram.
