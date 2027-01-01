---
name: year-in-nine
description: 根据用户自己的照片、图片说明和时间线策划、排版并导出九张可独立发布的年度或阶段纪念海报。用于年度总结九宫格、旅行回忆、月度复盘、照片拼贴和个人年度报告；不用于发布朋友圈或生成虚构照片。
---

# Year in Nine · 把照片做成九张有故事的年报

## 目标

从一组真实照片及其说明中，提炼个人经历、情绪和有辨识度的主题，生成九张各自有清晰叙事、不同视觉风格、可直接保存的竖屏海报。九张是九个视角，不是同一模板换图。不擅自改变用户确认为事实的文字、照片或人物关系。

## 1. 先了解素材，再策划

- 读取用户提供的文件、相册导出、ZIP、时间/地点/说明列表；保留原件，只在副本上处理。只访问用户授权的素材。
- 建立素材清单：稳定编号、原路径及哈希、拍摄日期及来源、宽高/方向、内容类别、人物是否出现、用户备注、重要性、重复组、隐私标记。先核对 EXIF 方向、解码与可用性。
- 精确去重和近似去重分开：同照片不同尺寸/裁切/补传属于一个候选组；连拍但确实不同的照片可以分别保留。不要把相同地点或人物自动判为重复。
- 事实来源优先级：用户最新纠正 > 用户原备注 > 可信元数据 > 可从画面验证的内容。文件创建日期和上传时间不等于拍摄日。相冲突或不可确认的关键事件标记待核，不猜人物关系、地点或心情。用户可批量确认未知项。
- 问真正影响设计的少数问题：用途、年份/时间范围、9张各自的主题、重点照片、禁止使用的照片/文字、想要的视觉与叙事风格。若用户已给出则复用；不要重复问。没有说明时允许先给主题小样，不声称已了解完整人生。
- 输出选图表/缩略联系表，由用户可指定“主图”“保留”“不要”“可以裁剪”“只在此页使用”。不要求平均每个月固定张数。

## 2. 先给用户策划与文案审核，再渲染

- 用九页计划管理每页：主题、主标题、副标题、照片编号和每张或每组的文字、时间/主题顺序、构图草图、视觉风格、颜色与字体、图标元素。默认可先给一张代表样稿。
- 供用户选择的角度包括：12个月、四季、色彩、地点、人物/友情、反差与转折、初次体验、奖励自己、美食、年度最难忘、日常与成长、可证实的年度数字或用户上传的状态数据。九页不必固定，按素材重新组合；月度项目也不必硬套年度结构。
- 标题和图文具体、贴近日常；可以幽默、有梗、克制感慨或活泼。避免空洞鸡汤、模板金句、机械总结和没有事实依据的“人生解析”。模仿用户提供的表达习惯，不编造真实感。写出文案待审稿，待确认才大量输出；用户说“等我说完”立即暂停改图。
- 一旦用户确认某页文案，按原字句渲染。用户说“改完直接做”时，允许执行完成提交前的修改；明确未写完仍等待。用户只要求改局部则不换其它内容。整页通过后锁定文字与选图，后续有针对性地精修而非整套重来。

## 3. 有叙事的照片分配与排版

- 先做全局分配，再做各页构图：每个素材实体默认最多一个展示位置，除非用户另有要求。以用户最喜欢的合照/人物照片作为较大主图，景色、物件和局部照片辅衬。相册中的复合拼贴可能内部重复，单独核查此类情况。
- 时间线页按可证实的顺序；主题对比页允许跨时段并列，但不误标日期。优先覆盖全部合适素材，照片太多时在重要度和可读性之间取舍，列出未用素材；不把几百张都强塞成不可辨认的小格。
- 默认9:16（1080×1920 PNG），每张独立一页，适合手机全屏。输出时锁定顺序。可另选比例但不自动混合。
- 每页有自己的设计语言：手账、胶片、旅行邮票地图、季节画册、友情照片墙、趣味对比杂志、餐厅菜单/小票、游戏成长存档等。具体视觉规范见 [references/design-and-qa.md](references/design-and-qa.md)。
- 有照片主次、视线引导和错落感。边框、纸张、层叠阴影、手绘符号、颜文字、字体变化服务于主题；不要一律添加相同小贴纸或滥用装饰。照片应占主要画面空间，但文字和边缘留足安全距离。横图不切人、合照先保留完整人群；允许适当裁掉空白地面/天空以突出人物。照片中的脸不由生成工具重绘。
- 实际渲染应使用可复现的本地排版（例如 SVG/CSS 或 Pillow）及真实照片，非仅生成构图说明。若已经有项目渲染器，直接使用并验证。若无渲染器而可使用本地图像能力，按已确认计划生成图像；不声称不存在的 CLI 或工具已经实现。

## 4. 校验与交付

- 按图检查：标题/图注与原文一致，照片ID无跨页重复，时间/位置与确认信息一致，拼版无溢出/错误裁切/倒置，元素不会盖住脸或关键信息，字体简体/字形完整，颜色对比合理，手机上可读，照片不必要的空白已压缩。
- 隐私：识别证件、二维码、门牌、票据号码等。在可公开分享的副本中只针对关键信息实施不可辨识的强模糊/像素化或经用户认可的遮挡，不擅自修改原照。用户要求模糊而非贴纸，遵循；检查导出图不能辨认敏感信息。导出PNG清除原照片定位与设备元数据。此工具不会自动发布。
- 机械检查与人工视觉检查并行：文件可打开、尺寸/张数、渲染尺寸、图片和文字边界、敏感区域安全、选片清单与哈希；生成九图缩略预览，逐张放大检查文字/关键照片。不能自动判断人的审美，用户验收仍是最终依据。
- 保留最近确认的作品；每次精修单独输出，新版本编号明确，避免覆盖未备份成果。最终只把9张正式PNG汇集到一个清晰文件夹，另外保存必要的编辑计划/源码/质量记录，不将私人素材附加到公开仓库。
- 交付9张实际文件（01至09顺序）、可选一份简短朋友圈文案、未用素材与待核事项（如果有）。如复制到另一电脑，逐一核对文件哈希；不自动上传公共网站、发朋友圈或耗用付费服务。

## 示例触发

“我给你上传一年的照片及说明，帮我做一套朋友圈年度九宫格。想要丰富、好看，照片不要重复。”  
按本技能完成素材审计、主题计划、文案与样稿确认、逐张渲染和验收。

## 可选视觉标注交换（P3）
渲染器支持本地联系表及哈希绑定的画面分类。只有用户授权了解素材时才使用视觉能力；不能识别出人物关系、具体地点、日期或事实时留未知。若具备视觉能力，可基于本地联系表逐图输出 yin-visual-1 JSON（id/hash/labels/confidence），候选类别见 manifest.json。先让用户确认，使用 vision.py approve 或 Studio 照片审核窗口应用并重排。不得静默上传私人照片到第三方模型；未获得视觉标签时仅按已确认元数据和均衡布局。

## P4 story handoff for a human or authorized agent

Generate `story.py brief` and `story.py draft` locally. The brief contains supporting IDs, approved labels, explicit dates and captions. Ask before sharing it with any outside service. If an authorized language-capable agent is already helping, have it review the evidence and return **only a draft JSON** with the same format/basis and page numbers. Give it a voice preference (playful, plain, warm, or examples the user actually provided):
- Write specific, concise titles and subtitles inspired by the user's actual captions and values. Prefer lively contrasts, details, self-deprecating humor, or warm observations over generic inspirational lines. Do not fabricate friends, relationships, travel distances, emotions, firsts, achievements or dates. Do not treat the month with the most photos as the best month.
- Keep user-confirmed wording exactly when requested. Use year-wide counts only from brief totals; distinguish a count of photos from actual experiences. Avoid copying unrelated people's captions or protected lyrics.
- Cite supporting IDs on the same page. Missing evidence should remain unknown or use neutral phrasing. Use short titles, avoid mechanical sentence patterns, and preview at phone size.
- Import the draft into the story review window and check actual page renders. It does not replace the approved plan until the user confirms specific pages. No automatic publication.

## YING (Year in Nine Glimpses) / P5
Optional local CPU inference is available via local_vision.py after explicit setup_vision.py download. Keep the skill ID year-in-nine for compatibility. Generate classification suggestions locally, review or correct every uncertain label, and only approve after consent. Never send private inputs to outside APIs without specific permission. Do not interpret model score as certainty. For unlabelled/uncertain images, use neutral themes. See LOCAL.md.

## 当前本地工作流（P16）

可先运行 `python doctor.py` 检查是否具备 Pillow、实际简体中文字体及窗口显示；它不安装依赖、不联网。核心命令行不要求桌面显示。具体参数以仓库 LOCAL.md 为准。

- `python studio.py`：打开本地界面。按已确认内容导入、审核并计划；先保存当前页再精修。原图在本地，不能把未经授权的私照或项目元数据提交公共仓库。
- 真正的局部修改：`photo_edit.py` 换图/添加/移除/说明，`layout_choices.py` 版式对比，`style_editor.py` 相框/标题字体，`crop_editor.py` 显式选区裁剪与恢复，`type_editor.py` 六类文字角色，`pack_editor.py` 五种组合主题，`sticker_editor.py` 原创情境贴纸。先生成实际预览，再批准对应修改；用户明确委托可逆编辑时可直接按其授权执行并核验。不得把模板、模拟小样或计划称为真实最终海报。
- `nine.py export PROJECT --approved --changed`：仅对变化的页面重新渲染并验证；`--aspect 3:4`、`--aspect 4:5`、`--aspect 1:1`：独立生成实际重排，不拉伸、不自动裁切、不删图，保留已获批准的显式裁剪。若照片过密、文字溢出或贴纸无安全留白，提示而不是静默省略。
- 检验 qa.json 的图片尺寸、记录、重复、裁剪框、实际文字字体、贴纸位置、哈希及未用素材。组合主题只是外观默认层，个别文字/相框设置优先。注意桌面界面实机交互与引擎自动化测试是不同验收项目。

## P17–P19｜故事优先的工作流

YING 的目标是把真实生活的故事放进九张图片，不是通用拼图编辑器。先用 `discoveries.py report` 提取所选素材的有效月份、本人地点/事件、明确首次与奖励、相聚、实际原话和反差线索。让用户选择语气与优先回顾角度；不要从图像猜用户的情绪、最快乐月份、价值观或人物关系。查看证据ID、未知日期、事实边界，使用 `discoveries.py preview/apply` 真实预览并应用；任何已绑定发现的证据失效均需复查。可用 `narrative_layout.py preview/apply` 按本页的真实日期四季、地点、事件或已审核类别分区，保持全部照片与原说明，不重做其余八页。此功能不是自动识别实际地理轨迹，也不编造天气或故事。最后 `share_export.py` 可对已核验版本创建只含编号成品PNG/JPG及可选ZIP的本地分享副本，不包含原始资料或项目元数据。

## P20｜降低回忆输入负担

对同一活动/旅行的多张照片可使用 batch_notes.py 或 Studio 的批量补备注；一次填写共同的月份、地点、事件和标签，预览后明确应用。只记得月份就使用 date_month=YYYY-MM，不能造出具体日。默认只补空白，已有精确日期绝不被批量月份覆盖，标签追加，个人照片说明不被覆盖。按精确日期、仅月份、未知分别报告日期证据；四季分组和月份发现使用有效月份。尽量在保留原始选图的基础上完善事实，不以自动重排代替用户输入。

## P21｜九角度整册策划
先根据用户选择的价值重点和真实证据匹配不同回顾角度到现有九页；不足九个就保留原页，不臆造经历。使用 report_planner.py propose/preview/apply，呈现原文、拟改文案和支持照片，确认后仅修改选中的标题副标题，不移动照片。整体重新分配素材仍须独立预览和确认。

## P22｜证据驱动选片
可使用 story_replan.py propose/preview/apply，在用户选择参与重排的页面之间交换照片以增强故事关联。禁止移动封面、主图、锁页、优先照片和人工精修页，保持唯一覆盖、原说明、相框及每页容量。真实新旧渲染和标题对比后才应用，支持撤回。没有更优的证据匹配时停止，不捏造故事。

## P23｜故事决定设计
根据已确认故事或真实本页证据推荐不同视觉语言：旅行明信片、四季色卡、友情墙、人生存档、美食小票等。使用 story_style.py recommend/preview/apply，用户勾选页面，默认保留原文，分组只有真实依据且布局安全才启用。已有不同的组合风格不覆盖，原照片及其说明不丢失。支持真实新旧预览与撤回。

## P24｜制作向导
用 Studio 制作向导或 workbench.py 检查真实素材、故事依据、已确认风格和最新成品。缺备注可以跳过，不虚构进度；原文件缺失或依据变化明确提示。分享优先当前草稿对应的已核验成品，历史版本需明确选择，不自动发布。所有分析与核验本地完成。

## P25｜真实排版体检
用 Studio 制作向导的排版体检或 visual_qa.py，查看实际渲染的小图/主图/照片面积/字号/估算对比度/贴纸指标。提醒是可读性建议不是审美或隐私认证。仅在已存在布局选项确实改善具体提醒、未损害其他指标且不减少可见文字或照片时提出优化；确认后应用，可撤回。无安全改善就保留原版式。

## P26｜用户讲故事，自动自由成册
优先引导本人讲述大概时间线、最想记住的人和事、感受；语义与价值观不由程序代写。recap.py/Studio 自由成册支持年、季、月、旅行或任意主题，自选或自动张数（1–24），从本人确认或明确本人已有说明匹配，已知时间仅用于筛选，未匹配照样展示但不捏造事件。用户故事原话保留，按故事设计不同视觉语言。真实预览后才保存独立 recaps 版本，旧九图/原件不改，PNG 目录不含私人故事 JSON。

## P27｜由照片引出的短访谈
用 recap_interview.py/Studio 的照片访谈，依据真实日期、已填写地点和事件、已审核类别给出少量可跳过的开放问题。用户亲自写回答并明确关联所选照片（支持整组或分页选择），无日期也可形成真实故事。memories 字段中的本人明确关联优先，不自动重贴未勾选照片，不猜身份、感受或经历；可不关联只留原话。自定义故事和旧九图继续保留。


- For the local recap interview, keep the private working draft in the project. Resume incomplete answers and let the owner revise photo links without rewriting. Dates narrow candidates and never prove an event; unlinked quotes must be displayed as such, not as photo captions.


## P29｜让回忆照片成为主角
自由成册按已关联的本人原话选择视觉主题，不能让相册大标题或尚未关联的感受代替照片证据。优先关联照片作主图；其余照片完整保留。未关联时先看本人照片说明，再考虑明确视觉标签；主题相同可以保持连贯，不为轮换模板而偏离故事。检查成册记录的 design_basis、story_hero、真实图片面积与文字可读性。
