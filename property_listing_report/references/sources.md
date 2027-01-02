# 来源检索与字段表

`SKILL.md` 第 0、1、2 步的细则：各来源的 URL 形态、搜索方式、哪些字段需登录或协议、页面字段位置与口径，以及各来源通用的同构字段表。新增来源时照这里的格式补一节。

## 1. HouseSigma（housesigma.com）

1. 打开 `https://housesigma.com/on/` 或 `https://housesigma.com/bc/`（左上角可切省份），搜索框输入「门牌号 + 街名」、完整地址（`307 - 2901 Example Avenue, Toronto`）或 MLS® / Listing #（`W12345678`）。
   - 按 MLS® 搜：按编号前缀直接进对应省页（`W` / `C` / `E` / `N` / `X` → `/on/`，`R` → `/bc/`，其他前缀以实际页面为准），输入编号后下拉点 `Listings` 组中 MLS# 一致的那条（不是 `Locations`）。
   - 按地址搜：下拉点 `Listings` 组下的房源，`Locations` 只是地图入口。
   - 编号搜不到（如省份不符）：先切左上角省份，或用 Realtor.ca 读到的地址搜；仍无 → 该来源标「未找到」，不影响 Realtor.ca。
   - 不要手拼 `/on/toronto-real-estate/` 这类列表 URL（会 404）。兜底：网页搜索 `site:housesigma.com "<街名>, <城市>"` 或 `site:housesigma.com "<MLS®>"`。
2. 详情页 URL：`https://housesigma.com/{on|bc}/{城市}-real-estate/{地址-slug}/home/{id}/?id_listing=…`。带 `id_listing` 参数才是当前在售那条，整串保留。
3. 可抽取字段：
   - 页首：图片轮播（第 1 张常是社区航拍或带地名标注的概览图，第 2 张常是户型图，之后才是室内实景——封面照按第 5 节挑，不直接用第 1 张）、`Unit 307 - 2901 Example Avenue`、社区与城市、物业类型行（`Common Element Condo`）、`Listed for: $…`、`Listed in Nov 2026`、`X Bedrooms`（可为 `3+1`）、`X Bathrooms`、`1 Garage`。
   - **Key facts**：`Tax: $… / <年份>`、`Property Type`、`Maintenance: $…/month`、`Included Utility`、`Building Age`（可为 `-`）、`Size`（区间，如 `800-899 feet²`）、`Parking`、`Locker`、`Basement`、`Listing #`、`Data Source`（如 PROPTX）、`Listing Brokerage`、`Days on Market`、`Property Days on Market`（累计在市天数，含此前终止或过期的挂牌，通常远大于前者）、`Status Change`、`Listed on`、`Updated on`。
   - **Listing History / Price Changes**：`Date Start / Date End / Price / Event / Listing ID`；Event 为 For Sale / Sold / Leased / Terminated / Expired；`Price Changes (n)` 单独计数。两种打码：
      - 需登录：挂牌历史等字段未登录时显示 `(Sign-in required)` 或金额 `***` → 先把该页切到窗口前台，按 `SKILL.md` 1.0 请用户登录（提示写 HouseSigma、点 HouseSigma 那张浏览器卡片，窗口停在要登录的这页）；用户接管后登完点「Done」（或关掉窗口）交还控制再重读，读完关页；未登录字段记「未获取（需登录）」，公开字段照常。
      - `(Agreement required)`：协议门，不是登录门；HouseSigma 的过往记录（Listing History / Price Changes）、估值等会出现。不绕过、不代点、也不直接记未获取；先把该页切到窗口前台，按 `SKILL.md` 1.0 协议门请用户本人在受控窗口看协议并选同意或拒绝（提示写 HouseSigma、点 HouseSigma 那张浏览器卡片；点「Done」或关掉窗口交还控制）；同意后重读页面，该行照常抽取；拒绝、说看不见协议 / 没有同意按钮、久不回或未处理 → 该行日期与价格写 `—`，事件能看清 Event 原文就照实记、否则写「未获取（需同意协议）」，注意事项写明「HouseSigma 过往记录需同意协议后可见」（用户明确拒绝的写「用户未同意协议」）。
     - 登录后确实读到的历史记录，备注标注「HouseSigma 登录后可见，抓取于 …」。
   - **Home Value**：`SigmaEstimate`、`Estimated Rent`、`Rental Yield`、`Rental DOM`。值为 `Insufficient data` → 写「数据不足」，不自行估算、不去别处补数。
   - **Assessment History**：有则取最近 1–2 年核实地税，不单独成节；没有就跳过。
4. 面积口径：HouseSigma 多为区间 → 保留区间原文，不取中点；无法精确计算单价时写「区间不可精确计算」并留空单价。

## 2. Realtor.ca（realtor.ca）

1. 打开 realtor.ca，输入完整地址或 MLS® 编号后回车。
   - 按 MLS®：首页搜索框输入编号回车，全国库通常直达详情页。
   - 按地址：该站以地图为中心，会落到地图页，切到「List」视图往下滚找匹配项（首屏只显示 4 条）；也可用 `site:realtor.ca "<门牌号 街名> <城市>"` 或 `site:realtor.ca "<MLS®>"` 拿到详情页 URL 再打开。同地址常有多个历史挂牌页（旧 MLS 号、旧价），务必核对 MLS® 与当前在售价。
2. 详情页 URL：`https://www.realtor.ca/real-estate/{数字ID}/{地址-slug}`。
3. 可抽取字段：
   - 页首：图片网格（编号 `_1`、`_2`… 常依次是社区航拍、户型图、室内实景；封面照不要直接用第 1 张，按第 5 节挑；图库照片常见 85–170KB，优先用作封面）、价格、完整地址与邮编、`MLS® Number`、卧室数、浴室数、`Square Feet`（区间，如 `800 - 899`）。
   - **Property Summary**：`Property Type`（常为 Single Family）与 `Building Type`（如 Apartment）、`Square Footage`、`Community Name`、`Title`（Freehold / Condominium/Strata）、`Annual Property Taxes`（常不带年份，不要补年份）、`Parking Type`、`Time on REALTOR.ca`。
   - **Details**：`Bedrooms Above Grade`、`Bathrooms Total`、`Appliances Included`、`Basement Type`、`Features`、`Building Amenities`、`Cooling`、`Heating Type`、`Exterior Finish`、`Community Features`、`Parking`（`Total Parking Spaces`）、`Measurements`、`Rooms`（各房间尺寸）。
   - **Maintenance or Condo Information**：`Maintenance Fees $… Monthly`（带分币，如 $776.44）、`Maintenance Fees Include`（逐项）、`Maintenance Management Company`（Freehold 常无此项，管理费写「无」）。
   - **Price and Sale History**：有则列（日期 / 状态 / 价格）；新挂牌常无此块，没有就跳过，不臆造调价记录。
   - 页尾：`Data provided by: <区域地产局>`（如 TRREB）。
4. 口径：`Time on REALTOR.ca` 与 HouseSigma 的 `Days on Market` 同为挂牌天数；`Annual Property Taxes` 不带年份；管理费精确到分（HouseSigma 取整到元）；无平台估值字段 → 记 null，不补。
5. 需登录：部分资料需登录后才完整；遇到登录墙按 `SKILL.md` 1.0 处理（提示写 Realtor.ca、点 Realtor.ca 那张浏览器卡片），未登录字段记「未获取（需登录）」，读完关页。

## 3. 多来源通用失败与冲突处理

- 某来源无此房源 → 标记「未找到」，不用别的地址或别的房源顶替；其他来源照常产出。
- 验证码、区域限制、登录后仍未解开的登录墙 → 最多重试 2 次，仍失败标记「该来源需人工查看」（注明原因），严禁绕过；已读到的公开字段照常抽取。
- 同一地址命中多条（同楼不同单元、已售与在售并存）→ 优先在售且地址 / 单元号完全一致（或 MLS® 一致）的那条；仍有多个候选 → 列 2–3 个给用户选。
- 只有 1 个来源成功 → 照常出完整简报；全部来源失败 → 如实说明各来源原因，不生成报告、不编数据。
- 登录墙与协议门的处理流程（提示、等待交还控制、重读、降级）见 `SKILL.md` 1.0；各站哪些字段会触发见 §1、§2。

## 4. 同构字段表（第 2 步）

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
| `price_history[]` | 上架 / 调价 / 成交：日期、事件、价格、来源；需登录的记「未获取（需登录）」，`(Agreement required)` 记「未获取（需同意协议）」；日期或价格未知写 `—` | Listing History / Price and Sale History |
| `features` | 2–4 条页面明确写出的配置（车位、空调、壁炉、Basement、翻新等），不带形容词 | Details / Features / Key facts |
| `cover_photo` | 能反映房屋本身面貌的横版挂牌照片：室内实景（客厅/起居室、厨房、卧室等）或整栋/单元外观；不含航拍、社区鸟瞰或带地名标注的概览图、地图、户型图、Logo、人物照。记录来源站名、内容（室内/外观）与图片直链或截图文件；多来源都有合格照片时优先 Realtor.ca 图库小图（常见 85–170KB，免压缩） | HouseSigma 图库第 1 张之后的合格照片 / Realtor.ca 图片网格第一张合格照片 |

**数据纪律**：页面没写记 `null`，不猜、不补、不引用站外数据；所有数字能回溯到来源页面。Realtor.ca 是 MLS® 官方口径，HouseSigma 是聚合口径；不一致时按 `SKILL.md` 第 3 步取基准值并记录差异。

## 5. 封面照片（各站要点）

目标：封面必须让读者看到这套房子本身——客厅/起居室、厨房、餐厅、卧室、浴室等室内实景，或整栋建筑/单元外观。航拍、社区鸟瞰、带地名标注的概览图、地图、区位图、户型图/平面图、开发商 Logo、文字卡、经纪人头像一律跳过；照片是 AI 生成或近似房源的也不要用。

1. **先看内容再取链接**：读详情页时看图片缩略图（通常按 `_1`、`_2`… 顺序排列），点开第一张合格照片的大图，从大图读 `src` / `srcset`（或 `og:image`、`background-image`）作为直链。不要看到 `_1` 就当封面——两站的 `_1` 都可能只是概览图。
2. **Realtor.ca 优先**：图库照片直链形如 `https://cdn.realtor.ca/listings/<批次>/<区域>/highres/3/<MLS®>_<n>.jpg`；常见尺寸 1600×1200、文件 85–170KB（带 REALTOR 角标与白边），≤ 1MB 可直接内嵌、免压缩最快。同一张照片两站都有时也用 Realtor.ca 的版本。
3. **HouseSigma 其次**：图片直链在 `cache-*.housesigma.com/file/pix-<区域>/<id>/<文件名>_<n>.jpg?<token>`，带 token 的整串保留；常见为 2600×1500 以上、单张 600–800KB（清晰、无水印），≤ 1MB 可直接内嵌，超过 1MB 才交给 Pillow/ffmpeg 压缩。
4. **拿不到时**：防盗链或直链失败 → 把合格照片完整显示后只截照片区域；仍不行 → 按同一 MLS® 去公开索引站（condos.ca、summitly.ca 等）找同一挂牌的合格照片直链，必须核对同 MLS®、同套房；都失败才用线稿占位并写明原因。
5. **多来源核对**：两站常共享同一批房源照片，顺序也常一致（`_1` 航拍/概览、`_2` 户型图、`_3` 起为室内）；最终图注写实际采用的来源，确认同图时可并列写来源名。
