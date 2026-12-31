# Year in Nine · 年度九格

**把一年的照片，变成九种视角的人生报告。**  
Turn a year of photos into nine story-driven, shareable recap posters.

> **Status / 项目状态：** 这是首版公开的设计与 Agent Skill 仓库。Skill 文本已通过格式校验；独立自动排版引擎、界面及端到端测试尚在规划中。不要将项目蓝图误作已实现的一键生成器。

## 为什么做这个项目？

照片不仅仅是日期、地点和像素。同一年的生活可以有时间线、四季、颜色、人际关系、反差、兴趣、美食和成长这些不同的阅读方式。Year in Nine 的目标是让每张海报有自己的叙事和设计，而不是九个一模一样的拼图模板。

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

此时代理仍需要可用的照片读取和本地图片渲染工具；**目前仓库没有独立可执行的渲染命令，也不需要填 API key。**

## Roadmap / 开发路线

- [x] 核心策划、审稿与视觉设计规范
- [x] Skill 草稿与质量检查准则
- [ ] 本地图片导入、EXIF、素材索引和重复组检测
- [ ] 全局选图与可复现的九页渲染引擎
- [ ] 60 / 120 / 200+ 素材的测试及视觉回归
- [ ] 可视化编辑、锁定版式、按页重渲染
- [ ] 可选 AI 标签 / 文案插件
- [ ] 后续探索：月度报告、交互年度报告与动态视频

## Privacy / 隐私原则

- Local-first: keep your original photos and project metadata under your control.
- A user chooses what may appear in their report, including people, captions and privacy redactions.
- No private user photos, personal chat logs, real ID cards, API keys, private paths, or generated personal reports belong in this public repository.
- Public examples must be synthetic, original, or properly licensed. The project does not auto-post to social media.

**输出目标：** 9 张独立的 9:16 高清 PNG，默认 1080×1920，优先保护人物和重要照片，支持逐页审核与局部修改。

## English summary

Year in Nine is an early-stage, local-first open-source project and reusable Agent Skill for transforming personal photo collections into nine visually distinct recap posters. The workflow emphasizes user-approved facts and captions, thoughtful global photo selection, no unnecessary duplication, face-safe cropping, diverse layouts, editable plans, and export verification. The standalone renderer and editor are the next development milestones.

Contributions that improve the story planner, design systems, deterministic rendering, accessibility, localization, licensing, testing, and privacy are welcome.

## License

[MIT](LICENSE) for this repository's code and documentation. Fonts, icons, images, third-party tools and their outputs retain their own licensing terms; do not redistribute assets without appropriate permission.
