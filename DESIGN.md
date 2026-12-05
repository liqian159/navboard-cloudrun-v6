# Design System: NavBoard 策略净值看板

**Project:** NavBoard（前后端两页面：看板 + 后台管理）
**风格定位:** 专业金融终端（Professional Financial Terminal）
**Design Tokens 版本:** 1.0 — 2026-12-04

> 本文件是看板视觉语言的唯一事实来源。改造范围仅限视觉层（CSS + 装饰文案 + ECharts 配色），
> JS 逻辑、API 路由、数据结构一律不动。

---

## 1. Visual Theme & Atmosphere（视觉主题与氛围）

克制的专业金融终端风格。密度偏高（Density 7/10），变化偏低（Variance 3/10），动效极简（Motion 2/10）。
信息优先、装饰退位——像一台校准过的仪器：冷静、精确、可信赖。

- **氛围关键词：** 精准 / 沉静 / 高信噪比 / 机构级
- **不做：** 营销落地页的戏剧感、圆润玩具感、霓虹发光、大面积渐变
- **背景是「工作底」而非「展示台」：** 用低饱和冷灰画布承托白色内容面

---

## 2. Color Palette & Roles（调色板与角色）

### 中性基底（单一冷灰色系，无暖冷混杂）
- **Canvas Mist** (`#F4F6F9`) — 页面画布底，冷调浅灰
- **Pure Surface** (`#FFFFFF`) — 卡片、表格、面板主表面
- **Subtle Fill** (`#F8FAFC`) — 悬停态、表头、次级填充
- **Charcoal Ink** (`#1E293B`) — 主文字，Slate-800 深度，非纯黑
- **Muted Steel** (`#64748B`) — 次要文字、描述、标签
- **Faint Slate** (`#94A3B8`) — 弱化信息、脚注、占位
- **Hairline Border** (`#E2E8F0`) — 1px 结构线，卡片与表格边框

### 强调色（全局唯一 1 个，饱和度 < 80%）
- **Terminal Blue** (`#1E5AA8`) — 唯一强调色，用于激活态、主按钮、主数据线、聚焦环
  - Hover 加深：`#174785`
  - 淡底：`#EAF1FA`
  - 描边：`#BFd4EA`

### 语义色（金融涨跌，遵循中国惯例：涨红跌绿）
- **Gain Red** (`#C0392B`) — 上涨 / 正收益 / 正的年化（沉稳砖红，非荧光）
- **Gain Red Soft** (`#FBEBE9`) — 上涨态淡底
- **Loss Green** (`#0E9F6E`) — 下跌 / 负收益 / 最大回撤（沉稳翠绿）
- **Loss Green Soft** (`#E7F7F0`) — 下跌态淡底
- **Caution Amber** (`#B45309`) — 警告 / 中性提示（仅状态点用，非第三强调色）

> **关键修正：** 原代码的年度收益柱状图与年月热力图使用美股配色（涨绿跌红），
> 已按中国惯例翻转为涨红跌绿；看板 4 张指标卡的图标色（绿↗红↘紫S）已收敛为统一语义。

---

## 3. Typography Rules（字体规则）

- **Sans:** `Inter` 禁用（AI 味）。使用 `-apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei"` 系统栈——零外部依赖、离线可用、中文友好
- **Mono:** `ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace` — **所有数字、百分比、ID、日期、净值强制等宽**，这是金融终端的核心特征
- **字重层级：** 标题 700–750 / 数值 750–800 / 正文 500 / 标签 600
- **字距：** 标题 `letter-spacing: -0.02em`（收紧）；大数字 `-0.01em`；标签 `0.02em`（微放开）
- **字号克制：** 页面标题 28–32px，指标数字 24–27px，正文 13–14px，标签/脚注 12px
- **Serif：** 全面禁用（仪表盘场景）

---

## 4. Component Stylings（组件样式）

### Buttons（按钮）
- 高度 36–38px，圆角 10px，1px Hairline Border
- 主按钮：Terminal Blue 填充 + 白字，无外发光；按下态 `translateY(1px)` 触感反馈
- 次按钮：白底描边；危险按钮：Gain Red 文字 + 淡红底
- 激活态 Tab：Terminal Blue 填充，与按钮同一语言

### Cards / Containers（卡片与容器）
- 圆角 14–16px（比通用 AI 的 24px+ 收敛，更「仪器化」）
- 阴影极轻：`0 8px 24px rgba(15,23,42,0.04)`，仅用于主面板；指标卡用纯边框无阴影
- 边框 1px Hairline Border；悬停不改变阴影，只改边框颜色
- 数据密集区（表格）用分隔线而非卡片堆叠

### Inputs / Forms（输入与表单）
- 圆角 10px，1px Hairline Border，label 在上方 600 字重
- 聚焦环：`0 0 0 3px rgba(30,90,168,.12)` + 边框变 Terminal Blue
- 无浮动标签，无渐变底

### Data Display（数据展示）
- 指标数字：Mono + 750 字重 + Charcoal Ink；涨跌语义用 Gain Red / Loss Green
- 表格行悬停：Subtle Fill 淡底；ID 列 Mono + Faint Slate
- 状态点：7px 圆点，绿=正常、橙=警告、灰=停用

---

## 5. Layout Principles（布局原则）

- CSS Grid 优先，禁止 flexbox 百分比 calc 技巧
- 看板：`grid-template-columns: 300px 1fr`，侧栏 + 主区，gap 16px，padding 16px，`min-height: 100dvh`
- 后台：`grid-template-columns: 248px 1fr`，深色侧栏 + 浅色主区
- 指标区：4 列等宽网格；副面板 4 列细分
- 断点：< 980px 侧栏折叠为单列；< 640px 主区内边距收紧、图表高度降为 420px
- 无绝对定位内容堆叠；所有元素占独立空间

---

## 6. Charts（ECharts 配色规范）

- 主净值曲线：Terminal Blue `#1E5AA8`，面积 `rgba(30,90,168,.10)`，不显示数据点
- 回撤曲线：Loss Green `#0E9F6E`，面积 `rgba(14,159,110,.08)`
- 坐标轴线：`#E2E8F0` 虚线；轴标签：Muted Steel
- 年度收益柱：正=Gain Red，负=Loss Green（中国惯例）
- 年月热力图：Loss Green → 浅底 → Gain Red（负→正）
- 提示框：白底、Hairline Border、Mono 数字

---

## 7. Motion & Interaction（动效与交互）

- 过渡统一 `0.16s ease`，仅用于 hover / active，不做持续动画
- 禁止 perpetual micro-loop（金融终端不需要呼吸、闪烁、浮动）
- 无 `top/left/width/height` 动画；无 Neon glow；无自定义光标
- 图表 `smooth: true` 保留，作为数据平滑而非装饰动效

---

## 8. Anti-Patterns（明令禁止）

- 禁止 emoji（↗ ⓘ 📅 ☆ ⇩ 等装饰符号全部移除或替换为纯文字/几何）
- 禁止 `Inter` 字体、serif、纯黑 `#000000`
- 禁止霓虹发光、大标题渐变文字、紫蓝 AI 配色
- 禁止 3 列等宽营销卡片布局
- 禁止编造任何指标数据（当前 DEMO 数据为固定种子生成，已在 UI 标明数据源）
- 禁止暖冷灰混杂；全局只用一套冷灰
- 禁止「SYSTEM // 2024」这类伪设计排版
