# YING | Year in Nine Glimpses - Local quick start (P6 preview)

Python 3.11+、Pillow 11–13。本机验证版本 3.12 / 13.0。Windows 默认微软雅黑，其他平台用环境变量 NINE_FONT、NINE_BOLD 指向有授权的中文字体。相同字体、解释器和 Pillow 版本下复现。所有路径相对于仓库根目录。

## 先看一遍演示

```
python demo.py private/demo
python nine.py import private/book private/demo/photos private/demo/notes.json
python nine.py plan private/book
python nine.py export private/book --approved
python -m unittest -v
```

demo.py 生成 60 张原创几何插画和虚构说明，按 MIT 许可。演示成品另用 titles.json 的九个标题依次替换计划的 title。只在确认内容后使用 --approved。

## 换自己的相册

1. import 第二个路径换成照片目录或 ZIP，可省略最后的说明文件。每次导入指定新项目。JPEG、PNG、WebP、BMP、TIFF 首帧，ZIP 直接流读，单成员 64 MiB、总计 2 GiB，最多 5000 项。目录只选支持的扩展名。预留磁盘空间给全尺寸 PNG 副本。原件保留。项目包含未遮挡联系表与照片，放在 private/ 下，不分享。
2. UTF-8 JSON 以相对文件名为键，如 {"海边/a.jpg":{"date":"2026-03-02","caption":"和同学去看海","priority":9,"page":6,"people":true,"redact":[[20,30,110,150]]}}。CSV 表头 file,date,caption,priority,page,people,exclude，布尔用 1 或 0。日期填 ISO，优先于 EXIF 原始拍摄日期。缺失为 null。查 errors.json、contact-*.jpg 和 assets.json，必要时直接改 date 和 date_source。近似组按缩小图色差筛选，相近纯色可能误并，裁过的副本可能漏掉，人工改 group 拆分或合并。保留 id 和 hash。exclude=true 禁用，page=0 自由分配，1–9 限页。priority 越大越优先。redact 用转正后像素 [左,上,右,下] 数组，框住完整敏感区并留余量，导出前压成单色。需人工查找号码、二维码并复核。
3. plan 生成 board_plan.json，重排前自动备份旧稿。至少 9 组，每页按素材量分配，不设 7 张上限；超过 7 张进入 edition 3 密集拼贴。优先重点和合照，第二、三页按日期排，同日事件需要复核先后。未分组时优先使用已确认日期、说明、标签、城市、事件与人物标记，缺少线索时按软均衡补位，按实际内容改主题与标题。lead 标记主图，主图说明初始放在 subtitle，其余用 slots 的 caption。长文需手工缩短。可改样式编号 0–8、色值、label 和 box [左,上,宽,高]，整图等比保留。改素材清单后重新 plan 或同步修改计划。审核每页特别是缺少说明的主题。
4. export 生成新版本，查看 preview.png 和 qa.json，逐页检查 png/。只改第 4 页计划用 python nine.py export private/book --approved 4。其它页须和上一版一致。失败的 .pending- 目录仅供排查。回退可复制版本中的两个 JSON 至项目根再导出。分享时只选 png/ 内的成品。

## 精修与核对

新版计划用 edition 2。生成时按原图比例比较分行、竖图旁叠两张横图等组合，优先保证主图面积，再比较照片覆盖率。复核 qa.json 中的 lead_is_largest、coverage 和 pixels。照片会完整缩放，极端长图或图片很少时请检查留白。换主图建议改 priority 并重新 plan，单独改 lead 不会移动图框。

heading_y 控制标题区起点，区高 252 px。credit 是可选署名。可加 note，如 `{"text":"窗外是银河","box":[50,1010,976,62]}`，请在空白区留出位置。封面可设四位 year 和 motif 为 orbit。餐单可选 pizza。色卡页可编辑每张照片的 swatch 色值。字形按本机可用字体绘制，项目不分发字体。旧计划仍可按原版式导出。

## 密集版 P0：edition 3

按相片宽高比搜索分区布局，避免大量照片挤进过小区域。超过 7 张的页面进入密集排版，仍然只使用原图，重排时检查照片/文本不重叠。sections 是可编辑的区块顺序与范围，slots 是每张照片的编号、文案、主图和权重。若手工修改分区，使用 album.arrange(page,assets) 重新计算框；审批后再导出。qa.json 告知素材利用率、各页图片面积、主图是否最大、裁切/遮挡检查与哈希。P1自动密集版尝试多种主图区块高度，优先保证清晰度、照片占比和主图突出；仍不保证每页均为全页最大，手工精修版不自动改变区块。

## P1 本地界面（开发版）

运行 python studio.py，选照片文件夹或ZIP、可选说明文件、新建项目目录。生成草稿后可逐页修改标题和副标题、选择主图、保存预览，确认后导出九张 PNG。已有项目可以重新打开。说明 JSON 支持 tags（字符串数组）、city、event，可用于辅助主题分配；日期缺失保留待确认，不推断地点或人物。未标注照片仍按软均衡分配。

HEIC/HEIF：可选 pillow-heif 支持 iPhone 静态照片；未装时会在 errors.json 中明确列出，转换 JPEG 后可重新导入。不提取 Live Photo 视频。plan_diagnostics.json 标明主题线索、明确锁页及缺日期情况，方便用户确认。

## P2 照片级审核（开发版）
在 Studio 打开项目后进入“照片级审核、分类和说明”。左侧搜索/筛选，中央预览与色彩、亮度、尺寸线索，右侧确认日期、地点、事件、说明、标签、人物、重要程度、指定页和排除。仅改说明会先验证本页真实排版，其余八页不变；重分配需再次确认，任何已导出的版本不覆盖。最近编辑可撤回，review-*.json 记录成对的资产与草稿快照。
像素线索不等于视觉识别：不宣称识别了人物、美食、地点或天气，不自动删除照片。全相册分析输出 photo_insights.json；新导入默认计算线索，旧项目在明确重分配时可采用分析结果。

## P3 可选视觉归类（开发版）
照片审核窗口可生成联系表和 manifest.json（图片ID、哈希、候选分类）；仅本地保存，未经用户授权不得上传外部服务。具有视觉能力的协作助手可逐图返回 yin-visual-1 JSON，每项 id、hash、labels（1–3个允许类别）、confidence（非校准分数，0–1）。先核验来源与图片哈希，用户确认后导入并重分配。低置信或 unknown 不参与主题评分。无日期时两张时间线页改为日常/活动等中性章节，等待日期补录。不会识别真实身份、关系、地点或确切人生事件。CLI 可运行 python vision.py --help。

## P4 本地故事审稿 / Local story review

Use the Studio story review button, or:
```bash
python story.py brief private/book private/book/story_brief.json
python story.py draft private/book private/book/story_draft.json --voice playful
python story.py approve private/book private/book/story_draft.json --page 1 --approved
python nine.py export private/book --approved
```

The brief contains personal text and evidence IDs; keep it private. Drafts use `format: yin-story-draft-1`, current `basis`, and `pages` with `page`, `title`, `subtitle`, `evidence_ids` (IDs on that page). A user or authorized agent can edit the draft JSON. Use `plain`, `playful`, or `warm` for local rules, not automatic AI copy. Only explicitly approve reviewed wording. If project data or plan changes, regenerate the draft. With `--page` omitted, approve every page included in that draft; use repeated `--page` to select several. Restore with `python story.py restore private/book STORY_SNAPSHOT_NAME` immediately after a story edit; later work is protected. No web requests or automatic sharing.

## P5 Optional real offline model / YING

Use a separate Python virtual environment, or your own isolated project environment. Do not install global packages merely to use the core poster engine.

```bash
python -m venv .venv
# Activate .venv using your operating system's usual command.
python -m pip install Pillow onnxruntime tokenizers
python setup_vision.py private/vision-model --download
python setup_vision.py private/vision-model
python studio.py
```

Model setup explicitly downloads about 213 MB of public files from the pinned source; no private images are sent. Tested with Windows CPU, Python 3.12, onnxruntime 1.32.0, tokenizers 0.23.3. If offline or absent, the existing P3/P4 manual-assisted workflow is unaffected.

In Studio open photo review and choose Local AI / offline image classification; choose the downloaded model directory. Review the suggested categories and approve selected labels. Unknown suggestions are skipped. The original draft and assets are backed up before reallocation; previously exported images are not replaced.

CLI:
```bash
python local_vision.py private/book private/vision-model private/book/auto_labels.json --threads 2 --batch 12
# Review and correct the JSON labels on your own computer before approval.
python vision.py approve private/book private/book/auto_labels.json
```

The first command generates suggestions only and never changes the existing plan. An uncalibrated sigmoid score and logit margin are not a probability of correctness. Use the default conservative margin, or inspect scores and manually correct uncertainty. The model detects broad visual subjects, not biography, identity, time, real locations, mood, or private information. Use `--refresh` only if you explicitly want suggestions for already reviewed photos. Existing approval is still required.

## P6 批量看图审核 / Batch review

1. 打开 Studio → 照片审核 → 离线识图。等待本地建议生成。
2. 默认显示待审核照片，每页 8 张。可筛选原始建议类别，或查看已确认、已跳过和全部照片。点击缩略图看大图。
3. 勾选看过的照片，再按“确认勾选项的建议”。对于错误或不确定的分类，在下方选 1–3 个类别，再按“将勾选项改成以上分类”；暂不判断就跳过标签，照片依旧参与报告。支持撤回勾选项审核。
4. 需要休息时选“保存审核进度”。下次进入“继续识图审核（已保存进度）”，选择这个 JSON 文件。不需要重新运行模型。此文件包含私人照片索引，请勿分享。
5. “应用已确认分类”仅应用已明确确认的照片。未确认、跳过的照片不改标签。确认后会重新安排九页，原草稿可撤回，已导出图片不覆盖。
6. 若期间修改了照片清单或旧版建议缺少清单校验信息，需重新识图；旧审核进度不能直接套到新清单。建议文件和审核进度不能互相替代：不要用 CLI approve 直接应用审核进度文件。

This version changes the review workflow, not the SigLIP classification thresholds or measured accuracy. No identity, relationships, age, or dates are inferred.

## P7 自适应构图

新密集计划写入 `layout_revision: 2` 和 `layout_recipe`（full-width 或 paired-panels）。自动选择横向与并排分区；不是强制四宫格，色卡页在合适时会使用四分区。保持 slots 的逻辑顺序、主图与完整原始比例。用户手工布局可关闭 auto_sections，使用 album.arrange 重排区内照片。旧计划无须迁移，若主动重新 plan 则先保留旧稿；已导出历史版本不覆盖。

可选本地字体路径环境变量 NINE_SERIF、NINE_HAND、NINE_DISPLAY（不提供则尝试系统字体，最后回退 NINE_FONT/NINE_BOLD）。字体由用户自行提供，不下载、不打包。所有标题仍经过字形与边界检查。

## P8 本页版式选择

Studio：先保存本页文案与主图，再点“对比本页版式”，可直接看到不同布局的真实效果和照片占比、主图大小。取消不修改项目。选择才保存本页的布局；旧稿保存在 draft-*.json，可以参照旧版回退方法恢复。候选不一定全部可用：重复构图与不安全的候选自动隐藏；手工注释或分区不被自动改写。均衡相册允许非主图面积更大。

CLI（项目示例）：

```bash
python layout_choices.py compare private/book 1 private/book/layout-preview-01
# 查看目录内的 PNG 和 choices.json，选择实际出现的模式
python layout_choices.py apply private/book private/book/layout-preview-01/choices.json hero --approved
python nine.py export private/book --approved 1
```

比较输出目录必须不存在。当前模式为 current、auto、rows、paired、hero、gallery；通过实际输出清单选择，不假定所有模式都可用。apply 验证草稿、素材清单及所选渲染结果没有变化。如果换过文案、素材或字体，重新对比。选择后只更改目标页；已经生成的九图不被覆盖。若项目没有任何旧成品，先导出完整九图。对比文件和预览含私人照片信息，保持本地。

## P9 照片局部精修

Studio：“换图 / 加图 / 移出 / 换页”→选择操作与照片→预览→确认应用。“导入新照片到素材池”每次可追加 1–50 张本地文件，不修改现有九页。原始或归一化内容相同的照片跳过，近似重复仍按组约束。素材池不代表已采用的照片。

支持的操作：replace（用未使用照片替换）、add（素材池加入目标页）、remove（移出但保留原图）、move（移至另一页）、swap（交换两张已用照片）、caption（修改这一页的照片说明）。源照片的日期/分类/说明不会被原地修改；页标题与副标题也不会自动编写，请确认语义匹配。时间线保持日期顺序。含手工注释或分区的页面不会自动重排；若原选版式无法容纳，先换成智能推荐版式。撤回最近精修，仅在没有其它草稿或素材修改时可用，历史导出始终保留。

CLI 例子：

```bash
python photo_edit.py import private/book new-photo.jpg another.png
# 将下面的 JSON 存为 operation.json，编号来自项目 assets.json：
# {"action":"swap","photo":"0001","other":"0020"}
python photo_edit.py preview private/book operation.json private/book/edit-preview
python photo_edit.py apply private/book private/book/edit-preview/edit.json --approved
python nine.py export private/book --approved --changed
python photo_edit.py undo private/book
```

其他操作示例：{"action":"add","photo":"0061","page":2}；{"action":"replace","photo":"0001","other":"0061"}；{"action":"move","photo":"0001","page":3}；{"action":"remove","photo":"0001"}；{"action":"caption","photo":"0001","caption":"新说明"}。编号和目标页必须符合实际草稿。对比导出目录必须是新目录。显式增量导出可写 --approved 1 6；如果其他页也有变动则拒绝复用，请改用 --changed。素材池出现新的未分配照片后，尚未影响海报；旧 QA 是历史版本，待下一次实际导出刷新。不要公开项目私有素材、草稿和精修记录。

## P10 相框与字体

Studio 选择“相框 / 字体”。可以给当前单张照片或本页所有照片换相框，单张可恢复“沿用本页相框”；整页选择会清除逐图的相框覆盖。相框在安全边距内绘制，原图按比例完整保留；厚边框会略减少真实照片占比，可先预览确认。标题字体独立于相框，支持默认、黑体、宋体、手写/楷体配置、展示字体配置或本地 TTF/OTF/TTC 文件。自定义字体不安装到系统，不会上传；文件路径及 SHA-256 留在私人计划，文件移动或修改需重新选择。其它标题和说明内容不会变化，缺少字形时提示。

可自行选择开源字体（本仓不分发字体文件）：
- [站酷快乐体](https://github.com/googlefonts/zcool-kuaile)，SIL OFL 1.1，适合轻松活泼的标题。
- [马善政毛笔体](https://github.com/googlefonts/mashanzheng)，SIL OFL 1.1，标题字形使用前请核对。
- [霞鹜文楷](https://github.com/lxgw/LxgwWenKai)，SIL OFL 1.1，较自然的中文楷书风格。

可选字体各自许可独立；尊重授权，不把商业字体打包进项目。CLI 用法：

```bash
# op.json 示例：{"page":1,"frame":"stamp","font":"serif"}
python style_editor.py preview private/book op.json private/book/style-preview-01
python style_editor.py apply private/book private/book/style-preview-01/style.json --approved
python nine.py export private/book --approved --changed
```

frame: native/white/stamp/film/color/tape/fine；font: default/sans/serif/hand/display/custom。自定义字体例：{"page":1,"font":"custom","font_file":"C:/Fonts/my-font.ttf"}。逐图相框例：{"page":1,"photo":"0003","frame":"film"}；inherit 恢复本页风格。预览输出必须新目录，含私有内容，不发布。

## P11 | 多比例独立导出

先保存当前页文案、主图及各项精修。在 Studio 点击“其他比例” → 选择 3:4 / 4:5 / 1:1 → 预览当前页 → 确认独立导出整套。预览后如果计划或素材发生变化，需重新预览。CLI:

```bash
python nine.py export private/book --approved --aspect 3:4
python nine.py export private/book --approved --aspect 4:5
python nine.py export private/book --approved --aspect 1:1
```

成品路径：`private/book/ratios/3x4/v0001/png/`（另有 `4x5`、`1x1`），原 `vXXXX` 9:16版本不变。每个独立版本包含原始计划和素材清单快照、实际重排 `ratio_layout.json`、九张PNG、预览拼图及 `qa.json`。只分享PNG；其余可能含个人信息。重排保留照片分配、源顺序、主图、说明、相框、标题字体及手工分组文字，允许分组位置变化；统一使用新比例的紧凑标题区，不保证还原旧版手工几何。保留源比例，不进行自动裁切。无法满足安全尺寸或文字约束时报告页码并停止整次发布；已生成历史不覆盖。预览只检查当前页，全套导出再验证其余八页。

由 87 张公开 CC0 照片实际验证三个比例；200 张公开测试照片验证 3:4。所有照片保持唯一且完整。极密的方形页面仍可能使小图变小；必要时选更高比例。未实现特殊字形/自选局部裁剪、自由拖拽；桌面 GUI 交互尚待实机验收。

## P12 | 精修照片：只裁用户选中的范围

1. 在 Studio 保存本页文案与主图；点击“照片裁剪 / 恢复整图”。
2. 选择照片，在完整预览上拖出保留矩形，注意人物、关键动作与背景内容。
3. “预览本页效果”会重新计算照片布局；“确认应用”才保存。含手工分区的页保留分区文字和边界，内部适配照片。
4. 若反悔，选择同一照片 → “恢复整图” → 预览并确认。原始文件及之前导出均未改动。局部裁剪不会自动遮挡人物或删除照片。

CLI 使用 upright source 像素坐标（左、上、右、下，右下不包含）：
```json
{"page":1,"photo":"0001","box":[120,80,1800,2400]}
```
完整恢复时 `"box":null`。将上述操作存入私有 `operation.json`：
```bash
python crop_editor.py preview private/book operation.json private/crop-preview
python crop_editor.py apply private/book private/crop-preview/crop.json --approved
python nine.py export private/book --approved --changed
```

选区绑定素材记录中的 `crop_box`，而非相纸位置。改页、重排、素材重新分配时仍使用已批准选区；同一源图的哈希及尺寸记录保持原样，实际导出 QA 标记原图全尺寸及 `crop_box`。原有隐私遮盖在裁剪前处理，防止坐标错位；全图选择器显示同样已经遮盖过的原图。未使用“恢复整图”不会丢弃已选范围。P11 的“不裁切”指不为变换比例自动裁切，P12 用户显式选择的裁剪会在所有比例沿用。保存前用项目完整快照和实际渲染哈希做复核，历史 `review-*.json` 保留可恢复的原计划及素材记录。只分享PNG成品而非含原图信息的项目文件。

自动化测试覆盖像素边界、原有隐私区域、无损恢复、过期预览、重排继承与多比例；87张公开样本局部裁剪后其余八张PNG字节一致。桌面 GUI 交互尚待实机验证。

## P13 | 文字设计

保存当前页的文案和主图，打开“文字设计”。根据本页实际出现的文字选择角色（主标题、副标题、照片批注、英文标签/年份、分区小标题或注释），配置：

- 字体：原版、黑体、宋体、手写/楷体、展示字体或本地字体文件。实际可用字体取决于电脑配置，预览会报告实际字体，不把回退字体冒充手写体。
- 颜色：原版色，或自选 #RRGGBB。实际预览中对比度偏低时提示，需再次确认。
- 字号：原版的80–135%，在已有安全区自动适配；部分过长文字会缩小，无法安全显示则拒绝预览。
- 对齐：现有安全文字区内的左／中／右对齐，并非自由拖动；避免照片与文字互相遮挡。手工布局和照片不被重排。
- 每次保存一个角色，按“预览恢复该角色原版”即可撤销该角色的覆盖，不改其它角色。P10的标题字体仍作为原版样式的基础。

CLI:
```json
{"page":1,"role":"title","spec":{"font":"serif","color":"#7B2528","size_pct":110,"align":"center"}}
```
保存操作到私有 operation.json：
```bash
python type_editor.py preview private/book operation.json private/type-preview
python type_editor.py apply private/book private/type-preview/type.json --approved
python nine.py export private/book --approved --changed
```
角色名：title, subtitle, caption, label, section, note。spec 为 null 恢复原版；font=custom 时提供 font_file。批准后保存私有 text_styles 及字体 SHA；字体文件不打包、安装或上传。可从字体原始项目自行下载开源字体，例如 [站酷快乐体](https://github.com/google/fonts/tree/main/ofl/zcoolkuaile) 和 [马善政毛笔体](https://github.com/google/fonts/tree/main/ofl/mashanzheng)（按相应许可使用）。

P13 的实际渲染报告包含已自定义角色的实际字体、颜色、对齐和字号；对比度是采样近似，不是完整无障碍认证。87 张 CC0 素材实测三种实际字体混搭、3:4继承；原版九张 PNG 与 P12 完全一致，局部修改后其它八张字节一致。桌面 GUI 实机点击尚待验收。

## P14｜组合风格

保存本页内容后，Studio “组合风格”可对比当前与五个主题的真实效果：奶油手账、复古胶片、邮票旅行、撞色杂志、极简画册。组合风格改变底纸、默认配色、默认字体角色及相框；已明确指定单张或整页相框、字体、颜色等设置优先保留。选“原版风格”仅移除主题层，不清空已有精修。不会修改照片、文案和构图框。若既有自选文字颜色在另一个背景上对比度太低，对应方案会提示不可用；可先恢复主题默认字色。主题默认角色可通过 P13 继续精修。

```bash
python pack_editor.py compare private/book 1 private/pack-preview
python pack_editor.py apply private/book private/pack-preview/packs.json airmail --approved
```
选项：scrapbook, cinema, airmail, pop, minimal, native, current。

## P15｜情境贴纸

Studio “情境贴纸”选择11种原创图标（爱心、星芒、纸飞机、定位针、车票、学士帽、相机、咖啡杯、小花、叶子、音符），选择大致位置与大小。实际位置由留白搜索决定，优先避让相纸/图片、批注和标题区。每页最多6枚，支持预览添加/移除/清空；不会盖住照片。如果受限，自动缩小到36px并显示实际尺寸及提示；仍放不下时拒绝本次输出。其他比例会重新选位置，过密时安全退出，而不是自动丢弃贴纸。CLI 操作 JSON：
```json
{"page":4,"action":"add","sticker":{"kind":"plane","anchor":"ul","size":72}}
```
位置：auto, ul, ur, ml, mr, ll, lr。移除：action=remove，index 为从0开始的已用贴纸索引；清空：action=clear。
```bash
python sticker_editor.py preview private/book operation.json private/sticker-preview
python sticker_editor.py apply private/book private/sticker-preview/sticker.json --approved
```
导出 QA 记录每枚实际位置与尺寸；透明贴纸为项目原生绘制，无网络资源。

## P16｜首次运行排查

使用 Python 3.11 或更高版本。建议在项目目录使用独立虚拟环境，Windows PowerShell:
```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python doctor.py
.\.venv\Scripts\python studio.py
```
macOS / Linux:
```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python doctor.py
.venv/bin/python studio.py
```
doctor 只检查环境，不安装依赖。若没有桌面显示环境，可直接使用本文开头 CLI 演示；`doctor.py --json` 提供机器可读诊断。字体优先保持微软雅黑的既定 Windows 行为，其它平台检测 Noto CJK SC / PingFang SC 等本机简体中文字体。找不到字体时说明如何设置 NINE_FONT/NINE_BOLD；不会自动下载。显式设置的路径仍优先。无环境变量的 Linux 实测成功选择 Noto Sans CJK SC 正常/粗体，并完整导出60张原创演示素材的九张海报；本次云端没有窗口显示、HEIC或离线识图运行时，CLI 不依赖这些可选能力。

## P17｜安全分享成品

Studio 中点“分享九图”，选择已导出的任意比例/版本 → 核验并预览 → PNG（原字节无损）或 JPG（quality 93，保留尺寸）、可选 ZIP → 生成本地分享副本。不会读取或复制项目备注、原始照片、计划、EXIF；不会上传/发布。若任意一张与原导出 QA 哈希不符、格式/尺寸错误、有额外 PNG 元数据或缺失，整次分享停止。每次独立成品路径为 `share/<比例>/<原版本>/vXXXX/images/`，ZIP（可选）只含九个编号文件。

```bash
python share_export.py private/book v0001 --format jpg --zip --approved
python share_export.py private/book ratios/3x4/v0001 --format png --approved
```

## P18｜年度发现：让资料讲故事

在 Studio 打开“年度发现”，选择语气（轻松有梗/温柔有共鸣/清爽纪实）、回顾优先角度（平衡/珍惜人与关系/探索世界/成长与新体验/好好过日子）、北/南半球月份季节。优先角度只调整发现排序，不替用户判断价值观。每个发现显示推荐标题、副标题、建议页、支持照片ID、完整证据和边界。应用前检查实际整页预览，确认后其它页不改。依据包含当前9页已选的唯一素材、有证据的地点和事件、本人说明及已审核类别。

- 年度档案是已选照片数；日期未知不强称单一年度。
- 四季按气象季节月份约定，城市/事件取用户明确填写，未记录不等于未经历；相同名称去重不等于实际旅行数。
- 初次体验、自我奖励、友情/相聚只从本人明确标签、事件或说明中提取；照片类别不能识别真实人物关系。
- “同一个月，两种打开方式”要求两个不同照片均有有效日期、真实照片说明和相异已审核类别；不编造反差。
- 颜色是照片像素色彩，不是情绪。原话优先，不注入无依据的生命总结。
- 已应用的发现绑定来源证据。修改相册后重新核实原发现，如事实不变可继续导出；证据不再支持时需刷新发现或通过手动改写文案解除绑定。旧输出不覆盖。

```bash
python discoveries.py report private/book private/discoveries.json --voice playful --focus explore --hemisphere north
python discoveries.py preview private/book CARD_ID private/insight-preview --voice playful --focus explore --hemisphere north
python discoveries.py apply private/book private/insight-preview/discovery.json --approved
```
CARD_ID 从实际报告 JSON 读取。仅输出本地，不将用户个人故事上传到外部服务。

## P19｜有内容依据的单页叙事分组

“本页叙事分组” → 四季手账、地点记忆、事件片段或生活的不同面（已审核类别）。按本页有效日期/用户地点/事件/已审核类别分组，保留全部照片和原说明，分区标题、代表事件来自证据；不擅自移动其它页。若无有效区分证据、超过8组、原来存在手工备注/分区或没有安全布局，则清楚提示，不删原内容。可选采用建议标题和副标题，或保留自己的文案。四季优先尝试适合素材的四宫格，分区色调有差异；南北半球依据用户选择。已有分组可以重新生成或恢复普通构图。导出前校验分组的相关日期、地点或事件依据是否变化；多比例时保留分组和文字。

```json
{"page":5,"mode":"seasons","hemisphere":"north","headline":true}
```
mode 可选 seasons/places/events/contrast/ungroup。CLI：
```bash
python narrative_layout.py preview private/book operation.json private/story-layout-preview
python narrative_layout.py apply private/book private/story-layout-preview/narrative.json --approved
```

本轮测试：87张公开CC0照片，其中12条明确为**虚构的功能测试日期/事件备注**，按四季各3张分组并实际渲染；75张未知日期不被编造。仅第5页变化，另八页PNG字节一致，3:4保持12张照片及四季文字。真实个人项目不可添加虚构日期或虚构经历。

## P20｜批量补记与日期精度

Studio “批量补备注”：选择当前页/全部已选照片/全部可用素材，按住 Shift 或 Ctrl 多选，或全选；查看前6张选中照片的预览，然后填写共同月份（YYYY-MM）、地点、事件、标签，按预览清单确认。默认只补空白；明确勾选可覆盖已有**月份、地点、事件**，但不会改写已有精确日期。标签追加去重，个人照片说明保持不变。精确日期与批量月份冲突时保留原始日期并显示冲突数。不会改变九页分配，新的发现可立即读取已确认事实；若希望按新元数据重新分配照片，另用已存在的明确重排流程。

JSON 原始说明/私有素材也支持 `date_month: "2026-07"`。这只是月份，不是7月1日；不会写入精确 `date`。季度/四季/月份依赖有效月份，精确日期、仅知月份、未知日期分别计数。未知不判断季节。CLI:
```json
{"ids":["0001","0002","0003"],"changes":{"date_month":"2026-07","city":"厦门","event":"毕业旅行","tags":"朋友,旅行"},"replace":false}
```
使用自己的确认事实替换示例，再执行：
```bash
python batch_notes.py preview private/book operation.json private/batch-preview.json
python batch_notes.py apply private/book private/batch-preview.json --approved
```
本地保留恢复快照，不上传项目元数据。若之前应用的报告发现或叙事分组与后补证据冲突，重新查看并生成对应页，不强行展示已过时的结论。87张公开样本以12条明确虚构的月份备注测试：12张仅月份、0张精确日期、75张未知，四季各3张且实际渲染；不将测试备注作为真实经历。

## P21｜九角度整册策划

在年度发现中选语气、回顾重点与南北半球，点“九角度整册策划”。查看当前与建议文案、实际本页支持数量及证据说明。没有支持的页面显示“保留原页”；勾选后真实预览，确认应用。只更改勾选页的文案，原照片配置保持原样；手动改过的页也不会自动覆盖。CLI：`python report_planner.py PROJECT --focus friends` 可输出本地建议 JSON（含个人信息，不直接发布）。

## P22｜按故事重新选片

年度发现中设置回顾重点，再打开按故事重新选片。先勾选至少两页（默认不选），生成新旧比较。已有手工分区、已应用故事、独立页注释、贴纸或自选版式的页以及封面自动保护。主图、锁页与优先照片留在原页。每次交换不改变两页照片数量；所有说明和既有相框随图移动。页标题、副标题也会出现在对比中，确认才保存；可在主页撤回最近照片精修恢复原草稿。CLI `python story_replan.py PROJECT 2 3 4 5 6 7 8 9 --focus explore` 只提供本地建议，实际应用应由预览/确认流程完成。

## P23｜故事决定风格

在年度发现中选择“让故事决定风格”。优先使用已确认的故事，未确认的只显示有证据的建议；勾选页面后预览，可选真实故事分组与建议标题（默认保留原文）。自动检查主图、照片占比、文字对比、照片/说明完整性与旧故事依据；无法安全分组时保留布局，仅换已验证的风格。已有不同风格的页面不覆盖。九套组合风格也可在单页风格对比中手动选择。CLI `python story_style.py PROJECT --focus explore` 只在本地列建议。应用后可撤回最近照片精修。

## P24｜制作向导与实际成品状态

新建项目后会打开制作向导，已有项目可点“制作向导 · 查看下一步”。一处查看素材覆盖、日期与备注、故事及风格、四种比例最新导出状态。查验结果区分“当前草稿”“历史草稿”“无法核对”“成品未通过完整性核验”。缺失日期与未知分类不会编造或阻止普通相册，缺失原文件和失效故事依据明确提示。可直接进入照片审核、补备注、年度发现、导出和分享；每一步仍保留用户确认。CLI `python workbench.py PROJECT` 仅在本地检查。默认校验实际导出图片。选择旧成品分享需再次确认。

## P25｜实际渲染体检与安全优化

制作向导 → 排版体检；真实生成当前九页预览。短边低于120px（约360px宽手机上的40px）、低于80px、主图未最大、照片占比低于45%、实际字号低于28px、估算文字对比度及贴纸缩小均按情况提醒。不是强制美学标准或无障碍认证。单页如有提示可预览安全构图优化；保留所有照片、说明、可见文字及相框，主图与其它质量指标不得明显退步。没有合适的候选就保留原样，并可跳转到文字设计或照片编辑。确认后可撤回最近照片精修。CLI `python visual_qa.py PROJECT` 或 `--preview-page 1` 只进行真实本地检查，不改草稿。

## P26｜自由成册：用户讲故事，YING 做设计

Studio 选择照片来源和新项目目录，点“讲故事 · 自由成册”；已有九图也可从制作向导打开。范围不限年度，支持季度、月度、旅行、任意主题，自动或显式 1–24 张（不能超过独立照片数）。填写自己的大概时间线、最想记住的事和感受，可自然叙述，无需逐张标注。日期仅用于筛选候选，关联须有本人指定或相符的已有说明，未匹配不猜；所有已选独立照片仍展示。可预览每张，原话过长或字体缺字仅调整展示并提示，完整原文保留；小图提醒可增页。确认写入独立 `recaps/v0001/png`，私人 `private_story.json` 与核验记录在成品图片目录外；旧九图、原照片与遮挡/裁剪不改。CLI `python recap.py PROJECT story.json` 预览检查；`--approved` 保存新版本。

## P27｜照片带出来的访谈

自由成册中的“跟着照片聊几句（推荐）”是可跳过的短访谈，从实际日期、已填写的地点/事件、已审核画面类别和其他素材挑选提示照片，不猜感受或人物关系。写下自己的话，然后按需勾选相关缩略图、明确关联整组、或在全部照片分页选择；不选也会保留原话。本人指定关联优先，互相独立的回忆不会混为一组；同一照片在一个作品中只关联一段回忆且只出现一次。用“我的回答”查看修改移除，生成预览后再保存。日期范围变化导致关联照片不再入选会提示；原话完整保留。


P28：未完成访谈、字段和已确认答案会自动写入当前项目的私人 `.ying-recap-draft.json`（不会改变原有照片、九图和正式作品）。重新打开自由成册恢复草稿，“我的回答”可以只换关联照片而不用重新写文案。不关联系列保留原话、明确标注未关联照片；选择器也可以明确取消全部关联。


## P29｜让真正的回忆成为主角

自由成册优先用用户已关联的回忆内容决定视觉主题，并以关联照片作为主图。没有关联时，优先已有照片说明，再参考可信视觉标签；未关联的原话不替照片决定主题。同一主题跨页可保持连续视觉语言，而不是为了不同而强行轮换。主题来源和主图编号写入本地成册核验记录，不上传任何照片。
