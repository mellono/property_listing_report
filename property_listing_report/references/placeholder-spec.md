# 占位符与数据格式

`scripts/build_report.py` 读取一份 JSON 数据文件，填充 `assets/report-template.html` 并自动校验；`scripts/fetch_photo.py` 负责把挂牌主图下载或读取、压缩后写进数据文件。本文是完整说明；正常流程用 `--schema` 查看键名、默认值与逐项提示即可，不必先读本文。

## 1. 运行方式

在技能目录下运行（`<技能目录>` 指 `SKILL.md` 所在目录，Muse 执行命令时的当前目录不保证是它）：

```
cd "<技能目录>" && python3 scripts/build_report.py --schema
cd "<技能目录>" && python3 scripts/build_report.py /tmp/property-brief-data.json
cd "<技能目录>" && python3 scripts/build_report.py /tmp/property-brief-data.json --out <HTML 路径>
cd "<技能目录>" && python3 scripts/fetch_photo.py <图片直链或本地截图文件> --inject /tmp/property-brief-data.json
cd "<技能目录>" && python3 scripts/fetch_photo.py <图片直链或本地截图文件> --inject /tmp/property-brief-data.json --referer <来源页 URL>
```

- 脚本都在技能的 `scripts/` 下：`build_report.py` 按自身位置读取上级 `assets/report-template.html`，不依赖安装路径；只用 Python 3 标准库（`fetch_photo.py` 可选使用本机 Pillow 或 ffmpeg 压缩 > 1MB 的大图；两者都没有时可按 `SKILL.md` 第 4 步第 5 条试装 Pillow 或换小图）。
- 不加 `--out` 时输出到 `~/workspace/property_listing_reports/listing-brief-<slug>-<YYYYMMDD>.html`（目录不存在会自动创建）。
- 校验不通过时逐条打印 `FAIL:` 并退出非 0，不写文件；改数据后重跑，直到输出 `OK:`。`WARN:` 是提醒，不阻止写入。

## 2. 数据文件结构

```json
{
  "optional": { "HIGHLIGHTS": true, "HISTORY": true, "VALUATION": true, "VERIFY_NOTES": true, "HERO_PLACEHOLDER": false },
  "fields": {
    "LANG_EN_CHECKED": "",
    "ADDRESS": "4010 - 4670 Assembly Way",
    "ADDRESS_SUB": "Burnaby, BC V5H 0H3",
    "BADGE_STATUS": ["在售", "For sale"],
    "SUMMARY": ["2 卧 2 卫共管公寓……", "A 2-bed, 2-bath condo……"]
  },
  "repeats": {
    "FACT_ROWS": [ { "FACT_LABEL": ["物业类型与产权", "Type & title"], "FACT_VALUE": ["……", "……"] } ],
    "HIGHLIGHTS": [ { "HIGHLIGHT": ["……", "……"] } ],
    "HISTORY_ROWS": [ … ], "VALUATION_ROWS": [ … ], "SOURCE_ROWS": [ … ],
    "VERIFY_NOTES": [ … ], "CAVEATS": [ … ]
  }
}
```

- **成对简写**：模板里成对出现的 `<名称>_ZH` 与 `<名称>_EN`（`fields` 与每个重复块的行）都可以写成去掉后缀的键 `<名称>` 配两元素数组 `["中文", "English"]` 或 `{"zh": "…", "en": "…"}`；原来的 `_ZH` / `_EN` 写法仍可用，但不能与简写并存（二选一）。脚本会把简写展开成 `_ZH` / `_EN` 后再校验。
- **可省略项（脚本补默认值）**：`slug`（由 `ADDRESS` 加 `ADDRESS_SUB` 的城市派生，派生为空用 `address`）、`date`（当天 `YYYYMMDD`）、`GENERATED_DATE` / `GENERATED_TIME`（运行环境当前日期与时间，要按用户时区请显式填）、`TITLE`（默认语言 `<地址>, <城市 省 邮编> · 房源简报` 或 `<Address>, <City, Prov Postal> · Listing Brief`）、`STAT_1_LABEL` 至 `STAT_4_LABEL`、`DISCLAIMER_ZH` / `DISCLAIMER_EN`、无图时的 `HERO_IMAGE_URL`（`optional.HERO_PLACEHOLDER` 为 `true` 时视同空字符串）。`LANG_EN_CHECKED` 必须显式给（`checked` 或空字符串）。
- `optional`：必须列全 5 个可选块，各给 `true`（保留）或 `false`（整块删除）。`HERO_PLACEHOLDER` 是照片的线稿占位层，语义相反：有照片给 `false`，没照片给 `true`。`HISTORY` 与 `VALUATION` 都给 `false` 时，脚本连同「价格与市场参考」整个 section 一起删掉。
- `fields`：除可省略项外，所有不在重复块里的占位符必须齐全，值都是字符串（脚本统一做 HTML 转义）；只有 `LANG_EN_CHECKED` 与 `HERO_IMAGE_URL` 可为空字符串。
- `repeats`：每个重复块一个非空数组，每个元素是对象，键名必须与块内占位符完全一致（见下表）；`HISTORY` 为 `false` 时不需要 `HISTORY_ROWS`，`VALUATION` 为 `false` 时不需要 `VALUATION_ROWS`，`VERIFY_NOTES` 为 `false` 时不需要 `VERIFY_NOTES` 数组。
- 条数上下限（脚本校验）：`FACT_ROWS` 6–14（建议 8–12）、`HIGHLIGHTS` 3–5、`HISTORY_ROWS` 1–6、`VALUATION_ROWS` 1–3、`SOURCE_ROWS` 1–20（等于实际来源数）、`VERIFY_NOTES` 0–4、`CAVEATS` 3–5。

## 3. 占位符清单

说明：表中 `_ZH` / `_EN` 为成对写法，模板里是 `<名称>_ZH` 与 `<名称>_EN` 两个占位符（例：`SUMMARY_ZH`、`SUMMARY_EN`）；写数据时可用第 2 节的成对简写。

### fields 部分

| 占位符 | 填法 |
|---|---|
| `TITLE` | 默认语言：`<地址>, <城市 省 邮编> · 房源简报` 或 `<Address>, <City, Prov Postal> · Listing Brief`（须含「房源简报」或「Listing Brief」）；可省略 |
| `LANG_EN_CHECKED` | 默认语言：Muse 语言设置为非中文（或用户明确点名英文）时填 `checked`；中文留空（中文界面里用户用英文打字也留空）；只能是这两个值之一；必填 |
| `GENERATED_DATE` / `GENERATED_TIME` | `YYYY-MM-DD` / `HH:MM`；可省略（运行环境本地时间） |
| `ADDRESS` | 街道地址，含单元号，不含城市 |
| `ADDRESS_SUB` | 城市 · 省缩写 邮编，可跟社区名，` · ` 连接 |
| `BADGE_STATUS_ZH` / `_EN` | 在售 / For sale；已售 / Sold；已终止 / Terminated；已过期 / Expired |
| `BADGE_META_ZH` / `_EN` | `MLS® R8765432 · 2 处来源核验` / `MLS® R8765432 · verified across 2 sources`；来源数须等于 `SOURCE_ROWS` 条数 |
| `SUMMARY_ZH` / `_EN` | 2–3 句客观摘要（第 3 步第 8 条） |
| `HERO_IMAGE_URL` | `data:image/jpeg;base64,<BASE64>`（只用 `fetch_photo.py --inject` 写入；单图 ≤ 1MB，不能有换行或引号）；无图时留空或省略并把 `optional.HERO_PLACEHOLDER` 设为 `true`；不接受 http(s) 外链 |
| `HERO_IMAGE_CAPTION_ZH` / `_EN` | 有图：`封面照片 · 来源 Realtor.ca` / `Cover photo · via Realtor.ca`（多来源同图：`封面照片 · 来源 Realtor.ca / HouseSigma`）；无图：`主图未获取 · 以来源页面为准` / `Photo not retrieved — see source pages` |
| `STAT_1_LABEL_ZH` / `_EN`、`STAT_2_LABEL_ZH` / `_EN`、`STAT_3_LABEL_ZH` / `_EN`、`STAT_4_LABEL_ZH` / `_EN` | 依次：挂牌价 / Asking price；卧室 / 浴室 / Beds / baths；室内面积 / Interior area；每平方英尺 / Price per sqft；整组可省略 |
| `STAT_1_VALUE`、`STAT_3_VALUE`、`STAT_4_VALUE` | `$899,900`、`887 sqft`、`$1,014`；区间面积无法算单价写 `—` |
| `STAT_2_VALUE_ZH` / `_EN` | `2 卧 / 2 卫` / `2 bed / 2 bath` |
| `STAT_1_NOTE_ZH` / `_EN`、`STAT_2_NOTE_ZH` / `_EN`、`STAT_3_NOTE_ZH` / `_EN`、`STAT_4_NOTE_ZH` / `_EN` | 12 字以内：加元口径、额外配置、㎡ 换算、计算方式 |
| `VERIFY_SUMMARY_ZH` / `_EN` | 一句核验结论（第 3 步第 10 条） |
| `DISCLAIMER_ZH` / `_EN` | 免责声明；可省略，脚本自动填入下方默认原文 |

### repeats 部分（块内键）

| 块 | 条数 | 行内键 |
|---|---|---|
| `FACT_ROWS` | 6–14（建议 8–12） | `FACT_LABEL_ZH` / `FACT_LABEL_EN`、`FACT_VALUE_ZH` / `FACT_VALUE_EN`（字段名与基准值；年份 / 口径用括号附在数字后） |
| `HIGHLIGHTS` | 3–5 | `HIGHLIGHT_ZH` / `HIGHLIGHT_EN`（一句可核验事实，带数字） |
| `HISTORY_ROWS` | 1–6 | `HIST_DATE`（`YYYY-MM-DD`，时间倒序；不可得写 `—`）、`HIST_EVENT_ZH` / `HIST_EVENT_EN`（未获取写 `未获取（需登录）` / `Not retrieved (sign-in required)` 或 `未获取（需同意协议）` / `Not retrieved (agreement required)`；能看清事件原文就照实记）、`HIST_PRICE`（单值金额；调价 `$949,000 → $899,900`；未知 `—`）、`HIST_SOURCE_ZH` / `HIST_SOURCE_EN`（只写来源名，多来源 ` · ` 连接，不加括号说明） |
| `VALUATION_ROWS` | 1–3 | `VALU_SOURCE`（如 `HouseSigma · SigmaEstimate`）、`VALU_VALUE_ZH` / `VALU_VALUE_EN`（估值，或 `数据不足` / `Insufficient data`）、`VALU_NOTE_ZH` / `VALU_NOTE_EN`（`平台 AI 估算，仅供参考，不是评估价。` / `The platform's AI estimate — for reference only, not an appraisal.`） |
| `SOURCE_ROWS` | = 实际来源数（1–20） | `SRC_NAME`（`HouseSigma`、`Realtor.ca`）、`SRC_FETCHED`（`YYYY-MM-DD HH:MM (UTC+8)`）、`SRC_ROLE_ZH` / `SRC_ROLE_EN`（该来源在本报告提供什么，一句）、`SRC_URL`（该来源详情页 http(s) 链接，href 与显示文字共用） |
| `VERIFY_NOTES` | 0–4 | `VNOTE_ZH` / `VNOTE_EN`（差在哪、差多少、取了哪个；或未获取说明） |
| `CAVEATS` | 3–5 | `CAVEAT_ZH` / `CAVEAT_EN`（数据时效、面积区间、估值性质、未获取项、待核实项） |

## 4. 默认免责声明（脚本会自动填入，也可照抄）

- `DISCLAIMER_ZH`：`本报告由 AI 汇总多个房地产来源的公开页面生成，仅用于信息整理与初步了解，不构成房屋估值、投资、法律或税务建议。价格、税费、管理费与挂牌状态以来源页面、MLS® 及当地官方记录为准。作出交易决策前，请咨询持牌房地产经纪、估价师或律师。`
- `DISCLAIMER_EN`：`This report was compiled by AI from the public pages of multiple real estate sources for information only. It is not an appraisal, investment, legal or tax advice. Prices, taxes, maintenance fees and listing status are subject to the source pages, MLS® and official records. Consult a licensed real estate agent, appraiser or lawyer before making any decision.`

## 5. 封面照片的处理与填法

拿图顺序见 `SKILL.md` 第 4 步第 5 条；这里只写 `fetch_photo.py` 的处理规则与数据约定。

- 输入：图片直链（http/https）或本地文件（浏览器区域截图）。支持 JPEG / PNG / WEBP；按文件头判断，HTML 错误页、验证页会被拒绝。防盗链链接加 `--referer <来源页 URL>`。照片内容须能反映房屋本身（室内实景或建筑外观），航拍/概览图/地图/户型图/Logo/人物照不算，挑选规则见 `SKILL.md` 第 4 步第 5 条与 `sources.md` 第 5 节。
- 大小：原图 ≤ 1MB 直接内嵌；超过则转成 JPEG（长边约 1280px、质量 80，必要时逐档缩小直到 ≤ 1MB）。优先用本机 Pillow，没有则用 PATH 里的 ffmpeg；两者都没有或图片解不开时 `FAIL:`，不改数据文件（此时可试装 `python3 -m pip install --user Pillow`，或改用 Realtor.ca 图库小图 / 区域截图）。
- 写入：`--inject data.json` 会设置 `fields.HERO_IMAGE_URL = data:image/jpeg;base64,…` 并把 `optional.HERO_PLACEHOLDER` 置 `false`（原子替换）；`--uri-out uri.txt` 只把 data URI 写到文件。模板把 `HERO_IMAGE_URL` 放在 `<img class="fig-img" src="{{HERO_IMAGE_URL}}" alt="">` 的 `src` 里（真实 `<img>`，用 `width:100%;height:auto` 按原始比例显示，不用 CSS 背景图、`aspect-ratio`、`object-fit`，部分 PDF 导出器不支持会把照片裁歪；封面框 `.fig-frame` 只留圆角、不加 `box-shadow`，有的 PDF 导出器会把阴影画成实心黑边），不能有换行或引号；无图时脚本会删掉这个 `<img>`。
- 无图（确实取不到）：不运行 `fetch_photo.py`；`HERO_IMAGE_URL` 留空或省略，`optional.HERO_PLACEHOLDER` 设 `true`（保留线稿占位层，不删），图注写 `主图未获取 · 以来源页面为准` / `Photo not retrieved — see source pages`，并在注意事项写明原因。
- 有照片时 `optional.HERO_PLACEHOLDER` 必须是 `false`（线稿占位层整块删除，不删会盖住照片）；图注不得写「未获取」。单图 ≤ 1MB，整个 HTML 控制在 1.6MB 以内（脚本校验）。
- 禁止用 AI 生成图、示意图或无关房源的照片充当挂牌照片。

## 6. 模板约束（不要改模板）

- 保留模板 CSS、结构与 `t-zh` / `t-en` 成对包裹；不引入外部字体、脚本、CDN、iframe。
- 模板 `<head>` 已内联站点图标（`rel="icon"` 的 SVG data URI 与 `apple-touch-icon` PNG base64）；语言切换是模板自带的纯 CSS 开关（顶栏「中文 · EN」），不要改成 JS。
- 价格与市场参考表「来源」列与其他列同字号同墨色同内边距（来源卡样式限定在 `.sources .src`）；固定版式（`<meta name="viewport" content="width=794">`、`@page{size:A4;margin:0}`、`.wrap{max-width:794px}`、无响应式断点、`@media print` 只改溢出与分页）已固化，手改模板时必须保留，确保手机 / PC 的 HTML、A4 打印与导出的 PDF 版式和图片大小一致。手改模板后要复测 HTML 与打印。
