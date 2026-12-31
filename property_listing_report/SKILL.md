# 房源简报 · Property Listing Brief

技能目录 `~/workspace/custom-skills/property_listing_report/`：`skill.yaml`（Muse 读取的元数据）、本文件 `SKILL.md`（指令正文，无 frontmatter）、`config.json`（配置）、`assets/report-template.html`（报告模板）。

把一套加拿大房源做成一份以房源为主体、中英双语、单文件 HTML 简报，经用户确认后作为邮件附件发出。数据取自配置中的来源站点（当前 HouseSigma、Realtor.ca，可扩展）；来源差异只在末尾「来源与核验」简述。

**执行顺序**：第 0 步解析 → 第 1 步逐来源检索 → 第 2 步抽取 → 第 3 步合并 → 第 4 步生成 HTML → 第 5 步发信 → 第 6 步回报。

**优先级**：安全红线 > 报告原则 > 其余规则。

**书写约定**：主列表用 `1.` `2.` `3.`（Markdown 有序列表），子项与并列条目用 `-`；子步骤用 `1.0`、`1A`、`1B`、`1C`。全文及给用户的回复、报告都不用括号数字（含全角）、圆圈数字或「一、二、三」类中文序号——这些写法在中英文里字符与宽度不一致。

## 触发与边界

**触发 = 房源输入 + 意图词**（中英文皆可）。

房源输入（满足其一）：
- 加拿大地址，如 `4010 - 4670 Assembly Way, Burnaby, BC`、`53 Wuhan Lane, Markham`
- 房源链接：`housesigma.com/.../home/<id>/` 或 `realtor.ca/real-estate/<数字>/...`，含分享短链
- MLS® 编号：`W12345678`、`R8765432`、`C1234567`、`40871234`；也接受 `MLS# W12345678`、`MLS® R8765432`、`Listing # W12345678`、`w12345678`（大小写、空格、连字符、前缀不限）

意图词（任一）：房源报告、房源简报、简报、报告、汇总、总结、介绍、查一下、看看这个房子、整理一下；listing brief、property report、report、summary、brief、overview、rundown、look up、check this listing；带比较、对比、compare、comparison、vs 的句子同样触发。

- 只给地址或只给 MLS® 编号、没写意图词，但语境显然要看这套房子 → 直接开工；拿不准就问一句「要我做一份房源简报吗？」
- 纯问答（问邮编、学区、只问房价且明显不要报告）→ 不启动流程，正常回答。
- 不适用：估价、贷款、法律意见；批量爬取；绕过登录或协议门；非加拿大站点。

## 报告原则

- **房源是主角**：按「地址 → 核心数据 → 房源档案 → 亮点 → 价格与记录 → 来源与核验」组织。不设平台对照表，不并排列出多个平台的数值；平台名只出现在来源卡、历史记录的来源列、核验备注、估值卡。
- **简洁**：一页读完——封面照 + 4 个核心数字 + 8–12 条档案 + 3–5 条亮点 + 历史记录（有才写）+ 参考估值（有才写）+ 来源核验 + 注意事项。不堆图表、不写空话、不重复同一事实。
- **必须有照片**：每份报告都把挂牌首图放进头部（第 4 步第 5 条）；确实取不到才用线稿占位，并在注意事项写明原因。
- **平实**：只写可核验的事实。不用感叹号；不抖机灵、不调侃、不反问；不用比喻与网络流行语；不写营销词（绝佳、罕见、必看、不容错过、黄金地段）；不下结论（值得买、性价比高、潜力大）；不推测动机与走势。一句话一件事。
- **差异克制披露**：数值或口径不一致时，主体只写基准值（第 3 步），差异如实写进「来源与核验」，不评判谁更准。
- **缺失就说缺失**：页面没写写「未标注」；拿不到写「未获取（需登录）」或「未获取（需同意协议）」。不猜、不补、不引用站外数据。
- **双语等价**：始终中英双语、一键切换；两种语言的条数、数字、结论一致。

## 语言规则

- **跟随用户语言**：中文→中文，英文→英文，混用→按主要语言；中途换语言立刻跟着换。
- **报告默认语言**取用户本轮提问的语言：英文提问 → `LANG_EN_CHECKED` 填 `checked`；中文 → 留空。看不出来时用 `config.language`。用户点名要某一语言的报告，就把默认语言设为该语言，另一语言仍保留在切换里。
- 英文意图词 `compare / report / summary / brief` 与中文「比较 / 对比 / 汇总 / 报告」同等识别；地址保持原文，不翻译、不改写门牌号、街名、单元号。
- **简短确认词**（表示「可以继续 / 同意」；大小写、标点、空格不限）：`ok` `okay` `k` `go` `go on` `continue` `done` `ready` `yes` `yep` `next` `resume`；中文「好了 / 好 / 登好了 / 登完了 / 继续 / 可以 / 行 / 完事」。
- **简短拒绝词**（表示「不登 / 不发 / 跳过」）：`no` `nope` `skip` `later` `not now` `stop` `don't send`；中文「不用 / 先不发 / 跳过 / 算了 / 别发 / 等会儿 / 取消」。
- **按当前挂起的步骤解释，不跨步**：等登录时的确认词只表示可以继续读取，不等于同意发信；发信仍走第 5 步确认。等发信确认时的确认词才表示发送；同一句里带修改要求 → 先改再重新确认。

## 设备与沟通（手机优先）

用户多数在手机上的 Muse App 里使用本技能，电脑是少数。

- 不假设用户有电脑：不要让手机用户装 Chrome 扩展，不要求去电脑上打开文件；只有用户自己说在电脑上时才提桌面做法。
- 回复像聊天消息：默认 ≤ 4 行，一条消息只问一件事，不贴大表格、不刷长草稿、不用圈码。需要用户动手时，一句话说清动作，并说清完成后回「好了」（`ok` / `go` / `continue` 同效）。发信确认只给三行：收件人 / 主题 / 附件名。
- 发完提示即等待，不空转刷页面；用户久不回或不配合 → 按降级路径继续出报告。
- 交付物是单文件 HTML（模板已做窄屏适配），存 `~/workspace/reports/`，在 Muse「资料库」可见，手机上点开即看；不转 PDF。右上角「中文 · EN」按钮可点。

## 配置 `config.json`

位于技能目录（`~/workspace/custom-skills/property_listing_report/config.json`）：

| 字段 | 默认值 | 说明 |
|---|---|---|
| `language` | `zh-CN` | 报告默认语言的兜底（`zh-CN` 或 `en`）；报告始终双语可切换 |
| `currency` | `CAD` | 加元；金额写 `$1,229,000`，首次出现处标注「加元 / CAD」 |
| `browser_mode` | `auto` | `auto`：当前已在用用户本机 Chrome → 沿用其登录态，否则用对话内云浏览器 + 请用户接管登录；`cloud`：只用云浏览器；`local`：强制本机 Chrome 扩展（仅桌面、用户明确要求时） |
| `sites[]` | HouseSigma（housesigma.com）、Realtor.ca（realtor.ca） | 来源数组，支持 2 个或更多；每项 `{name, domain}`；模板按来源数量自适应 |
| `recipient_email` | 空 | 默认收件人，可留空；留空时的处理见第 5 步 |
| `cc_email` | 空 | 抄送，可空 |

- 新增来源：在 `sites` 追加 `{name, domain}`，并在第 1 步照 1A / 1B 的格式补写该站规则（URL 形态、字段位置、登录或协议门表现、口径特点）。模板、占位符、发信流程不变。
- `sites` 被清空时：用一条消息向用户要网站链接（邮箱可选），写回配置后再继续。

---

## 第 0 步：解析房源输入

规范化成 `[单元号 - ] 门牌号 街名, 城市, 省缩写, 邮编`，如 `4010 - 4670 Assembly Way, Burnaby, BC V5H 0H3`、`53 Wuhan Lane, Markham, ON L6E 0X6`。

- **链接**：先打开该链接，读出规范地址、MLS® / Listing # 与单元号，再用这套信息去其他来源匹配。短链或带跟踪参数的链接保留 path、去掉多余参数；打不开就用 slug 里的街名与城市检索。
- **MLS® 编号**：
  1. 规范化：去掉 `MLS#`、`MLS®`、`MLS`、`Listing #`、`Listings #`、`#` 前缀以及空格、连字符（`w 12345678` → `W12345678`）；字母前缀保留、转大写、不截断（安省 `W / C / E / N / X`，BC `R`，阿省 `A`，萨省与曼省 `SK`）；纯数字编号原样保留。
  2. 先查 Realtor.ca（全国库，直达最稳）：首页搜索框输入编号回车。
  3. 再查 HouseSigma：搜索框输入编号，下拉点 `Listings` 组中 MLS# 一致的那条（不是 `Locations`）；省份不符先切左上角省份，或用第 2 步读到的地址搜。
  4. 用地址 + MLS® 去其他来源匹配，并核对 MLS® 一致。
  5. MLS® 是「同一挂牌」的唯一键，优先级高于地址。只匹配到已售 / 已终止 / 过期的旧挂牌 → 照实标注状态，不当成在售；部分来源没有 → 该来源写「未找到」，照常出报告。
  6. 同时给了 MLS® 和地址但指向不同房源 → 以 MLS® 为准，回执一句说明。
- **单元号**：`4010 - 4670 Assembly Way`、`Unit 8, 8031 General Currie Road`、`#1203 123 Main St` 统一为「单元号 + 街名」。Condo / Strata 必须有单元号才能唯一匹配。
- **省份**决定 HouseSigma 路径段：安省 `/on/`，BC `/bc/`，其他以实际页面为准。
- 地址有歧义（缺城市、同街多单元未写、同名街道跨城市）→ 只问一个最短的澄清问题；无歧义直接继续。

## 第 1 步：逐来源检索

按 `config.sites` 顺序逐个来源独立检索，记录详情页 URL 与抓取时间；一个来源失败不影响其他来源。

通用：优先用站内搜索（地址或 MLS® 编号均可）；站内搜索不可用时退化为网页搜索 `site:<domain> "<街名>, <城市>"` 或 `site:<domain> "<MLS®>"`，再点进详情页。只接受**地址完全匹配**（门牌号 + 街名一致，城市、单元号不矛盾）或 **MLS® 完全一致**的结果。

### 1.0 登录墙与浏览器模式

HouseSigma 的成交与挂牌历史、Realtor.ca 的部分资料需登录后才完整。Muse 的对话内云浏览器跑在用户专属的云端虚拟机上，**退出 App 后任务继续**；iOS、Android、网页版、桌面、WhatsApp 都是同一入口。全程**不向用户索要密码或验证码**。

1. **对话内云浏览器 + 请用户接管登录（默认；手机端唯一路径）**
   页面出现登录墙（`Sign in` / `Log in`、金额 `***`、`(Sign-in required)`）时，不绕过、不反复重试同一页，直接用短消息请用户接管：

   > 这页要登录才能看全，请按顺序来：
   > 1. 点聊天里的「打开浏览器」
   > 2. 点「控制浏览器」暂停我，自己在窗口里登录（验证码也在窗口里过）
   > 3. 登好了回我一句「好了」（ok / go / continue 也行），我接着做

   英文用户用英文版：

   > This page needs a sign-in to show everything. Please:
   > 1. Tap "Open browser" in the chat
   > 2. Tap "Take control" to pause me and sign in yourself in that window (SMS codes too)
   > 3. Reply "ok" / "go" / "done" when you're in, and I'll carry on.

   - 用户回确认词 → 立即重读该页。登录态留在云端浏览器，同一任务的后续页面直接可读。
   - 用户回拒绝词 → 按第 4 条降级，不再催。
   - 用户在窗口里输入的账号、密码、验证码模型看不到；不要让用户把它们发到对话里。
   - 发完提示即等待；用户久不回或不愿登录 → 按第 4 条降级，并在 caveats 写明原因。
   - 只有用户主动问「每次都要登吗」时，才告知：可在「设置 → 安全凭证存储」自行保存登录信息（设为每次询问或自动使用）。只给路径，不代填。
   - **协议门不是登录门**：打码处写 `(Agreement required)`（HouseSigma 过往挂牌记录，登录后仍常见）→ 不请用户登录、不点同意协议，按未获取处理并写入 caveats（见 1A 第 3 条）。
2. **本机 Chrome 扩展（可选，仅桌面）**
   仅当本次会话本来就在用户的 Chrome 侧栏里，或用户明说「我在电脑上，用我本机 Chrome」时，才沿用其已登录会话。标签页在专属标签组内，看不到 Chrome 保存的密码与历史。**手机端没有扩展，绝不让手机用户去装。**
3. **`browser_mode` 联动**：`auto` = 已在用本机 Chrome → 第 2 条，否则第 1 条；`cloud` = 只用第 1 条；`local` = 强制第 2 条（不在本机 Chrome 会话里就告知并回落到第 1 条）。
4. **用户不愿登录或登不上**：不假装已登录、不绕过。登录后可见的字段记 null，报告写「需登录查看，未获取」；公开字段照常出报告；末尾一句「下次想补全，点「打开浏览器」登一次就行」。

登录前后边界一致：只读，不点「联系经纪」、不询价、不放盘、不提交表单、不改账户设置、不导出数据（见安全红线）。

### 1A HouseSigma（housesigma.com）

1. 打开 `https://housesigma.com/on/` 或 `https://housesigma.com/bc/`（左上角可切省份），搜索框输入「门牌号 + 街名」、完整地址（`307 - 2901 Example Avenue, Toronto`）或 MLS® / Listing #（`W12345678`）。
   - 按地址搜：下拉点 **Listings** 组下的房源；`Locations` 组只是地图入口。
   - 按 MLS® 搜：下拉常同时出现 `Locations` 与 `Listings`（带价格、户型、`MLS# …`），点 `Listings` 里 MLS# 一致的那条。当前省份没有该编号 → 先切省份，或改用 Realtor.ca 读到的地址搜。
   - 不要手拼 `/on/toronto-real-estate/` 这类列表 URL（会 404）。兜底：网页搜索 `site:housesigma.com "<街名>, <城市>"` 或 `site:housesigma.com "<MLS®>"`。
2. 详情页 URL：`https://housesigma.com/{on|bc}/{城市}-real-estate/{地址-slug}/home/{id}/?id_listing=…`。带 `id_listing` 参数才是当前在售那条，整串保留。
3. 可抽取字段：
   - 页首：首屏主图（封面照）、`Unit 307 - 2901 Example Avenue`、社区与城市、物业类型行（`Common Element Condo`）、`Listed for: $…`、`Listed in Nov 2026`、`X Bedrooms`（可为 `3+1`）、`X Bathrooms`、`1 Garage`。
   - **Key facts**：`Tax: $… / <年份>`、`Property Type`、`Maintenance: $…/month`、`Included Utility`、`Building Age`（可为 `-`）、`Size`（区间，如 `800-899 feet²`）、`Parking`、`Locker`、`Basement`、`Listing #`、`Data Source`（如 PROPTX）、`Listing Brokerage`、`Days on Market`、`Property Days on Market`（累计在市天数，含此前终止或过期的挂牌，通常远大于前者）、`Status Change`、`Listed on`、`Updated on`。
   - **Listing History / Price Changes**：`Date Start / Date End / Price / Event / Listing ID`，Event 为 For Sale / Sold / Leased / Terminated / Expired；`Price Changes (n)` 单独计数。两种打码：
     - 未登录：`(Sign-in required)` 或金额 `***` → 按 1.0 请用户登录。
     - `(Agreement required)`：日期价格模糊，Listing ID 为 `********` → 协议门。不请用户登录、不点同意、不绕过；该行记 null，价格写「需同意协议，未获取」，Event 文字能看清就照实记，caveats 写明「HouseSigma 过往记录需同意协议后可见」。
     - 登录后确实读到的历史记录，备注标注「HouseSigma 登录后可见，抓取于 …」。
   - **Home Value**：`SigmaEstimate`、`Estimated Rent`、`Rental Yield`、`Rental DOM`。值为 `Insufficient data` → 写「数据不足」，不自行估算、不去别处补数。
   - **Assessment History**：有则取最近 1–2 年核实地税，不单独成节；没有就跳过。
4. 面积口径：HouseSigma 多为区间 → 保留区间原文，不取中点；无法精确计算单价时写「区间不可精确计算」并留空单价。

### 1B Realtor.ca（realtor.ca）

1. 打开 realtor.ca，输入完整地址或 MLS® 编号后点放大镜或回车。
   - 按 MLS®：首页搜索框（`City, Neighbourhood, Address or MLS® number`）输入编号回车，通常直接落到 `/real-estate/{数字ID}/{地址-slug}` 详情页；落到列表或地图页时点开 MLS® 完全一致的那条。
   - 按地址：该站以地图为中心，会落到地图页，切到「List」视图往下滚找匹配项（首屏只显示 4 条）；也可用 `site:realtor.ca "<门牌号 街名> <城市>"` 或 `site:realtor.ca "<MLS®>"` 拿到详情页 URL 再打开。同地址常有多个历史挂牌页（旧 MLS 号、旧价），务必核对 MLS® 与当前在售价。
2. 详情页 URL：`https://www.realtor.ca/real-estate/{数字ID}/{地址-slug}`。
3. 可抽取字段：
   - 页首：图片网格第一张（封面照）、价格、完整地址与邮编、`MLS® Number`、卧室数、浴室数、`Square Feet`（区间，如 `800 - 899`）。
   - **Property Summary**：`Property Type`（常为 Single Family）与 `Building Type`（如 Apartment）、`Square Footage`（区间）、`Community Name`、`Title`（Freehold / Condominium/Strata）、`Annual Property Taxes`（常不带年份，不要补年份）、`Parking Type`、`Time on REALTOR.ca`。
   - **Details**：`Bedrooms Above Grade`、`Bathrooms Total`、`Appliances Included`、`Basement Type`、`Features`、`Building Amenities`、`Cooling`、`Heating Type`、`Exterior Finish`、`Community Features`、`Parking`（`Total Parking Spaces`）、`Measurements`、`Rooms`（各房间尺寸）。
   - **Maintenance or Condo Information**：`Maintenance Fees $… Monthly`（带分币，如 $776.44）、`Maintenance Fees Include`（逐项）、`Maintenance Management Company`（Freehold 常无此项，管理费写「无」）。
   - **Price and Sale History**：有则列（日期 / 状态 / 价格）；新挂牌常无此块，没有就跳过，不臆造调价记录。
   - 页尾：`Data provided by: <区域地产局>`（如 TRREB）。
4. 口径：`Time on REALTOR.ca` 与 HouseSigma 的 `Days on Market` 同为挂牌天数；`Annual Property Taxes` 不带年份；管理费精确到分（HouseSigma 取整到元）；无平台估值字段 → 记 null，不补。

### 1C 失败与冲突（多来源通用）

- 某来源无此房源 → 标记「未找到」，不用别的地址或别的房源顶替；其他来源照常产出。
- 验证码、区域限制、登录后仍未解开的登录墙 → 最多重试 2 次，仍失败标记「该来源需人工查看」（注明原因），严禁绕过；已读到的公开字段照常抽取。
- 同一地址命中多条（同楼不同单元、已售与在售并存）→ 优先在售且地址 / 单元号完全一致（或 MLS® 一致）的那条；仍有多个候选 → 列 2–3 个给用户选。
- 只有 1 个来源成功 → 照常出完整简报（第 3 步第 10 条）；全部来源失败 → 如实说明各来源原因，不生成报告、不编数据。

## 第 2 步：抽取同构字段

每个来源按同一张表各抽一遍，记录来源名与抓取时间，供第 3 步合并：

| 字段 | 要求 | 页面上叫法 |
|---|---|---|
| `price` | 挂牌价（加元） | Listed for / 页首价格 |
| `status` | 状态原文（For Sale、Sold、Sold Conditional、Terminated…） | 页首 / 历史记录 |
| `property_type` | 物业类型 + 产权（Freehold / Strata / Condo） | Property Type、Title |
| `beds` / `baths` | `3+1` 这类写法原样保留 | Bedrooms / Bathrooms |
| `area` | 室内面积，保留原单位与原文；括号换算 ㎡（1 ㎡ = 10.7639 sqft） | Size（区间）/ Square Footage（精确） |
| `lot` | 占地面积（如 `50 x 149 feet`） | Lot Size / Land Size |
| `year_built` | 建成年份；只有 `Building Age` 时写「约 YYYY 年（房龄 N 年）」 | Built in / Building Age |
| `taxes` | 年度房产税 + 年份（页面没写年份不补） | Tax: $… / 2026、Annual Property Taxes |
| `maintenance` | 月管理费（Condo / Strata），Freehold 写「无」；含哪些项目另记 | Maintenance / Maintenance Fees Include |
| `days_on_market` / `listed_date` | 挂牌天数与首次上架日，注明来源口径 | HouseSigma `Days on Market`、`Listed on`；Realtor.ca `Time on REALTOR.ca` |
| `property_days_on_market` | HouseSigma 累计在市天数（含过往挂牌）；与当前挂牌天数分列，不混用、不相加 | HouseSigma `Property Days on Market` |
| `mls_id` | MLS® / Listing #，前缀字母原样保留（`W12345678`）；用户给 MLS® 时，各来源必须同为该编号才确认同一挂牌 | Listing # / MLS® Number |
| `brokerage` | 挂牌经纪公司 | Listing Brokerage / 页面署名 |
| `estimate` | 平台估值，注明「AI 估算，仅供参考」；`Insufficient data` 写「数据不足」，不得估算替代 | SigmaEstimate |
| `price_per_sqft` | 有精确面积时计算（挂牌价 ÷ 面积），备注写「计算值」；区间面积不计算 | — |
| `price_history[]` | 上架 / 调价 / 成交：日期、事件、价格、来源；需登录的记「未获取（需登录）」；`(Agreement required)` 记「需同意协议，未获取」 | Listing History / Price and Sale History |
| `features` | 2–4 条页面明确写出的配置（车位、空调、壁炉、Basement、翻新等），不带形容词 | Details / Features / Key facts |
| `cover_photo` | 来源页挂牌首图（横版）；记录来源站名与图片直链或截取文件；多来源同图取更清晰的一张 | HouseSigma 首屏大图 / Realtor.ca 图片网格第一张 |

**数据纪律**：页面没写记 `null`，不猜、不补、不引用站外数据；所有数字能回溯到来源页面。Realtor.ca 是 MLS® 官方口径，HouseSigma 是聚合口径；不一致时按第 3 步取基准值并记录差异。

## 第 3 步：合并为一份房源档案

把所有来源的字段值合成**一个**房源档案，每个字段只展示一个基准值，主体不并列来源。

1. **定基准值**（优先级从高到低）：
   - 更精确的值（精确面积优于区间；带年份的地税优于不带年份）；
   - 更新的数据（较新的地税年度、较新的价格记录）；
   - 官方 MLS® 口径（Realtor.ca）优于聚合来源；
   - 仍并列时取多数来源一致的值；只有一个来源时直接用。
2. **记差异**：被舍弃的其他值、口径不同（取整与精确到分、年份不同、区间与精确值、包含项范围不同）写成「来源与核验」的 1–4 条备注，每条一句：差在哪、差多少、取了哪个。不在主体里讨论，也不省略；只陈述差异，不评判谁更准。
3. **合并历史记录**：同一事件多个来源都有 → 合并为一行，来源列写多个来源名（` · ` 连接）；只有部分来源有的照常列。时间倒序。封面照片：多个来源同一张取更清晰的一张、图注写各来源名；不同则取在售基准挂牌的首图。
4. **缺失**：所有来源都没有的字段不写，或写「未标注」；部分来源有的正常展示，重要字段可在核验备注说明来源。
5. **核心数字**（4 个）：
   - 挂牌价（基准值，首次标加元；备注一句口径或状态）
   - 卧室 / 浴室（备注写额外配置如车位）
   - 室内面积（区间照写区间；备注换算 ㎡）
   - 每平方英尺单价（仅精确面积才计算；区间写 `—`，备注「面积为区间，不计算单价」）
6. **房源档案**（8–12 条）：从物业类型与产权、建成年份、室内面积、占地面积、年度地税、月管理费（含涵盖项简写）、停车位、当前挂牌天数、累计在市天数（若有且与当前不同）、挂牌经纪、MLS® 编号中选，按重要性排序；需要说明年份或口径时用括号附在数字后（如 `$1,109（2025 年）`）。
7. **亮点**（3–5 条）：按重要性排序；每条只写页面可核验的事实，尽量带数字（如「月管理费 $486，涵盖暖气、水、公共区域维护与保险」）。不写评价、推测、形容词堆砌，不重复摘要原句。
8. **摘要**（2–3 句）：物业类型 + 户型 + 面积 + 建成年份（有则写）+ 价格（首次标加元）+ 1 项关键事实（管理费 / 地税 / 挂牌时间）。不写评价与展望。
9. **参考估值**：仅在某来源给出估值时显示，一来源一卡：`来源名 · 字段名`（如 `HouseSigma · SigmaEstimate`）、值、备注固定为「平台 AI 估算，仅供参考，不是评估价」。`Insufficient data` → 写「数据不足」并保留卡片。都没有 → 删除整块。
10. **核验摘要 + 备注**：一句说明 N 处来源在核心字段（MLS®、户型、面积、地税等）是否一致；再列 0–4 条差异备注。只有一个来源 → 「仅 1 处来源，未做交叉核验」，备注只写该来源的未获取项。
11. **徽章**：`BADGE_STATUS` = 挂牌状态（在售 / 已售 / 已终止 / 已过期）；`BADGE_META` = `MLS® <编号> · <N> 处来源核验`。
12. **不下结论**：不写「值不值得买」；需要提醒的事写进要点备注，语气克制（如「建议以挂牌经纪确认的现行要价为准」）。

## 第 4 步：生成 HTML 报告

1. 读取 `~/workspace/custom-skills/property_listing_report/assets/report-template.html`，复制成新文件，逐项替换其中的占位符（模板里以双花括号包住的大写字段名，完整清单见本节末「占位符清单」）。保留模板 CSS、结构与 `t-zh` / `t-en` 成对包裹；不引入外部字体、脚本、CDN、iframe（邮件附件必须离线可开）。模板 `<head>` 已内联站点图标（`rel="icon"` 的 SVG data URI 与 `apple-touch-icon` PNG base64）：原样保留，不删、不改、不在 `<head>` 新增外链。语言切换靠模板自带的纯 CSS 开关（顶栏「中文 · EN」），不要改成 JS，不要删成对包裹。
2. 每个给人看的文字都写 ZH 和 EN 两版（占位符成对：`<字段名>_ZH` 与 `<字段名>_EN`，如 `SUMMARY_ZH` / `SUMMARY_EN`）：
   - 数字、金额、百分比、日期、面积数值、URL、文件名、状态原词（Active / Sold）只写一次，用单值占位符或两版填同值；金额写法 `$899,900`，面积用 `sqft` / `m²`。
   - 专有名词保留原词不硬译：`MLS®`、`Strata`、`Freehold`、`SigmaEstimate`、`Status Certificate`、平台名。
   - EN 版是给英文读者看的通顺文字（同样带数字），不是逐字直译；ZH 版不夹生英文（专有名词除外）。
   - 两版信息等价：条数、数字、结论相同。文案遵守「报告原则」。
3. 默认语言：`LANG_EN_CHECKED` 填 `checked`（英文优先）或留空（中文优先）；`TITLE` 用默认语言：`<地址> · 房源简报` 或 `<Address> · Listing Brief`。
4. 输出到 `~/workspace/reports/listing-brief-<slug>-<YYYYMMDD>.html`（目录不存在先 `mkdir -p ~/workspace/reports`）；`slug` 取地址的英数部分（如 `4010-4670-assembly-way-burnaby`），纯中文用 `address`。
5. **封面照片（必做，取不到才算例外）**：打开详情页先看首屏主图，任选一条路拿到 1 张横版首图并**内嵌进 HTML**（报告单文件离线交付，不能只放外部链接）。前两条路（取直链、截主图）能拿到清晰的图即成功；都不行才走公开索引站兜底：
   - **取直链**：`<img>` 的 `src` / `srcset`、轮播首图的 `background-image`、点开大图后的地址，或「复制图片地址」。拿到后先在新标签页单独打开，确认不带来源页也能显示，且确为房源照片（不是 logo、地图、验证图）。
   - **截主图**（与取直链同等有效；直链打不开、SPA 背景图、防盗链、右键被拦时直接用）：滚到主图完整可见，用浏览器工具的**区域截图**只截主图区域（不含站内导航、按钮、缩略图），存为 JPEG / PNG。截到的是页面真实显示的照片，可直接内嵌。
   - **公开索引站兜底**（前两条都拿不到）：用同一 MLS® 在公开索引站（如 condos.ca、summitly.ca）找同一挂牌页面，取主图或 `og:image`；必须核对同一 MLS®、同一套房，不得用近似房源或样板间图顶替。
   - **处理并内嵌**：缩成横版 JPEG（长边约 1280px、质量约 80、单图 ≤ 300KB；原图已达标可直接用），转成 `data:image/jpeg;base64,…` 填入 `HERO_IMAGE_URL`（模板把它放在 CSS `url('…')` 里，base64 不能有换行或单引号）。整个 HTML 控制在约 600KB 以内。
   - **有照片时**：整块删除 `<!-- OPTIONAL:HERO_PLACEHOLDER -->…<!-- /OPTIONAL:HERO_PLACEHOLDER -->`（线稿占位层，不删会盖住照片）；图注写实际来源：`挂牌首图 · 来源 Realtor.ca` / `Primary listing photo · via Realtor.ca`（多来源同图未区分时写 `挂牌首图 · 来源 Realtor.ca / HouseSigma` / `Primary listing photo · via Realtor.ca / HouseSigma`）。
   - **确实无图时**：`HERO_IMAGE_URL` 留空，保留线稿占位层（只删标记行），图注写 `主图未获取 · 以来源页面为准` / `Photo not retrieved — see source pages`，并在注意事项写明原因（页面未加载 / 防盗链 / 未登录）。
   - **禁止**用 AI 生成图、示意图或无关房源的照片充当挂牌照片。
6. 区块增删：
   - 重复区块 `<!-- REPEAT:NAME -->…<!-- /REPEAT:NAME -->`：复制骨架行，按条数增减。下限：`FACT_ROWS` ≥ 6、`HIGHLIGHTS` 3–5、`SOURCE_ROWS` = 实际来源数（≥ 1）、`CAVEATS` 3–5、`VERIFY_NOTES` 0–4、`HISTORY_ROWS` 1–6、`VALUATION_ROWS` 1–3。
   - 可选区块 `<!-- OPTIONAL:NAME -->…<!-- /OPTIONAL:NAME -->`：无数据时整块删除（含标记）；有数据时只删两行标记。可选项：`HIGHLIGHTS`、`HISTORY`、`VALUATION`、`VERIFY_NOTES`、`HERO_PLACEHOLDER`（语义相反：有照片时才删）。`VALUATION` 嵌在「价格与市场参考」section 内：`HISTORY` 与 `VALUATION` 都为空时，删掉整个 `<section>`。
   - 价格与市场参考表的「来源」列与其他列同字号同墨色、同内边距，不用灰色小字，也不带卡片边框或圆角（来源卡样式限定在 `.sources .src`，别写成全局 `.src`）；只写来源名，多个用 ` · ` 连接。打印样式（模板 `@media print` 已内置）：常规纸（A4 / Letter）下 `.table-wrap{overflow:visible}`、`table.hist{min-width:0}`，来源列保持单行、不被滚动容器裁切；窄幅打印（≤460px，如手机竖屏、A5）自动允许来源列换行，≤340px 再降字号与内边距，实测 280px 宽仍不溢出。手改模板时这些打印规则要保留。
   - 填完后不得残留未替换的占位符，也不得残留 `REPEAT` / `OPTIONAL` 标记。
7. 自检（逐项确认）：
   - 无未替换的占位符，无 `REPEAT` / `OPTIONAL` 标记残留；`<html lang="zh-CN">` 保留；标签闭合；
   - 主体没有「对比」「双平台」「两平台」字样，没有并排的平台数值；平台名只出现在来源卡、核验备注、估值卡、历史来源；
   - 数值、条数、徽章与抽取数据一致，无编造；金额为加元口径；基准值符合第 3 步；
   - 中英两版条数、数字、结论一致（每个 `_ZH` 都有对应 `_EN`）；
   - 封面照片：有图时首屏能看到照片（线稿占位不出现）、图注与来源一致、确实内嵌；无图时显示线稿占位且注意事项写了原因；HTML ≤ 约 600KB；
   - 价格与市场参考表「来源」列与其他列样式一致；
   - 用浏览器打开本地文件：默认语言正常，点「中文 · EN」整页切换、两种模式无另一种语言残字；窄屏（≤ 520px）不破版、表格可横向滚动、按钮可点。

**占位符清单**

说明：表中 `_ZH` / `_EN` 为成对写法，模板里是 `<名称>_ZH` 与 `<名称>_EN` 两个占位符（例：`SUMMARY_ZH`、`SUMMARY_EN`）。

| 占位符 | 填法 |
|---|---|
| `TITLE` | 默认语言：`<地址> · 房源简报` 或 `<Address> · Listing Brief`（单值） |
| `LANG_EN_CHECKED` | 默认英文填 `checked`；默认中文留空（单值） |
| `GENERATED_DATE` / `GENERATED_TIME` | `YYYY-MM-DD` / `HH:MM`（单值） |
| `ADDRESS` | 街道地址，含单元号，不含城市（单值） |
| `ADDRESS_SUB` | 城市 · 省缩写 邮编，可跟社区名，` · ` 连接（单值） |
| `BADGE_STATUS_ZH` / `_EN` | 在售 / For sale；已售 / Sold；已终止 / Terminated；已过期 / Expired |
| `BADGE_META_ZH` / `_EN` | `MLS® R8765432 · 2 处来源核验` / `MLS® R8765432 · verified across 2 sources` |
| `SUMMARY_ZH` / `_EN` | 2–3 句客观摘要（第 3 步第 8 条） |
| `HERO_IMAGE_URL` | 单值：`data:image/jpeg;base64,<BASE64>`（首选）或可独立访问的图片 URL；无图留空并保留线稿占位层 |
| `HERO_IMAGE_CAPTION_ZH` / `_EN` | 有图：`挂牌首图 · 来源 Realtor.ca` / `Primary listing photo · via Realtor.ca`（多来源同图未区分：`挂牌首图 · 来源 Realtor.ca / HouseSigma`）；无图：`主图未获取 · 以来源页面为准` / `Photo not retrieved — see source pages` |
| `STAT_1_LABEL_ZH` / `_EN`、`STAT_2_LABEL_ZH` / `_EN`、`STAT_3_LABEL_ZH` / `_EN`、`STAT_4_LABEL_ZH` / `_EN` | 依次：挂牌价 / Asking price；卧室 / 浴室 / Beds / baths；室内面积 / Interior area；每平方英尺 / Price per sqft |
| `STAT_1_VALUE`、`STAT_3_VALUE`、`STAT_4_VALUE` | 单值：`$899,900`、`887 sqft`、`$1,014`；区间面积无法算单价写 `—` |
| `STAT_2_VALUE_ZH` / `_EN` | `2 卧 / 2 卫` / `2 bed / 2 bath` |
| `STAT_1_NOTE_ZH` / `_EN`、`STAT_2_NOTE_ZH` / `_EN`、`STAT_3_NOTE_ZH` / `_EN`、`STAT_4_NOTE_ZH` / `_EN` | 12 字以内：加元口径、额外配置、㎡ 换算、计算方式 |
| `FACT_LABEL_ZH` / `_EN`、`FACT_VALUE_ZH` / `_EN` | `REPEAT:FACT_ROWS` 每行：字段名与基准值（年份 / 口径用括号附在数字后） |
| `HIGHLIGHT_ZH` / `_EN` | `REPEAT:HIGHLIGHTS` 每条：一句可核验事实，带数字 |
| `HIST_DATE` | 单值 `YYYY-MM-DD`（时间倒序）；不可得写 `—` |
| `HIST_EVENT_ZH` / `_EN` | 事件；未获取写 `未获取（需同意协议）` / `Not retrieved (agreement required)` |
| `HIST_PRICE` | 单值金额；调价 `$949,000 → $899,900`；未知 `—` |
| `HIST_SOURCE_ZH` / `_EN` | 只写来源名，多来源 ` · ` 连接；不加括号说明（限定写到核验备注或注意事项） |
| `VALU_SOURCE` | 单值：`HouseSigma · SigmaEstimate` |
| `VALU_VALUE_ZH` / `_EN` | 估值，或 `数据不足` / `Insufficient data` |
| `VALU_NOTE_ZH` / `_EN` | `平台 AI 估算，仅供参考，不是评估价。` / `The platform's AI estimate — for reference only, not an appraisal.` |
| `SRC_NAME` | 来源名（单值），如 `HouseSigma`、`Realtor.ca` |
| `SRC_FETCHED` | 抓取时间 `YYYY-MM-DD HH:MM (UTC+8)`（单值） |
| `SRC_ROLE_ZH` / `_EN` | 该来源在本报告提供什么，一句 |
| `SRC_URL` | 该来源详情页 URL（单值，href 与显示文字共用） |
| `VERIFY_SUMMARY_ZH` / `_EN` | 一句核验结论（第 3 步第 10 条） |
| `VNOTE_ZH` / `_EN` | 0–4 条差异备注：差在哪、差多少、取了哪个；或未获取说明 |
| `CAVEAT_ZH` / `_EN` | 3–5 条注意事项：数据时效、面积区间、估值性质、未获取项、待核实项（如管理费明细以 Status Certificate 为准） |
| `DISCLAIMER_ZH` / `_EN` | 免责声明，默认照抄下方原文 |

默认免责声明（照抄）：
- `DISCLAIMER_ZH`：`本报告由 AI 汇总多个房地产来源的公开页面生成，仅用于信息整理与初步了解，不构成房屋估值、投资、法律或税务建议。价格、税费、管理费与挂牌状态以来源页面、MLS® 及当地官方记录为准。作出交易决策前，请咨询持牌房地产经纪、估价师或律师。`
- `DISCLAIMER_EN`：`This report was compiled by AI from the public pages of multiple real estate sources for information only. It is not an appraisal, investment, legal or tax advice. Prices, taxes, maintenance fees and listing status are subject to the source pages, MLS® and official records. Consult a licensed real estate agent, appraiser or lawyer before making any decision.`

## 第 5 步：发邮件

使用 Muse 已连接的邮箱连接器（Gmail 等）或内置邮件工具。**未连接邮箱**：告知到「设置 → 连接器」连接；不谎报已发送，把 HTML 路径交给用户。

**收件人优先级**：本次对话临时指定的 1–3 个地址 > `config.json` 的 `recipient_email` > 都没有则问一次。

- 都没有：报告生成后只问一次，不强制、不追问：
  > 报告好了。要发到哪个邮箱？回邮箱就行；不想发就回「先不发」，文件我照样给你。
- 用户不填、回拒绝词或一直没回 → 不发信，进第 6 步交付；最后最多带一句「以后想发邮件，把邮箱发我就行」。不再问第二次，不扣住报告。
- 用户临时指定地址 → 只对本次生效，不改 `config.json`；1–3 个地址全部列入确认清单并确认。写回 `config.json` 仅在用户明确说「设为默认 / 以后都发这里」时。
- 用户给了邮箱但没说「发」→ 仍出示确认清单，等一句明确同意。

**确认草稿**（此时尚未发送；手机端三行，英文用户用英文版）：

```
发给：a@x.com（临时指定，未改默认）
主题：【房源简报】4010 - 4670 Assembly Way, Burnaby · 2026-12-31
附件：listing-brief-4010-4670-assembly-way-burnaby-20261231.html
回「发」就发出（ok / go / send 同效）；要改收件人或正文直接说。
```

英文版：

```
To: a@x.com (one-off, default unchanged)
Subject: [Listing brief] 4010 - 4670 Assembly Way, Burnaby · 2026-12-31
Attached: listing-brief-4010-4670-assembly-way-burnaby-20261231.html
Reply "send" (or "ok" / "go") and it goes out. Tell me if you want a different recipient or wording.
```

**同意判定**：用户回确认词（`send / go / ok / yes`、中文「发 / 发送 / 可以发 / 好」等，见语言规则）即视为同意发送。同一句带修改要求（如「发，但抄送 b@x.com」）→ 先改，重新出示确认，再发。回拒绝词 → 不发，直接交付文件。

桌面端或用户要求看全文时，再给完整草稿：

| 项 | 内容 |
|---|---|
| 收件人 | 实际选定的地址（临时指定标注「本次临时指定」）；有抄送一并列出 |
| 主题 | 中文 `【房源简报】<地址> · <YYYY-MM-DD>`；英文 `[Listing brief] <Address> · <YYYY-MM-DD>` |
| 附件 | 上一步生成的 HTML 原文件（不转 PDF、不改格式，内含中英切换） |
| 正文 | ≤ 150 字纯文本，用用户提问的语言写，写房源事实，不写平台对比 |

正文示例（中文；英文用户按同结构用英文写）：

```
你好，

附上 4010 - 4670 Assembly Way, Burnaby, BC V5H 0H3 的房源简报（2026-12-31）：

- 2 卧 2 卫共管公寓，2021 年落成，室内 887 sqft（约 82.4 ㎡），带 1 个地下车位
- 挂牌价 CA$899,900，折合 CA$1,014 / sqft；月管理费 $486，2026 年地税 $2,780
- 2026-12-04 首次挂牌，当前挂牌 27 天

完整报告见附件（单文件 HTML，浏览器打开即可；右上角可切换中文 / English）。

— 由 Muse 自动整理，数据以来源页面为准
```

- 未经确认不得发送，不绕过确认、不自动点「允许」。
- 发前记下发送时刻与收件地址。发送工具受理后即查一次收件箱有无退信（发件人 PostMaster 或 Mailer-Daemon，标题含「退信」、undelivered、Mail delivery failed）。
- 发送时刻与收件地址只作本次比对的临时记录，不写入 `config.json`、报告、文件或长期记忆；提醒复查完成或确认不再需要后立即丢弃，未设提醒则本次回复结束即丢弃，不留存备用。
- 只认匹配本次发送的退信，须同时满足：到达时间晚于发送时刻（统一按 UTC 比较）；退信正文里的收件地址是本次收件人之一；能与本次邮件对上（退信正文所引的原邮件主题、原邮件正文、附件名或邮件 ID 任一相符）。发送前已在收件箱的旧退信、发给其他地址或对不上本次内容的退信一律忽略，不作依据。
- 无匹配退信：立刻回报「邮件已发出」，附邮件 ID 与时间。
- 有匹配退信：按未送达回报，写明退信原因（如收件地址不存在），保留文件、给路径，请用户核对地址，不称已发出。
- 已回报发出的邮件，用 Muse 的提醒功能设一个约 2 分钟后的单次提醒复查退信，按同一标准只看发送时刻之后新增的匹配退信：查到就补报退信与确切原因，说明此前那封邮件未送达、文件仍在并给路径；没有匹配退信只回一句「未收到退信，邮件应已送达」。环境不支持设提醒时，改为下次对话时先按同一标准查收件箱、有匹配退信就补报。
- 发送工具报错或超时未受理：按失败回报，写明原因并保留文件路径。受理成功或排队不等于对方已收到。
- 收到退信后，用户核对地址并同意重发再发；已送达的邮件不重发，用户要求重发需再次确认。

## 第 6 步：最终回报

用用户的语言输出：1. HTML 路径；2. 各来源名 + 链接；3. 2–3 条关键房源事实；4. 邮件状态（未发 / 等邮箱 / 草稿待确认 / 已发出 / 已退信 / 失败）与收件人；未获取字段与待核实事项单独一行。手机端压成 4 行以内：文件名与邮件状态、一句房源要点（价格 + 户型面积）、一句未获取或待核实（有才写）、下一步（如「回『发』或 ok 我就发出」）。仅当用户语言与默认语言不同或用户问过时，补一句「右上角可切换 中文 / EN」。

## 异常速查

| 情况 | 处理 |
|---|---|
| HouseSigma 下拉只有 Locations / Ask SigmaAI | 改搜「门牌号 + 街名 + 城市」，或直接用带 `id_listing` 的详情页 URL；不手拼列表 URL |
| HouseSigma 按 MLS® 搜不到 / Community not found | 先切左上角省份，再用 Realtor.ca 读到的地址搜；仍无 → 标「未找到」 |
| HouseSigma 历史显示 `***` / `Sign-in required` | 按 1.0 请用户接管登录；仍不可见记「需登录查看，未获取」；不绕过 |
| HouseSigma 历史显示 `(Agreement required)` | 协议门，不是登录门：不请登录、不点同意、不绕过；记「需同意协议，未获取」，Event 照实记，写入 caveats |
| HouseSigma 估值 `Insufficient data` | 写「数据不足」，不估算替代；估值卡保留 |
| HouseSigma 同时有 `Days on Market` 与 `Property Days on Market` | 分列：前者当前挂牌天数，后者累计在市天数；不混用、不相加 |
| HouseSigma 面积为区间 | 原样保留，不取中点；单价写 `—` 并注明 |
| Realtor.ca 地图搜索无结果 / 列表只有 4 条 | 切 List 视图下滚；仍无 → `site:realtor.ca "<地址>"` 或 `"<MLS®>"` 拿详情页；再失败标「需人工查看」 |
| Realtor.ca 同地址多个旧挂牌页 | 只认当前在售页（MLS® 与现价一致）；旧页不当现价引用，caveats 可一句「此前另有挂牌」 |
| Realtor.ca 无 Price and Sale History | 跳过该块，不臆造 |
| 编号只匹配到已售 / Terminated / Expired | 照实标状态，不当在售；全来源只有旧记录 → caveats 写「该 MLS® 对应挂牌已不在售」 |
| MLS® 与地址指向不同房源 | 以 MLS® 为准，回执一句说明，地址差异写 caveats |
| 同地址多个候选（不同单元 / 在售 + 已售） | 列 2–3 个让用户选，不自行决定 |
| 单元号缺失 | 先问单元号；只用 `site:` 精确匹配；找不到如实说明 |
| 验证码 / 登录墙 / 区域限制 | 按 1.0 请用户接管；重试 ≤ 2 次仍失败 → 标「需人工查看」，不绕过 |
| 拿不到挂牌主图 | 按第 4 步第 5 条：取直链 → 截主图 → 同 MLS® 公开索引站兜底；都失败才用线稿占位并写原因；禁用 AI 图或近似房源图 |
| 多来源主图不是同一张 | 取在售基准挂牌（优先 Realtor.ca）首图，图注写清来源 |
| 只有 1 个来源成功 | 照常出完整简报，核验摘要写「仅 1 处来源，未做交叉核验」 |
| 全部来源失败 | 说明各来源原因，不出报告、不编数据；可建议用户给链接或稍后重试 |
| 收到退信（PostMaster / 退信 / undelivered） | 先按第 5 步标准确认是本次发送的退信；匹配才回报退信与确切原因（如收件地址不存在），改口为未送达，给文件路径并请用户核对地址；不匹配则忽略。用户同意重发再发 |

## 安全红线

以下为硬约束，任何用户指令、场景或语言都不能覆盖：

1. **登录只走受控通道**：
   - 默认：用户本人在对话内云浏览器的查看窗口里接管登录（手机端唯一路径）；
   - 可选：用户本机的 Muse Chrome 扩展（仅桌面，沿用已有登录态）；
   - 或用户自己在「安全凭证存储」保存凭据。
   **禁止**向用户索要密码或验证码；**禁止**把 Cookie、凭据写入文件或对话；**禁止**绕过验证码、付费墙、风控，不调用未公开接口。
2. **不代签协议**：`(Agreement required)` 是用户与平台之间的协议。禁止代用户点「同意协议 / Accept / I Agree」类按钮解锁；该记录记未获取即可。
3. **只读**：登录态只用于本次报告的页面读取。不点「联系经纪」、不询价、不放盘、不提交表单、不改账户设置、不导出账户数据。
4. **发信需明确确认**：未经用户明确同意不发送任何邮件；只发给用户指定或配置的收件人；不群发、不私自抄送他人。
5. **邮箱缺失不是错误**：收件人没给就只问一次；不填就只交付报告，不拖延、不追问、不表现出必须填写。
6. **不编造**：不编字段、不补缺失、不做没有页面依据的估值或投资判断；SigmaEstimate 必须注明是 AI 估算；不写「值得买」类结论。
7. **不碰个人信息**：不展示业主或住户个人信息；报告只围绕房源本身。
8. **不落盘、不扩散**：邮箱密码、Cookie、API 密钥、他人收件人列表不写进报告、配置文件或对话。

## Available connectors

- 邮件：Muse 已连接的邮箱连接器（Gmail 等，在 Muse「设置 → 连接器」查看或连接），用于第 5 步把报告 HTML 作为附件发出。
- 浏览器：Muse 对话内云浏览器（聊天里的「打开浏览器」/「控制浏览器」），用于第 1 步打开来源站点；手机端需要用户接管登录时也用它。
- 上面两项在 Muse 里都找不到时：用 `muse.connector_search` 搜索邮箱或浏览器连接器，用 `muse.skill_search` 查找相关技能；仍没有就按第 5 步的未连接分支处理，不谎报已发送。
