# 房源简报 · Property Listing Brief（Meta Muse 技能包）

给一个加拿大房产**地址**、**房源链接**或 **MLS® 编号** → Muse 到 **HouseSigma** 与 **Realtor.ca**（来源可扩展）检索同一套房源 → 合并成一份**以房源为主体**的中英双语 HTML 简报 → 用 Muse 自带的 HTML → PDF 导出同名 PDF 供聊天里预览（**聊天只挂 PDF 一个文件卡片**，HTML 不再作为聊天附件贴出）→ 有邮箱且经确认后把 **HTML** 作为邮件附件发出（优先用 Muse 自己的 `@muse.ai` 地址以 Muse 名义发出，其次已连接的个人邮箱；两者都没有时 Muse 先提议当场开通 Muse Mail，不想开再连接个人邮箱，没弄好就只交付报告）。

本包采用 **Meta Muse 个人助手原生技能格式**：一个技能一个文件夹，`skill.yaml` 放元数据，`SKILL.md` 放指令正文（无 frontmatter），其余文件随文件夹一起被读取。

## 包里有什么

```
property_listing_report/                  # 这是 Muse 识别的技能文件夹名（小写字母 + 下划线）
├── skill.yaml                            # Muse 读取的元数据：name / title / description / category / include_in_prompt
├── SKILL.md                              # 指令正文（无 frontmatter），Muse 命中后按它执行；流程与硬规则
├── config.json                           # 运行配置：来源数组、CAD、默认语言、收件邮箱（可留空）
├── assets/
│   ├── report-template.html              # 报告模板：纯 CSS、零 JS、零外部依赖；中英双语 + 顶栏一键切换
│   └── favicon.svg                       # 报告标签页图标源文件（已内联进模板，运行时不需要单独带）
├── scripts/
│   ├── build_report.py                   # 模板填充 + 自动校验（仅标准库）→ 出 HTML；兼做设置管理与清理（--config-show / --add-site / --remove-site / --clean-reports 等）
│   └── fetch_photo.py                    # 挂牌照片脚本（仅标准库，可用 Pillow/ffmpeg）：下载或读本地截图 → 校验/压缩 ≤1MB → 写入数据 JSON
└── references/
    ├── sources.md                        # 来源检索与字段表：HouseSigma / Realtor.ca 的 URL、搜索、字段位置、口径与同构字段表（按需读取）
    ├── placeholder-spec.md               # 占位符清单、JSON 数据格式、默认免责声明、模板约束（按需读取）
    └── troubleshooting.md                # 异常速查：来源超时、登录墙、协议门、旧挂牌、主图、脚本报错、退信（按需读取）
```

同目录的 `sample-report.html` 是一份脱敏后的完整样例：由一份真实房源报告改写，地址、MLS® 编号与经纪公司已替换（挂牌照片保留画面、裁去了底部经纪公司水印带），价格、面积、日期与核验说明保持真实，内嵌合格挂牌照片，点右上角「中文 · EN」可切换；安装时不必带它，留作对照即可。

每份报告的 `<head>` 都带自有站点图标：森林绿圆角方块 + 米白屋形标记（`assets/favicon.svg`），以 data URI 内联（SVG 用于浏览器标签页，180px PNG 用于「添加到主屏幕」），离线可显示；在浏览器标签页、书签里都会显示这个图标。

## skill.yaml（Muse 靠它找到这个技能）

```yaml
name: property_listing_report
title: "房源简报 · Property Listing Brief"
description: "加拿大房产的地址、HouseSigma / Realtor.ca 房源链接或 MLS® 编号……直接给出即可使用，不必加意图词；……意图不明确时先问一句是否要做房源简报……"
category: "Work and knowledge"
include_in_prompt: false
```

- `name` 必须与文件夹名一致（小写字母、数字、下划线）。
- `description` 是 Muse 判断「这句话该不该用这个技能」的唯一依据，所以里面写清了房源输入（地址 / 链接 / MLS® 编号）**直接给出即可使用、不必加意图词**，中英文意图词（report、brief、summary、compare、报告、简报、汇总、对比……）同样触发，意图不明确时先反问是否要做简报，以及产出（双语单文件 HTML 简报 + 同名 PDF 聊天预览 + 确认后以 HTML 作邮件附件）。
- `include_in_prompt: false`：不把该技能常驻每次对话的技能清单，由 Muse 按 `description` 检索命中（社区手册建议的默认值，省上下文）。若你发现触发不够及时，可改成 `true` 让它每次对话都列在清单里。

## 报告是什么样

一页读完，以房源为主体，**不做平台对照表**：

1. 顶部：地址、状态与 MLS®、2–3 句摘要、**封面照片**（从来源图库挑一张能反映房屋本身的照片——室内实景或建筑外观，跳过航拍/户型图——以真实 `<img>` 内嵌进 HTML、按原图比例完整显示（圆角框不裁切、无阴影），离线可看，导出 PDF 或打印也带图；真取不到才用线稿占位）
2. 四张核心数字：挂牌价 · 卧室/浴室 · 室内面积 · 每平方英尺
3. 房源档案：物业类型与产权、建成年份、地税、管理费、车位、挂牌天数、经纪、MLS® 等 8–12 条
4. 亮点：3–5 条可核验事实
5. 价格与市场参考：挂牌/调价/成交记录；有平台估值时附 1–2 张估值卡（表格各列同一字体样式，「来源」列只写来源名，多个用 ` · ` 连接）
6. 来源与核验：每个来源一张小卡（名称、角色、链接、抓取时间）+ 一句核验结论 + 0–4 条口径差异备注
7. 注意事项 + 免责声明

**封面照片怎么来**（已写进 SKILL.md 第 4 步第 5 条与 references/sources.md 第 5 节）：先在图库缩略图里挑第一张能反映房屋本身面貌的照片——客厅/起居室、厨房、卧室等室内实景，或整栋/单元外观；航拍、社区鸟瞰、带地名标注的概览图、地图、户型图、Logo、人物照一律跳过（两站图库的 `_1`、`_2` 常是航拍与户型图，不要盲取第一张）。优先用 Realtor.ca 图库小图（常见 85–170KB、免压缩），其次 HouseSigma；点开合格照片的大图取直链，或直接截取该照片区域，交给 `scripts/fetch_photo.py`：它校验文件头，≤ 1MB 原样内嵌，超过 1MB 用 Pillow 或 ffmpeg 压缩到长边约 1280 / 质量 80、≤ 1MB，转成 data URI 写进数据 JSON（`--inject`，同时把 `HERO_PLACEHOLDER` 置 `false`）；失败不改数据文件。缺 Pillow/ffmpeg 且确实需要压缩时，先试 `python3 -m pip install --user Pillow`（Muse 环境允许则装一次），装不上就换 Realtor.ca 小图或区域截图。报告生成后的目检也包含「首屏照片是不是合格房屋照」，不合格就换图重跑（约 0.2 秒）。图注写实际来源（如「封面照片 · 来源 Realtor.ca」）。照片是真实 `<img>` 元素而不是 CSS 背景图，所以转 PDF、打印（含关闭背景图形）都不会丢图。严禁用 AI 图、示意图或无关房源照片充当挂牌照片。

**文案基调**（已写进 SKILL.md）：平实、简洁、只陈述事实；不用感叹号，不抖机灵、不调侃、不用比喻和营销词，不替用户下「值不值得买」的结论；缺失就写「未标注 / 未获取」。

## 配置（`config.json` · 1 分钟）

| 字段 | 当前值 | 说明 |
|---|---|---|
| `sites` | HouseSigma / Realtor.ca | **来源数组**，可追加更多 `{name, domain}`，至少保留 1 个；可对话查看 / 增删；报告按来源数自适应（来源卡片一条一个） |
| `language` | `zh-CN` | 只作兜底（`zh-CN` / `en`）：对话与报告默认语言均以 Muse 设置的语言为准（设为中文→中文，设为其他任何语言→英文）；报告始终中英双语 |
| `browser_mode` | `auto` | `auto` 当前已在用你本机 Chrome 就沿用其登录态，否则用对话内云浏览器 + 请你接管登录；`cloud` 只用云浏览器；`local` 强制本机 Chrome 扩展（仅桌面） |
| `recipient_email` | 空 | **默认收件人，可留空、不强制**；留空时使用中问一次，不填/跳过就只交付报告；可对话设置（见下节） |
| `cc_email` | 空 | 可选默认抄送，可对话设置 |

**收件人规则**：优先级为 你本次临时指定（"发到 a@b.com"，可 1–3 个；只对本次生效、不改 config）> `recipient_email`（含 `cc_email` 抄送）> 都没有时，在报告生成后**只问一次**，可回「先不发」，之后不追问。要长期生效用下节的设置指令，或明确说「设为默认」。

**加第三个来源**：直接说 `加上房源网站 condos.ca`（先实测能用才写入，并在 `references/sources.md` 末尾补一小节规则）；报告模板和流程不用动。

## 设置与清理（对话指令）

不用改 `config.json`，直接在对话里说（宾语带「房源」域词就能认出是本技能；正在做房源报告的对话里可省略）。这些指令不生成报告、不发信：

| 想做什么 | 可以这样说 | 英文说法 |
|---|---|---|
| 查看当前设置 | `查看房源设置` | `show listing report settings` |
| 查来源网站 | `查看房源网站` | `list listing sources` |
| 增加来源 | `加上房源网站 condos.ca` | `add condos.ca to listing sources` |
| 删除来源 | `去掉房源来源 Realtor.ca` | `remove Realtor.ca from listing sources` |
| 设默认收件人 | `把房源简报默认收件人设为 a@b.com`（1–3 个，逗号分隔） | `set default recipient for listing reports to a@b.com` |
| 设默认抄送 | `房源简报默认抄送设为 c@d.com` | `set default cc for listing reports to c@d.com` |
| 清除默认邮箱 | `清除房源默认收件人` / `清除房源默认抄送` | `clear listing report default recipient` |
| 清理全部报告 | `清理房源报告`、`清理全部房源报告`、`清理一下房源报告` | `clear listing reports` |

- **来源网站至少保留 1 个**：只剩 1 个时拒绝删除并提示先加后删；按域名查重（忽略协议、`www.`、大小写、结尾斜杠）；新增前先实测该站能不能用，能用才加入；超过 5 个会提醒检索变慢。
- **默认收件人 / 抄送**只写配置、不发信；格式不对或超过 3 个会指出、不写入。
- **清理房源报告**只删 `~/workspace/property_listing_reports/` 下全部 `listing-brief-*.html` 与同名 `.pdf`，不碰其他文件，完成后回一行「已清理 N 份房源报告」（目录空则回没有可清理的报告）。
- **自动清理**：每次新报告写入成功后，脚本静默删除报告目录中修改时间超过 30 天的 `listing-brief-*.html` 与同名 `.pdf`，不回报、不提示；历史报告随时可重新生成。
- 设置存放在技能目录的 `config.json`，**更新技能包会重置**来源网站与默认邮箱，更新后重新说一次即可。

## 触发方式（中英文皆可）

**房源输入**（地址 / 房源链接 / MLS® 编号，任一）即可，**不必加意图词**。

- 输入：一个加拿大地址；或 HouseSigma / Realtor.ca 房源链接（`housesigma.com/.../home/<id>/`、`realtor.ca/real-estate/<数字>/...`）；或一个 **MLS® 编号**（`W12345678`、`R8765432`、`MLS# W12345678`、`Listing # W12345678`，大小写不限）
- 带意图词（房源简报、简报、报告、汇总、总结、介绍、查一下、看看这个房子；比较、对比——同样触发，但产出不是对照表；listing brief、property report、report、summary、brief、overview、look up；`compare` 也触发）→ 直接开工
- 只给房源、没带意图词 → 语境明确（接着房源话题、或正在做房源报告）直接开工；拿不准先反问一句「要我做一份房源简报吗？」，回「要 / yes」再开工

例子：

> **4010 - 4670 Assembly Way, Burnaby, BC**
> 帮我查 **4010 - 4670 Assembly Way, Burnaby, BC**，做一份房源简报
> **W12345678**
> Compare HouseSigma and Realtor.ca for **MLS# R8765432** — send me the brief
> https://www.realtor.ca/real-estate/27483917/...

只问邮编、学区这类纯问答不会启动流程，正常回答。

## 报告语言（中英双语，一键切换）

- 每个文案字段都有中文 + 英文两套，**数字、金额、日期、URL 只写一份**；专有名词（MLS®、Strata、Freehold、SigmaEstimate）保留原词。
- 顶栏「**中文 · EN**」按钮纯 CSS 实现（无 JS），点一下整页切换；手机、电脑、离线 HTML 都能点，打印按当前语言输出。
- 版式固定为 A4（794px @96dpi）：手机、电脑打开 HTML、A4 打印与 Muse 导出的 PDF 版式和图片大小一致；浏览器打印选 A4、边距「无」并关闭页眉页脚，即与 PDF 一致。
- **对话与报告默认语言以 Muse 设置的语言为准**：Muse 设为中文就全程中文，设为其他任何语言就全程英文；只有你明确要求换语言时才切换（在中文界面里为打字方便用英文发消息不算换语言，照样回中文）；两种语言条目数、数字、结论一致。个别邮件客户端若禁用 CSS 导致按钮点不动，默认语言那份仍完整可读。

## 安装到 Muse

**方式 A：在对话里装（推荐，手机也能做）**
把 `property_listing_report.zip` 作为附件发进 Muse 的一个新对话（或侧边对话），然后说：

> 请把附件里的 zip 安装为 Muse 自定义技能：装到你（Muse）的自定义技能目录，安装位置由你决定，技能文件夹名必须为 `property_listing_report`（与 `skill.yaml` 的 `name` 一致），里面正好是 `SKILL.md`、`skill.yaml`、`config.json`、`assets/`（`report-template.html`）、`scripts/`（`build_report.py`、`fetch_photo.py`）和 `references/`（`sources.md`、`placeholder-spec.md`、`troubleshooting.md`）（不要把文件散放，也不要改动其他技能）；装好后列出该技能文件夹里的内容，并告诉我装在哪里、这个技能什么时候会触发。

Muse 会自己解压、核对 `skill.yaml` 与 `SKILL.md`。装好后新开（或就在这个）对话里直接丢地址/链接/MLS 号试用；也可以追问一句「你现在能看到哪些自定义技能」确认它在清单里。

**方式 B：手动放文件夹（能进云端终端、且知道 Muse 自定义技能目录在哪时）**

把 zip 解压到 Muse 实际使用的自定义技能目录，保持顶层文件夹名为 `property_listing_report`：

```bash
# 把 $SKILLS_DIR 换成 Muse 实际使用的自定义技能目录（位置由 Muse 决定）
unzip property_listing_report.zip -d "$SKILLS_DIR/"
ls "$SKILLS_DIR/property_listing_report/"
# 应看到：SKILL.md  skill.yaml  config.json  assets/  scripts/  references/
```

**升级说明**：旧版目录名是 `property-listing-report`（连字符），新版是 `property_listing_report`（下划线，Muse 原生格式）。装完新版后把旧目录 `property-listing-report` 删掉即可（它与新版同在 Muse 的自定义技能目录下）。不要两个目录同时留着，否则技能清单里会出现两份重复技能。

**关于其他终端代理**：本包用的是 **Meta Muse 个人助手原生技能格式**（`skill.yaml` 元数据 + 无 frontmatter 的 `SKILL.md`，文件夹名用下划线）。它与 Meta 官方 `dev.meta.ai` 上 Muse Code（终端编码代理）的 Agent Skills 格式不是同一套：后者是 `SKILL.md` 带 `name` / `description` frontmatter、放在 `.agents/skills/<id>/` 或 `$XDG_CONFIG_HOME/muse/skills`，用 `muse skills validate / install` 管理，**不适用于本包**，不要拿它校验或安装本包。若以后要放到 Claude Code 等其他代理用，需要自行加回 `--- name/description ---` frontmatter 并改成连字符名。

## 怎么用

新开对话，直接说：

> 帮我查 **4010 - 4670 Assembly Way, Burnaby, BC V5H 0H3**，做一份房源简报，发到 zhangsan@example.com。

也可以只丢一个 MLS 号：`整理一下 W12345678，发我邮箱`。想临时换收件人就在同一句里加「发到 zhangsan@example.com」；不想发邮件就不提邮箱，生成后会问一次，回「先不发」即可。

Muse 会：开工先给你一行计划（检索来源 → 合并档案 → 生成校验报告 → 确认发信，不带序号），每进入一步发一行进度（只写当前动作，如「正在检索 HouseSigma 与 Realtor.ca」）并同步到 Muse 原生任务/计划显示，侧栏与助手状态能实时看到当前动作，不用对着空页面等；随后并行开各来源查房源（每个来源各发起一个浏览器任务、同一轮一起发出，各开自己的详情页；判读以云浏览器里打开的页面为准，不用搜索结果或纯文本抓取代替；读完、抽完字段就关掉该页，等登录或协议的页重读完再关，本轮结束时云浏览器里不留本轮打开的页；单来源时间盒约 2 分钟、最多 2 次尝试；首次使用若两站都要登录，只发一条合并提示，一次接管把两站依次登完）→ 抽同构字段 → 按基准值规则合并成一份房源档案 → 把数据写成 JSON（成对简写、可省略有默认值的项），有图时用 `scripts/fetch_photo.py --inject` 内嵌合格封面照，再用 `scripts/build_report.py` 填充模板并自动校验 → 输出 `~/workspace/property_listing_reports/listing-brief-<地址>-<日期>.html`（中英双语）→ 打开看一次首屏与语言切换（环境打不开本地文件则跳过，以脚本校验与文件预览为准）→ 用 Muse 自带 HTML → PDF 导出同目录同名 `listing-brief-<地址>-<日期>.pdf` 并检查第一页封面完整、无裁切无黑边 → 聊天里只挂这一个 PDF 文件卡片（HTML 只作邮件附件，路径与导出自查结论都只在内部留档，不写进回复）→ 有收件人时给你看确认草稿（收件人 / 发件 / 主题 / 附件名）→ 你回「发」（`send` / `ok` / `go` 同样有效）才发送，**邮件附件固定是 HTML**（不是 PDF）；Muse 没有导出能力或导出失败就不伪造 PDF，只给 HTML 路径并说明。

**生成与自检**：两个脚本都在 `scripts/` 下，只依赖 Python 3 标准库（`fetch_photo.py` 可选调用本机 Pillow 或 ffmpeg 压缩 > 1MB 的大图；都没有时按 SKILL.md 先试装 Pillow 或换小图）；`build_report.py` 按自身位置读取上级 `assets/report-template.html`，不依赖安装路径。运行时在技能目录下执行命令（`cd "<技能目录>" && python3 scripts/build_report.py …`），因为 Muse 执行 shell 时的当前目录不保证是技能目录。`build_report.py` 负责展开 REPEAT、按 `optional` 删留 OPTIONAL、替换占位符，并检查：占位符与标记无残留、双语字段成对非空、条数上下限、禁用词、首图必须内嵌（外链判失败）、内嵌照片格式与体积（≤ 1MB）、图注与照片状态一致、徽章来源数与来源卡数量一致、无脚本无外链、HTML ≤ 1.6MB、favicon / 语言开关 / 打印规则在位。`WARN:` 提示 `_ZH`/`_EN` 金额 token 不一致或出现「对比」等，供核对，不阻止写入。校验不过就逐条报 `FAIL:`、不写文件，改数据重跑即可；脚本本身报错或环境没有 `python3` 时，SKILL.md 要求退回按 `references/placeholder-spec.md` 手工填充。

**手机上**：全程不需要电脑。任务进行时侧栏/助手状态会实时显示一行进度（如「正在检索 Realtor.ca 与 HouseSigma」，不带 1/4 这类序号）；要登录时按提示点浏览器卡片下方的按钮（浏览进行中显示「打开浏览器」，这轮结束后变成「打开预览」，都是同一个云浏览器窗口；提示发出时窗口里已经停在要登录的那一页，如 HouseSigma 的登录页或打码页；界面有「控制浏览器」就点一下接管）自己登一次，登完点「Done」或直接关掉预览窗口把控制权交还 Muse（见下文「关于 Done 按钮」），再回「好了」（`ok` / `go` 也行）；读过、用过的页面每轮都会关掉，预览里不会堆着一串旧标签，关页也不影响云端浏览器里的登录态；报告在聊天里以 PDF 卡片预览（只此一个文件卡片），要转发或发信用的是同目录同名的 HTML 原版。退出 App 任务仍在云端继续。

## 来源适配要点（已写入 `references/sources.md`）

- **HouseSigma**：详情页 URL 形如 `housesigma.com/on/<城市>-real-estate/<地址>/home/<id>/`；可读 Key facts（Tax、Maintenance、Size 区间、Listing #、Days on Market、Property Days on Market）、Listing History、Assessment History、SigmaEstimate。历史记录标 `(Agreement required)` 属协议门（登录后仍打码）→ 不代点、不绕过、也不直接记未获取：先把该页切到窗口前台，请用户点 HouseSigma 那张浏览器卡片、在受控窗口自己看协议并选同意或拒绝（同意后点「Done」或关掉窗口交还控制）；同意后重读、照常抽取；明确拒绝的注意事项写「用户未同意协议」，说看不见协议 / 没有同意按钮或久不回记「未获取（需同意协议）」（日期与价格写 `—`）；`SigmaEstimate` 常为 `Insufficient data` → 写「数据不足」；面积为**区间**，不取中点、不硬算单价。
- **Realtor.ca**：详情页 URL 形如 `realtor.ca/real-estate/<数字ID>/<地址>`；可读 MLS®、Sqft、Title、Annual Property Taxes（常不带年份）、Maintenance Fees（精确到分）及包含项、Time on REALTOR.ca；无平台估值。
- **按 MLS® 搜（已实测）**：Realtor.ca 首页搜编号直接落到详情页；HouseSigma 搜编号要选下拉里 `Listings` 组的那条（省份不对先切左上角 ON/BC）。**MLS® 是「同一挂牌」的唯一键**。
- **合并规则**：精确值 > 区间、更新数据 > 旧数据、官方 MLS 口径（Realtor.ca）> 聚合站；差异只写进「来源与核验」的备注。

## 登录墙怎么办（手机端为主，电脑端可选）

**手机 App 里（默认）**：Muse 的云浏览器在对话里（iOS / Android / muse.ai 网页 / Mac / WhatsApp 相同）。撞到登录墙它会停下给三行提示 → 你点浏览器卡片下方的按钮（进行中是「打开浏览器」，这轮结束后变成「打开预览」，点哪个都打开同一个云浏览器窗口；提示发出时窗口里已经停在要登录的那一页，如 HouseSigma 的登录页或打码页；能点「控制浏览器」就点一下接管），自己在窗口里登录（验证码也在窗口里过，密码模型看不到）→ 登完点「Done」或直接关掉预览窗口把控制权交还 Muse → 回「好了」。**首次使用两站都要登录时，不会分别催你**：Muse 先把两站都读完，只发一条合并提示（如「这几页要登录才能看全：HouseSigma、Realtor.ca」，各站要登录的页都已在窗口里打开），你在同一个窗口里把需要登录的站依次登完，最后点一次「Done」（或关掉窗口），再回一句「好了」，它再一并重读；任意时刻最多只有一条待你处理的登录提示。登录态留在云端虚拟机，同一任务后续页面直接可读、同一浏览器会话里下次通常不用重登。想以后省事可在「设置 → 安全凭证存储」里自己保存；不登也能出报告，登录项写「未获取（需登录）」。

**协议门（同意协议）也一样**：HouseSigma 的历史、估值显示 `(Agreement required)` 时不会直接放弃，也不会替你点同意——窗口里已经停在要同意协议的那页，你点开自己看协议，同意就点同意、不同意就关掉窗口；同意的点「Done」或关窗交还控制后回「好了」，Muse 重读页面照常抽取；看不见协议或没有同意按钮回一句说明即可，按「未获取（需同意协议）」继续。

**关于 Done 按钮**：点了「控制浏览器」后，Muse 会暂停，同一个按钮位置变成「Done」。它表示「把浏览器控制权交还 Muse」，**不是停止任务**——点它（或直接关掉预览窗口）Muse 才能继续读页面、出报告。不点也不关，Muse 会一直停着等你，只在聊天里回「好了」也不会恢复；等待有上限（约 3 小时），超时后按未获取继续，不会丢数据，也不会在后台乱操作。只是打开预览观看、没点过「控制浏览器」时没有这个按钮，不用管。

**电脑上（可选）**：装「Muse from Meta」Chrome 扩展、在本机登好这些来源、从 Chrome 侧栏发任务；Muse 在专属标签组里沿用登录态，点页面或按 Esc 即可接管。只有你明确说「用我本机的 Chrome」时才走这条路。

## 注意事项

- **邮件确认是硬门槛**：未确认不发送；手机上同意词为「发 / 好 / ok / go / send / yes」等。发送时若 Muse 自己弹出授权提示，按界面点「允许」即可，技能会提示你这一步。
- **进度可见**：Muse 每进入一步会先发一行进度并同步原生任务/计划；进度行与计划都不带序号，只写当前动作（避免步骤合并或跳过时出现「1/4 → 3/4」这种不连贯）；若侧栏或助手状态一段时间没更新，直接问 Muse 现在做到哪一步即可。
- **发信方式**：优先用 Muse 自己的邮箱地址（`@muse.ai`，以 Muse 名义发出，不用连接个人邮箱）；其次已连接的邮箱连接器（Gmail / Outlook 等）。两者都没有时，Muse 会先提议当场开通 Muse Mail：给出建议的 handle 和显示名，你确认后它直接建好邮箱并回报地址，不用去 App 里另外操作；不想开 Muse Mail 就到「设置 → 连接器」连接个人邮箱，开通或连接后说「发给 <邮箱>」即可补发。想让邮件从个人邮箱发出，明确说「用我的 Gmail 发」即可。发送后 Muse 不主动查退信、不设定时提醒；你反馈没收到时它才会去核对退信。
- **邮箱不强制**：`recipient_email` 空、用户也不给 → 问一次后只交付报告。
- **双语一致性**：改模板别删 `t-zh` / `t-en` 成对包裹，别把 CSS 开关换成 JS；增删文案字段要同时增删 `_ZH` 与 `_EN` 占位符。
- **数据真实**：缺失写「未标注 / 未获取」，不猜测补全；SigmaEstimate 标注为 AI 估算；不构成估值、投资、法律或税务建议。
- **定制**：改配色/版式只动 `assets/report-template.html` 的 CSS；增删字段改 SKILL.md 第 2、3 步、模板对应区块与 `references/placeholder-spec.md`；改触发场景改 `skill.yaml` 的 `description`。改了模板或占位符后跑一次 `python3 tools/validate_skill.py property_listing_report --zip property_listing_report.zip --report sample-report.html` 复检。
