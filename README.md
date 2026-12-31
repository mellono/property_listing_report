# 房源简报 · Property Listing Brief（Meta Muse 技能包）

给一个加拿大房产**地址**、**房源链接**或 **MLS® 编号** → Muse 到 **HouseSigma** 与 **Realtor.ca**（来源可扩展）检索同一套房源 → 合并成一份**以房源为主体**的中英双语 HTML 简报 → 有邮箱且经确认后作为附件发邮件（没邮箱就只交付报告）。

本包采用 **Meta Muse 个人助手原生技能格式**：一个技能一个文件夹，`skill.yaml` 放元数据，`SKILL.md` 放指令正文（无 frontmatter），其余文件随文件夹一起被读取。

## 包里有什么

```
property_listing_report/                  # 这是 Muse 识别的技能文件夹名（小写字母 + 下划线）
├── skill.yaml                            # Muse 读取的元数据：name / title / description / category / include_in_prompt
├── SKILL.md                              # 指令正文（无 frontmatter），Muse 命中后按它执行
├── config.json                           # 运行配置：来源数组、CAD、默认语言、收件邮箱（可留空）
└── assets/
    ├── report-template.html              # 报告模板：纯 CSS、零 JS、零外部依赖；中英双语 + 顶栏一键切换
    └── favicon.svg                       # 报告标签页图标源文件（已内联进模板，运行时不需要单独带）
```

同目录的 `sample-report.html` 是一份脱敏后的完整样例：由一份真实房源报告改写，地址、MLS® 编号与经纪公司已替换（挂牌照片保留画面、裁去了底部经纪公司水印带），价格、面积、日期与核验说明保持真实，内嵌挂牌首图，点右上角「中文 · EN」可切换；安装时不必带它，留作对照即可。

每份报告的 `<head>` 都带自有站点图标：森林绿圆角方块 + 米白屋形标记（`assets/favicon.svg`），以 data URI 内联（SVG 用于浏览器标签页，180px PNG 用于「添加到主屏幕」），离线可显示；在浏览器标签页、书签里都会显示这个图标。

## skill.yaml（Muse 靠它找到这个技能）

```yaml
name: property_listing_report
title: "房源简报 · Property Listing Brief"
description: "加拿大房产的地址、HouseSigma / Realtor.ca 房源链接或 MLS® 编号……任一意图词时使用：……"
category: "Work and knowledge"
include_in_prompt: true
```

- `name` 必须与文件夹名一致（小写字母、数字、下划线）。
- `description` 是 Muse 判断「这句话该不该用这个技能」的唯一依据，所以里面写清了房源输入（地址 / 链接 / MLS® 编号）、中英文意图词（report、brief、summary、compare、报告、简报、汇总、对比……）和产出（双语单文件 HTML 简报 + 确认后发邮件）。
- `include_in_prompt: true`：每次对话都把该技能列在 Muse 的技能清单里，触发最稳；想省上下文可改成 `false`，改由 Muse 的技能检索按 `description` 命中。

## 报告是什么样

一页读完，以房源为主体，**不做平台对照表**：

1. 顶部：地址、状态与 MLS®、2–3 句摘要、**挂牌首图**（直接取来源页面的首图并内嵌进 HTML，离线可看；真取不到才用线稿占位）
2. 四张核心数字：挂牌价 · 卧室/浴室 · 室内面积 · 每平方英尺
3. 房源档案：物业类型与产权、建成年份、地税、管理费、车位、挂牌天数、经纪、MLS® 等 8–12 条
4. 亮点：3–5 条可核验事实
5. 价格与市场参考：挂牌/调价/成交记录；有平台估值时附 1–2 张估值卡（表格各列同一字体样式，「来源」列只写来源名，多个用 ` · ` 连接）
6. 来源与核验：每个来源一张小卡（名称、角色、链接、抓取时间）+ 一句核验结论 + 0–4 条口径差异备注
7. 注意事项 + 免责声明

**封面照片怎么来**（已写进 SKILL.md 第 4 步第 5 条）：取来源页主图直链（在新标签页验证能独立打开）或直接用浏览器区域截图截取来源页主图区域——两者同等有效；都拿不到再用同一 MLS® 在公开索引站取主图 / `og:image`。选定 1 张横版图压到 ≤ 300KB，以 base64 内嵌（`HERO_IMAGE_URL`），图注写实际来源（如「挂牌首图 · 来源 Realtor.ca / HouseSigma」）。严禁用 AI 图或无关房源照片充当挂牌照片。

**文案基调**（已写进 SKILL.md）：平实、简洁、只陈述事实；不用感叹号，不抖机灵、不调侃、不用比喻和营销词，不替用户下「值不值得买」的结论；缺失就写「未标注 / 未获取」。

## 配置（`config.json` · 1 分钟）

| 字段 | 当前值 | 说明 |
|---|---|---|
| `sites` | HouseSigma / Realtor.ca | **来源数组**，可追加更多 `{name, domain}`；报告按来源数自适应（来源卡片一条一个） |
| `language` | `zh-CN` | 只作默认语言兜底（`zh-CN` / `en`）；报告始终中英双语，首次打开默认跟随提问语言 |
| `browser_mode` | `auto` | `auto` 当前已在用你本机 Chrome 就沿用其登录态，否则用对话内云浏览器 + 请你接管登录；`cloud` 只用云浏览器；`local` 强制本机 Chrome 扩展（仅桌面） |
| `recipient_email` | 空 | **默认收件人，可留空、不强制**；留空时使用中问一次，不填/跳过就只交付报告；填了且同意才写回 |
| `cc_email` | 空 | 可选抄送 |

**收件人规则**：优先级为 你本次临时指定（"发到 a@b.com"，可 1–3 个；只对本次生效、不改 config）> `recipient_email` > 都没有时，在报告生成后**只问一次**，可回「先不发」，之后不追问。只有你明确说「设为默认」才写回。

**加第三个来源**：在 `sites` 里追加 `{"name": "...", "domain": "..."}`，再照 SKILL.md 第 1 步 1A/1B 的写法给新站补一小节抽取规则即可；报告模板和流程不用动。

## 触发方式（中英文皆可）

**房源输入**（三选一）+ **意图词**（任一）：

- 输入：一个加拿大地址；或 HouseSigma / Realtor.ca 房源链接（`housesigma.com/.../home/<id>/`、`realtor.ca/real-estate/<数字>/...`）；或一个 **MLS® 编号**（`W14141914`、`R2931042`、`MLS# W14141914`、`Listing # W14141914`，大小写不限）
- 意图词：房源简报、简报、报告、汇总、总结、介绍、查一下、看看这个房子；比较、对比（同样触发，但产出不是对照表）；listing brief、property report、report、summary、brief、overview、look up；英文 `compare` 也触发
- 只给一个 MLS® 编号不写意图词也能触发（编号已唯一指代一套挂牌）

例子：

> 帮我查 **4010 - 4670 Assembly Way, Burnaby, BC**，做一份房源简报
> **W14141914** 帮我整理一下，发我邮箱
> Compare HouseSigma and Realtor.ca for **MLS# R2931042** — send me the brief
> https://www.realtor.ca/real-estate/27483917/... report pls

只给地址、完全没提报告意图（比如只问邮编）不会启动流程，正常回答，最多问一句要不要做简报。

## 报告语言（中英双语，一键切换）

- 每个文案字段都有中文 + 英文两套，**数字、金额、日期、URL 只写一份**；专有名词（MLS®、Strata、Freehold、SigmaEstimate）保留原词。
- 顶栏「**中文 · EN**」按钮纯 CSS 实现（无 JS），点一下整页切换；手机、电脑、离线 HTML 都能点，打印按当前语言输出。
- **默认语言跟随你提问的语言**；两种语言条目数、数字、结论一致。个别邮件客户端若禁用 CSS 导致按钮点不动，默认语言那份仍完整可读。

## 安装到 Muse

**方式 A：在对话里装（推荐，手机也能做）**
把 `property_listing_report.zip` 作为附件发进 Muse 的一个新对话（或侧边对话），然后说：

> 请把附件里的 zip 安装为 Muse 自定义技能：解压到 `~/workspace/custom-skills/`，最终目录必须是 `~/workspace/custom-skills/property_listing_report/`，里面正好是 `SKILL.md`、`skill.yaml`、`config.json` 和 `assets/report-template.html`（不要直接把文件散放在 `custom-skills/` 根下，也不要改动其他技能）；装好后用 `ls -R ~/workspace/custom-skills/property_listing_report` 列出内容，并告诉我这个技能什么时候会触发。

Muse 会自己解压、核对 `skill.yaml` 与 `SKILL.md`。装好后新开（或就在这个）对话里直接丢地址/链接/MLS 号试用；也可以追问一句「你现在能看到哪些自定义技能」确认它在清单里。

**方式 B：手动放文件夹（能进云端终端时）**

```bash
mkdir -p ~/workspace/custom-skills
unzip property_listing_report.zip -d ~/workspace/custom-skills/
ls ~/workspace/custom-skills/property_listing_report/
# 应看到：SKILL.md  skill.yaml  config.json  assets/
```

**升级说明**：旧版目录名是 `property-listing-report`（连字符），新版是 `property_listing_report`（下划线，Muse 原生格式）。装完新版后把旧目录删掉即可：`rm -rf ~/workspace/custom-skills/property-listing-report`。不要两个目录同时留着，否则技能清单里会出现两份重复技能。

**关于其他终端代理**：本包的 `SKILL.md` 没有 YAML frontmatter（Muse 原生格式），文件名用下划线；如果以后要放到 Claude Code 等其他代理用，需要自行加回 `--- name/description ---` frontmatter 并改成连字符名。

## 怎么用

新开对话，直接说：

> 帮我查 **4010 - 4670 Assembly Way, Burnaby, BC V5H 0H3**，做一份房源简报，发到 zhangsan@example.com。

也可以只丢一个 MLS 号：`整理一下 W14141914，发我邮箱`。想临时换收件人就在同一句里加「发到 zhangsan@example.com」；不想发邮件就不提邮箱，生成后会问一次，回「先不发」即可。

Muse 会：开浏览器查各来源 → 抽同构字段 → 按基准值规则合并成一份房源档案 → 生成 `~/workspace/reports/listing-brief-<地址>-<日期>.html`（中英双语）→ 有收件人时给你看三行确认（收件人 / 主题 / 附件名）→ 你回「发」（`send` / `ok` / `go` 同样有效）才发送。

**手机上**：全程不需要电脑。要登录时按提示点「打开浏览器」→「控制浏览器」自己登一次，登好回「好了」（`ok` / `go` 也行）；报告在 App 的「资料库」或邮件附件里点开即可。退出 App 任务仍在云端继续。

## 来源适配要点（已写入 SKILL.md）

- **HouseSigma**：详情页 URL 形如 `housesigma.com/on/<城市>-real-estate/<地址>/home/<id>/`；可读 Key facts（Tax、Maintenance、Size 区间、Listing #、Days on Market、Property Days on Market）、Listing History、Assessment History、SigmaEstimate。历史记录标 `(Agreement required)` 属协议门（登录后仍打码）→ 记「需同意协议，未获取」，不代点同意；`SigmaEstimate` 常为 `Insufficient data` → 写「数据不足」；面积为**区间**，不取中点、不硬算单价。
- **Realtor.ca**：详情页 URL 形如 `realtor.ca/real-estate/<数字ID>/<地址>`；可读 MLS®、Sqft、Title、Annual Property Taxes（常不带年份）、Maintenance Fees（精确到分）及包含项、Time on REALTOR.ca；无平台估值。
- **按 MLS® 搜（已实测）**：Realtor.ca 首页搜编号直接落到详情页；HouseSigma 搜编号要选下拉里 `Listings` 组的那条（省份不对先切左上角 ON/BC）。**MLS® 是「同一挂牌」的唯一键**。
- **合并规则**：精确值 > 区间、更新数据 > 旧数据、官方 MLS 口径（Realtor.ca）> 聚合站；差异只写进「来源与核验」的备注。

## 登录墙怎么办（手机端为主，电脑端可选）

**手机 App 里（默认）**：Muse 的云浏览器在对话里（iOS / Android / muse.ai 网页 / Mac / WhatsApp 相同）。撞到登录墙它会停下给三行提示 → 你点「打开浏览器」→「控制浏览器」，自己在窗口里登录（验证码也在窗口里过，密码模型看不到）→ 回「好了」。登录态留在云端虚拟机，同一任务后续页面直接可读。想以后省事可在「设置 → 安全凭证存储」里自己保存；不登也能出报告，登录项写「未获取」。

**电脑上（可选）**：装「Muse from Meta」Chrome 扩展、在本机登好这些来源、从 Chrome 侧栏发任务；Muse 在专属标签组里沿用登录态，点页面或按 Esc 即可接管。只有你明确说「用我本机的 Chrome」时才走这条路。

## 注意事项

- **邮件确认是硬门槛**：未确认不发送；手机上同意词为「发 / 好 / ok / go / send / yes」等。
- **邮箱不强制**：`recipient_email` 空、用户也不给 → 问一次后只交付报告。
- **双语一致性**：改模板别删 `t-zh` / `t-en` 成对包裹，别把 CSS 开关换成 JS；增删文案字段要同时增删 `_ZH` 与 `_EN` 占位符。
- **数据真实**：缺失写「未标注 / 未获取」，不猜测补全；SigmaEstimate 标注为 AI 估算；不构成估值、投资、法律或税务建议。
- **定制**：改配色/版式只动 `assets/report-template.html` 的 CSS；增删字段改 SKILL.md 第 2、3 步与模板对应区块；改触发场景改 `skill.yaml` 的 `description`。
