#!/usr/bin/env python3
"""Build a property listing brief HTML from a JSON data file.

Usage:
  python3 scripts/build_report.py data.json [--out PATH]
  python3 scripts/build_report.py --schema
  python3 scripts/build_report.py --config-show
  python3 scripts/build_report.py --set-recipient "a@b.com[, c@d.com]" | --clear-recipient
  python3 scripts/build_report.py --set-cc "a@b.com[, c@d.com]" | --clear-cc
  python3 scripts/build_report.py --add-site "Name=domain" | --remove-site "Name or domain"
  python3 scripts/build_report.py --clean-reports

The script reads assets/report-template.html from the sibling assets/
folder of its own skill directory (so it works wherever Muse installed
the skill), expands REPEAT blocks, applies
OPTIONAL blocks, fills {{PLACEHOLDERS}}, runs automatic checks, and
writes the report to
~/workspace/property_listing_reports/listing-brief-<slug>-<date>.html
(or the --out path). Exit code 0 means the file was written and every
check passed; otherwise the failed items are printed and nothing is
written. After a successful write inside the reports folder, reports
older than 30 days (listing-brief-*.html and their .pdf) are removed
silently. The config/cleanup flags above edit config.json (keeping its
other fields), enforce at least one source, and clear the reports
folder. Stdlib only, Python 3.6+.

Data file conveniences (full spec in references/placeholder-spec.md):
- Paired keys X_ZH / X_EN may be written as "X": ["中文", "English"]
  or {"zh": "…", "en": "…"} in fields and in every repeat row.
- These may be omitted and are derived by the script: slug, date,
  GENERATED_DATE, GENERATED_TIME, TITLE, STAT_1..4_LABEL, DISCLAIMER,
  and HERO_IMAGE_URL when optional.HERO_PLACEHOLDER is true.
- HERO_IMAGE_URL with a photo is written by scripts/fetch_photo.py --inject;
  an external http(s) URL is rejected (the report must work offline).
"""

import argparse
import base64
import datetime
import html as html_lib
import json
import os
import re
import sys
import time
import unicodedata

# Keep status lines printable even on a non-UTF-8 console (e.g. cp1252 Windows).
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(errors="replace")
    except Exception:  # noqa: BLE001  (Python < 3.7 has no reconfigure)
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(HERE)
TEMPLATE_PATH = os.path.join(SKILL_DIR, "assets", "report-template.html")
DEFAULT_OUT_DIR = os.path.join("~", "workspace", "property_listing_reports")
PLACEHOLDER_RE = re.compile(r"\{\{([A-Z0-9_]+)\}\}")
EMPTY_OK = {"LANG_EN_CHECKED", "HERO_IMAGE_URL"}
CONFIG_PATH = os.path.join(SKILL_DIR, "config.json")
RETENTION_DAYS = 30
MAX_EMAILS = 3
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$")
REPORT_FILE_RE = re.compile(r"^listing-brief-[A-Za-z0-9._-]+\.(?:html|pdf)$")
MAX_HTML_BYTES = 1600 * 1024
MAX_PHOTO_BYTES = 1024 * 1024
LIMITS = {
    "FACT_ROWS": (6, 14),
    "HIGHLIGHTS": (3, 5),
    "HISTORY_ROWS": (1, 6),
    "VALUATION_ROWS": (1, 3),
    "SOURCE_ROWS": (1, 20),
    "VERIFY_NOTES": (0, 4),
    "CAVEATS": (3, 5),
}
DEFAULT_STAT_LABELS = {
    "STAT_1_LABEL": ("挂牌价", "Asking price"),
    "STAT_2_LABEL": ("卧室 / 浴室", "Beds / baths"),
    "STAT_3_LABEL": ("室内面积", "Interior area"),
    "STAT_4_LABEL": ("每平方英尺", "Price per sqft"),
}
DEFAULT_DISCLAIMER_ZH = (
    "本报告由 AI 汇总多个房地产来源的公开页面生成，仅用于信息整理与初步了解，不构成房屋估值、投资、"
    "法律或税务建议。价格、税费、管理费与挂牌状态以来源页面、MLS® 及当地官方记录为准。作出交易决策前，"
    "请咨询持牌房地产经纪、估价师或律师。"
)
DEFAULT_DISCLAIMER_EN = (
    "This report was compiled by AI from the public pages of multiple real estate sources for "
    "information only. It is not an appraisal, investment, legal or tax advice. Prices, taxes, "
    "maintenance fees and listing status are subject to the source pages, MLS® and official records. "
    "Consult a licensed real estate agent, appraiser or lawyer before making any decision."
)
DEFAULTS_NOTE = {
    "slug": "省略时由 ADDRESS（+ ADDRESS_SUB 的城市）派生",
    "date": "省略时为当天 YYYYMMDD",
    "GENERATED_DATE": "省略时为运行环境当天 YYYY-MM-DD；要按用户时区请显式填写",
    "GENERATED_TIME": "省略时为运行环境当前 HH:MM；要按用户时区请显式填写",
    "TITLE": "省略时按 LANG_EN_CHECKED 生成「<ADDRESS>, <ADDRESS_SUB 的首段> · 房源简报」或「… · Listing Brief」",
    "STAT_1_LABEL": "省略时默认 挂牌价 / Asking price",
    "STAT_2_LABEL": "省略时默认 卧室 / 浴室 / Beds / baths",
    "STAT_3_LABEL": "省略时默认 室内面积 / Interior area",
    "STAT_4_LABEL": "省略时默认 每平方英尺 / Price per sqft",
    "DISCLAIMER": "省略时使用标准免责声明全文（references/placeholder-spec.md 第 4 节）",
    "HERO_IMAGE_URL": "无图（optional.HERO_PLACEHOLDER=true）时可省略，视同空字符串；有图时用 fetch_photo.py --inject 写入",
}
HINTS = {
    "TITLE": "默认语言标题，须含「房源简报」或「Listing Brief」；默认语言见 LANG_EN_CHECKED",
    "LANG_EN_CHECKED": "默认英文填 checked，默认中文填 \"\"（空字符串）",
    "GENERATED_DATE": "YYYY-MM-DD",
    "GENERATED_TIME": "HH:MM",
    "ADDRESS": "街道地址，含单元号，不含城市",
    "ADDRESS_SUB": "城市 · 省缩写 邮编，可跟社区名，用 ` · ` 连接",
    "BADGE_STATUS": "在售 / For sale；已售 / Sold；已终止 / Terminated；已过期 / Expired",
    "BADGE_META": "MLS® <编号> · <N> 处来源核验 / MLS® <编号> · verified across <N> sources；N 须等于来源卡数量",
    "SUMMARY": "2–3 句客观摘要（第 3 步第 8 条）",
    "HERO_IMAGE_URL": "内嵌 data:image/…;base64,<…>（≤ 1 MB）；由 scripts/fetch_photo.py --inject 写入，不手写；不接受外链",
    "HERO_IMAGE_CAPTION": "有图：封面照片 · 来源 <站名> / Cover photo · via <site>（照片须反映房屋本身：室内实景或建筑外观；无图：主图未获取 · 以来源页面为准 / Photo not retrieved — see source pages）",
    "STAT_1_LABEL": "挂牌价 / Asking price",
    "STAT_2_LABEL": "卧室 / 浴室 / Beds / baths",
    "STAT_3_LABEL": "室内面积 / Interior area",
    "STAT_4_LABEL": "每平方英尺 / Price per sqft",
    "STAT_1_VALUE": "如 $899,900（单值）",
    "STAT_2_VALUE": "2 卧 / 2 卫 与 2 bed / 2 bath（成对）",
    "STAT_3_VALUE": "如 887 sqft（单值）",
    "STAT_4_VALUE": "如 $1,014；面积区间写 —（单值）",
    "STAT_1_NOTE": "12 字以内：加元口径或挂牌天数",
    "STAT_2_NOTE": "12 字以内：额外配置（如车位）",
    "STAT_3_NOTE": "12 字以内：㎡ 换算",
    "STAT_4_NOTE": "12 字以内：计算方式或「面积为区间，不计算单价」",
    "VERIFY_SUMMARY": "一句核验结论（第 3 步第 10 条）",
    "DISCLAIMER": "默认照抄标准原文（可省略，脚本自动填入）",
    "FACT_LABEL": "字段名（成对）",
    "FACT_VALUE": "基准值（成对）；年份或口径用括号附在数字后",
    "HIGHLIGHT": "一句可核验事实，带数字（成对）",
    "HIST_DATE": "YYYY-MM-DD，时间倒序；不可得写 —（单值）",
    "HIST_EVENT": "事件；未获取写 未获取（需登录）/ Not retrieved (sign-in required) 或 未获取（需同意协议）/ Not retrieved (agreement required)（成对）",
    "HIST_PRICE": "单值金额；调价 $949,000 → $899,900；未知 —（单值）",
    "HIST_SOURCE": "只写来源名，多个用 ` · ` 连接（成对）",
    "VALU_SOURCE": "如 HouseSigma · SigmaEstimate（单值）",
    "VALU_VALUE": "估值，或 数据不足 / Insufficient data（成对）",
    "VALU_NOTE": "平台 AI 估算，仅供参考，不是评估价。/ The platform's AI estimate — for reference only, not an appraisal.（成对）",
    "SRC_NAME": "来源名，如 HouseSigma（单值）",
    "SRC_FETCHED": "YYYY-MM-DD HH:MM (UTC+8)（单值）",
    "SRC_ROLE": "该来源在本报告提供什么，一句（成对）",
    "SRC_URL": "该来源详情页 http(s) 链接（单值）",
    "VNOTE": "差在哪、差多少、取了哪个；或未获取说明（成对）",
    "CAVEAT": "数据时效、面积区间、估值性质、未获取项、待核实项（成对）",
}


def read_template():
    with open(TEMPLATE_PATH, "r", encoding="utf-8", newline="") as fh:
        return fh.read()


def placeholders(text):
    return sorted(set(PLACEHOLDER_RE.findall(text)))


def find_optional(text):
    return re.findall(r"<!--\s*OPTIONAL:([A-Z_]+)\s*-->", text)


def find_repeats(text):
    return re.findall(r"<!--\s*REPEAT:([A-Z_]+)\s*-->", text)


def pair_bases(keys):
    ks = set(keys)
    return sorted(k[:-3] for k in ks if k.endswith("_ZH") and (k[:-3] + "_EN") in ks)


def schema_of(tpl):
    """Return (field placeholders, {repeat block: [keys]}, optional blocks)."""
    field_part = re.sub(
        r"<!--\s*REPEAT:([A-Z_]+)\s*-->.*?<!--\s*/REPEAT:\1\s*-->", "", tpl, flags=re.S
    )
    fields = placeholders(field_part)
    repeats = {}
    for name, block in re.findall(
        r"<!--\s*REPEAT:([A-Z_]+)\s*-->(.*?)<!--\s*/REPEAT:\1\s*-->", tpl, re.S
    ):
        repeats[name] = placeholders(block)
    return fields, repeats, find_optional(tpl)


def _pair_value(v, where, fails):
    if isinstance(v, (list, tuple)):
        if len(v) != 2 or not all(isinstance(x, str) for x in v):
            fails.append('%s 须为 ["中文", "English"] 两个字符串，或 {"zh": "…", "en": "…"}' % where)
            return None
        return v[0], v[1]
    if isinstance(v, dict):
        if set(v.keys()) != {"zh", "en"} or not all(isinstance(v[k], str) for k in ("zh", "en")):
            fails.append('%s 须为 {"zh": "…", "en": "…"}（两个键都要有，值为字符串）' % where)
            return None
        return v["zh"], v["en"]
    fails.append('%s 的成对简写须为 ["中文", "English"] 或 {"zh": "…", "en": "…"}' % where)
    return None


def collapse_pairs(mapping, bases, where, fails):
    out = {}
    for k, v in mapping.items():
        if k in bases:
            if (k + "_ZH") in mapping or (k + "_EN") in mapping:
                fails.append("%s.%s 与 %s_ZH / %s_EN 只能二选一" % (where, k, k, k))
                continue
            pair = _pair_value(v, "%s.%s" % (where, k), fails)
            if pair is None:
                continue
            out[k + "_ZH"], out[k + "_EN"] = pair
        else:
            out[k] = v
    return out


def normalize_pairs(tpl, data, fails):
    """Expand paired shorthand in fields and repeat rows to X_ZH / X_EN."""
    field_names, repeat_schema, _ = schema_of(tpl)
    fin = data.get("fields")
    if fin is not None and not isinstance(fin, dict):
        fails.append("fields 必须是对象")
        fin = {}
    fields = collapse_pairs(fin or {}, pair_bases(field_names), "fields", fails)

    rin = data.get("repeats")
    if rin is not None and not isinstance(rin, dict):
        fails.append("repeats 必须是对象")
        rin = {}
    repeats = {}
    for name, rows in (rin or {}).items():
        if name not in repeat_schema:
            fails.append("repeats 含未知块：%s" % name)
            continue
        bases = pair_bases(repeat_schema[name])
        if isinstance(rows, list):
            new_rows = []
            for i, row in enumerate(rows, 1):
                if isinstance(row, dict):
                    new_rows.append(collapse_pairs(row, bases, "repeats.%s[%d]" % (name, i), fails))
                else:
                    new_rows.append(row)
            repeats[name] = new_rows
        else:
            repeats[name] = rows
    return fields, repeats


def _default_pair(fields, base, zh, en):
    if base not in fields and base + "_ZH" not in fields and base + "_EN" not in fields:
        fields[base + "_ZH"] = zh
        fields[base + "_EN"] = en


def derive_slug(address, sub):
    parts = [str(address or "")]
    if sub:
        core = str(sub).split(" · ")[0]
        segs = [x.strip() for x in core.split(",") if x.strip()]
        if segs and re.match(r"^[A-Za-z]{2}\b", segs[-1]):
            segs = segs[:-1]
        if segs:
            parts.append(segs[-1])
    text = " ".join(parts)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    return ("-".join(tokens)[:80].strip("-")) or "address"


def apply_defaults(fields, data, optional, now):
    if "GENERATED_DATE" not in fields:
        fields["GENERATED_DATE"] = now.strftime("%Y-%m-%d")
    if "GENERATED_TIME" not in fields:
        fields["GENERATED_TIME"] = now.strftime("%H:%M")
    for base, (zh, en) in DEFAULT_STAT_LABELS.items():
        _default_pair(fields, base, zh, en)
    _default_pair(fields, "DISCLAIMER", DEFAULT_DISCLAIMER_ZH, DEFAULT_DISCLAIMER_EN)
    if "TITLE" not in fields:
        addr = fields.get("ADDRESS")
        if isinstance(addr, str) and addr.strip():
            full = addr.strip()
            sub = fields.get("ADDRESS_SUB")
            if isinstance(sub, str) and sub.strip():
                full = full + ", " + sub.split(" · ")[0].strip()
            suffix = " · Listing Brief" if fields.get("LANG_EN_CHECKED") == "checked" else " · 房源简报"
            fields["TITLE"] = full + suffix
    if "HERO_IMAGE_URL" not in fields and optional.get("HERO_PLACEHOLDER") is True:
        fields["HERO_IMAGE_URL"] = ""
    slug = data.get("slug")
    if slug is None or (isinstance(slug, str) and not slug.strip()):
        addr = fields.get("ADDRESS")
        if isinstance(addr, str) and addr.strip():
            data["slug"] = derive_slug(addr, fields.get("ADDRESS_SUB"))
    if data.get("date") in (None, ""):
        data["date"] = now.strftime("%Y%m%d")


def apply_optional(text, optional, fails):
    if not isinstance(optional, dict):
        fails.append("optional 必须是对象（列出 5 个可选块，各给 true / false）")
        return text
    names = find_optional(text)
    missing = [n for n in names if n not in optional]
    extra = [k for k in optional if k not in names]
    if missing:
        fails.append("optional 缺少：%s（5 个可选块都要写 true / false）" % ", ".join(missing))
    if extra:
        fails.append("optional 含未知块：%s" % ", ".join(extra))
    for name in names:
        if name not in optional:
            continue
        keep = optional[name]
        if not isinstance(keep, bool):
            fails.append("optional.%s 必须是 true 或 false" % name)
            continue
        if keep:
            text = re.sub(r"[ \t]*<!--\s*OPTIONAL:" + name + r"\s*-->\n?", "", text)
            text = re.sub(r"[ \t]*<!--\s*/OPTIONAL:" + name + r"\s*-->\n?", "", text)
        else:
            pat = re.compile(
                r"[ \t]*<!--\s*OPTIONAL:" + name + r"\s*-->.*?<!--\s*/OPTIONAL:" + name + r"\s*-->\n?",
                re.S,
            )
            new_text, count = pat.subn("", text)
            if count != 1:
                fails.append("删除 OPTIONAL:%s 失败（匹配 %d 次）" % (name, count))
            text = new_text
    return text


def drop_empty_price_section(text, optional, fails):
    if optional.get("HISTORY") is False and optional.get("VALUATION") is False:
        for m in list(re.finditer(r"[ \t]*<section\b[^>]*>.*?</section>\s*\n?", text, re.S)):
            if "Price &amp; market reference" in m.group(0):
                return text[:m.start()] + text[m.end():]
        fails.append("HISTORY 与 VALUATION 都为 false，但未能删掉「价格与市场参考」section")
    return text


def expand_repeats(text, repeats, fails):
    if not isinstance(repeats, dict):
        fails.append("repeats 必须是对象")
        return text
    for name in find_repeats(text):
        pat = re.compile(
            r"[ \t]*<!--\s*REPEAT:" + name + r"\s*-->(.*?)<!--\s*/REPEAT:" + name + r"\s*-->\n?",
            re.S,
        )
        m = pat.search(text)
        if not m:
            fails.append("REPEAT:%s 未闭合" % name)
            continue
        block = m.group(1)
        keys = placeholders(block)
        rows = repeats.get(name)
        if rows is None:
            fails.append("repeats 缺少 %s 数组" % name)
            continue
        if not isinstance(rows, list) or not rows:
            fails.append("repeats.%s 必须是非空数组" % name)
            continue
        if name in LIMITS:
            lo, hi = LIMITS[name]
            if not (lo <= len(rows) <= hi):
                fails.append(
                    "repeats.%s 有 %d 条，要求 %d–%d 条" % (name, len(rows), lo, hi)
                )
        if name == "VERIFY_NOTES" and not rows:
            fails.append("repeats.VERIFY_NOTES 为 0 条时，把 optional.VERIFY_NOTES 设为 false")
            continue
        first = next((i for i, c in enumerate(block) if not c.isspace()), None)
        if first is None:
            fails.append("REPEAT:%s 模板块为空" % name)
            continue
        last = len(block.rstrip())
        lead, core, trail = block[:first], block[first:last], block[last:]
        indent = lead.split("\n")[-1]
        sep = "\n" + indent
        pieces = []
        ok = True
        for i, row in enumerate(rows, 1):
            if not isinstance(row, dict):
                fails.append("repeats.%s[%d] 必须是对象" % (name, i))
                ok = False
                continue
            row_keys = set(row)
            miss = [k for k in keys if k not in row_keys]
            ext = sorted(k for k in row_keys if k not in keys)
            if miss or ext:
                fails.append(
                    "repeats.%s[%d] 键不匹配：缺 %s；多 %s" % (name, i, miss, ext)
                )
                ok = False
                continue
            piece = core
            for k in keys:
                v = row[k]
                if not isinstance(v, str) or not v.strip():
                    fails.append("repeats.%s[%d].%s 必须是非空字符串" % (name, i, k))
                    ok = False
                    continue
                piece = piece.replace("{{" + k + "}}", html_lib.escape(v, quote=True))
            pieces.append(piece)
        if not ok or not pieces:
            continue
        rendered = lead + sep.join(pieces) + trail
        prefix = text[: m.start()]
        if prefix.endswith("\n") and rendered.startswith("\n"):
            rendered = rendered[1:]
        text = prefix + rendered + text[m.end():]
    return text


def fill_fields(text, fields, fails):
    if not isinstance(fields, dict):
        fails.append("fields 必须是对象")
        return text
    names = placeholders(text)
    missing = [p for p in names if p not in fields]
    extra = sorted(k for k in fields if k not in names)
    if missing:
        fails.append("fields 缺少占位符：%s" % ", ".join(missing))
    if extra:
        fails.append("fields 含模板里没有的键：%s" % ", ".join(extra))
    if missing or extra:
        return text
    for p in names:
        v = fields[p]
        if not isinstance(v, str):
            fails.append("fields.%s 必须是字符串" % p)
            continue
        if not v.strip() and p not in EMPTY_OK:
            fails.append("fields.%s 不能为空（只有 LANG_EN_CHECKED 与 HERO_IMAGE_URL 可为空）" % p)
            continue
        text = text.replace("{{" + p + "}}", html_lib.escape(v, quote=True))
    return text


def settle_hero_image(text, fields, fails):
    """Cover photo stays a real <img> (PDF exporters often drop CSS background images)."""
    tags = re.findall(r'<img class="fig-img"[^>]*>', text)
    if len(tags) != 1:
        fails.append("模板封面 <img> 缺失或重复（找到 %d 处）" % len(tags))
        return text
    if not str(fields.get("HERO_IMAGE_URL", "")).strip():
        text = re.sub(r'[ \t]*<img class="fig-img"[^>]*>\n?', "", text)
    return text


def money_tokens(s):
    return sorted(re.findall(r"\$\s?\d(?:[\d,]*\d)?(?:\.\d+)?|\d(?:[\d,]*\d)?(?:\.\d+)?\s?%", s))


def pair_money_warnings(fields, repeats, warns):
    for base in pair_bases(fields):
        zh, en = fields.get(base + "_ZH"), fields.get(base + "_EN")
        if isinstance(zh, str) and isinstance(en, str):
            a, b = money_tokens(zh), money_tokens(en)
            if a != b:
                warns.append(
                    "fields.%s 的 _ZH / _EN 金额（$、%%）token 不一致：ZH %s ↔ EN %s，请核对"
                    "（英文写 one / two 等数字词属正常）" % (base, a, b)
                )
    for name, rows in (repeats or {}).items():
        if not isinstance(rows, list):
            continue
        for i, row in enumerate(rows, 1):
            if not isinstance(row, dict):
                continue
            for base in pair_bases(row.keys()):
                zh, en = row.get(base + "_ZH"), row.get(base + "_EN")
                if isinstance(zh, str) and isinstance(en, str):
                    a, b = money_tokens(zh), money_tokens(en)
                    if a != b:
                        warns.append(
                            "repeats.%s[%d].%s 的 _ZH / _EN 金额（$、%%）token 不一致：ZH %s ↔ EN %s，请核对"
                            % (name, i, base, a, b)
                        )


def post_checks(out, data, fails, warns):
    optional = data.get("optional") if isinstance(data.get("optional"), dict) else {}
    fields = data.get("fields") if isinstance(data.get("fields"), dict) else {}
    repeats = data.get("repeats") if isinstance(data.get("repeats"), dict) else {}

    if "{{" in out or "}}" in out:
        fails.append("输出里仍有未替换的 {{ }}")
    if re.search(r"<!--\s*/?(REPEAT|OPTIONAL)", out):
        fails.append("输出里仍有 REPEAT / OPTIONAL 标记")
    if '<html lang="zh-CN">' not in out:
        fails.append('缺少 <html lang="zh-CN">')
    if 'rel="icon" type="image/svg+xml"' not in out or 'rel="apple-touch-icon"' not in out:
        fails.append("站点图标（favicon / apple-touch-icon）缺失")
    if 'id="langswitch"' not in out or "#langswitch:checked ~ .sheet .t-zh{display:none}" not in out:
        fails.append("纯 CSS 语言开关被改动或缺失")
    if ('name="viewport" content="width=794"' not in out or "@page{size:A4;margin:0}" not in out
            or ".wrap{max-width:794px" not in out or ".table-wrap{overflow:visible}" not in out):
        fails.append("固定版式与打印规则被改动或缺失")
    if "<script" in out.lower():
        fails.append("输出含 <script>（报告必须零脚本）")
    if re.search(r"<(?:link|img|iframe|script)\b[^>]*\b(?:href|src)\s*=\s*[\"']https?://", out, re.I):
        fails.append("输出含外部资源引用（报告必须离线可开）")
    for w in ("双平台", "两平台"):
        if w in out:
            fails.append("输出含禁用词「%s」" % w)
    if "对比" in out:
        warns.append("输出出现「对比」%d 处，确认只用于核验说明、不是平台对照" % out.count("对比"))
    size = len(out.encode("utf-8"))
    if size > MAX_HTML_BYTES:
        fails.append("HTML %.1f KB 超过 1600 KB（首图 ≤ 1 MB 时的整体上限）" % (size / 1024.0))

    if fields.get("LANG_EN_CHECKED") not in ("", "checked"):
        fails.append("LANG_EN_CHECKED 只能是 checked 或空字符串")
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(fields.get("GENERATED_DATE", ""))):
        fails.append("GENERATED_DATE 须为 YYYY-MM-DD")
    if not re.match(r"^\d{2}:\d{2}$", str(fields.get("GENERATED_TIME", ""))):
        fails.append("GENERATED_TIME 须为 HH:MM")
    title = str(fields.get("TITLE", ""))
    if "房源简报" not in title and "Listing Brief" not in title:
        fails.append("TITLE 须含「房源简报」或「Listing Brief」")

    hero = fields.get("HERO_IMAGE_URL", "")
    hero = hero if isinstance(hero, str) else ""
    if optional.get("HERO_PLACEHOLDER") is True:
        if hero != "":
            fails.append("optional.HERO_PLACEHOLDER 为 true（无照片）时，HERO_IMAGE_URL 必须为空字符串")
    elif optional.get("HERO_PLACEHOLDER") is False:
        if not hero:
            fails.append("optional.HERO_PLACEHOLDER 为 false（有照片）时，HERO_IMAGE_URL 不能为空")
        elif "\n" in hero or "'" in hero or '"' in hero:
            fails.append("HERO_IMAGE_URL 不能含换行或引号")
        elif hero.startswith("data:"):
            m = re.match(r"^data:image/(jpeg|png|webp);base64,([A-Za-z0-9+/=]+)$", hero)
            if not m:
                fails.append("HERO_IMAGE_URL 须为 data:image/jpeg;base64,<纯 base64> 或可访问的图片地址")
            else:
                try:
                    raw = base64.b64decode(m.group(2), validate=True)
                except Exception:  # noqa: BLE001
                    raw = b""
                    fails.append("HERO_IMAGE_URL 的 base64 解码失败")
                if raw and len(raw) > MAX_PHOTO_BYTES:
                    fails.append("内嵌照片 %.1f KB 超过 1 MB" % (len(raw) / 1024.0))
        elif not re.match(r"^https?://", hero):
            fails.append("HERO_IMAGE_URL 须为 data URI 或 http(s) 图片地址")
        else:
            fails.append(
                "HERO_IMAGE_URL 是外链，报告必须离线可开：用 scripts/fetch_photo.py <链接> --inject <data.json> 内嵌为 data:image/…;base64"
            )

    cap_zh = str(fields.get("HERO_IMAGE_CAPTION_ZH", ""))
    cap_en = str(fields.get("HERO_IMAGE_CAPTION_EN", ""))
    if re.search(r'class="fig-frame"[^>]*background-image|background-image\s*:\s*url\([\'"]?data:image', out):
        fails.append("封面照片不能写成 CSS background-image（PDF 导出常不渲染背景图），须用 <img> 内嵌")
    if "aspect-ratio" in out or "object-fit" in out:
        fails.append("封面样式不能依赖 aspect-ratio / object-fit（部分 PDF 导出器不支持，会把照片裁歪）；须用 width:100%;height:auto 的流式 <img>")
    if "box-shadow" in out or "text-shadow" in out:
        fails.append("报告不能使用 box-shadow / text-shadow（部分 PDF 导出器会把阴影画成实心黑边）；封面框只用圆角裁切")
    if optional.get("HERO_PLACEHOLDER") is False:
        if '<img class="fig-img" src="data:image/' not in out:
            fails.append("有照片时输出缺少 <img class=\"fig-img\"> 封面图（PDF 导出会丢图）")
        if "未获取" in cap_zh or "not retrieved" in cap_en.lower():
            fails.append("有照片时图注不能写「未获取 / not retrieved」：按实际来源写 封面照片 · 来源 <站名>")
    elif optional.get("HERO_PLACEHOLDER") is True:
        if re.search(r'<img[^>]*class="fig-img"', out):
            fails.append("无照片时不应输出封面 <img>")
        if "未获取" not in cap_zh or "not retrieved" not in cap_en.lower():
            fails.append("无照片时图注须写 主图未获取 · 以来源页面为准 / Photo not retrieved — see source pages")

    src_n = len([r for r in (repeats.get("SOURCE_ROWS") or []) if isinstance(r, dict)])
    m = re.search(r"(\d+)\s*处来源核验", str(fields.get("BADGE_META_ZH", "")))
    if m and int(m.group(1)) != src_n:
        fails.append("BADGE_META_ZH 写 %s 处来源，但 SOURCE_ROWS 有 %d 条" % (m.group(1), src_n))
    m = re.search(r"verified across\s+(\d+)\s+source", str(fields.get("BADGE_META_EN", "")), re.I)
    if m and int(m.group(1)) != src_n:
        fails.append("BADGE_META_EN 写 %s sources，但 SOURCE_ROWS 有 %d 条" % (m.group(1), src_n))

    for i, row in enumerate(repeats.get("HISTORY_ROWS") or [], 1):
        if not isinstance(row, dict):
            continue
        ev = "%s\n%s" % (row.get("HIST_EVENT_ZH", ""), row.get("HIST_EVENT_EN", ""))
        if "需登录查看" in ev or "需同意协议，未获取" in ev:
            fails.append(
                "repeats.HISTORY_ROWS[%d] 的 HIST_EVENT 用了旧写法：未获取写「未获取（需登录）」或「未获取（需同意协议）」"
                "（英文 Not retrieved (sign-in required) / Not retrieved (agreement required)）" % i
            )
        for col in ("HIST_DATE", "HIST_PRICE"):
            val = str(row.get(col, ""))
            if "未获取" in val or "需登录" in val or "需同意协议" in val:
                fails.append(
                    "repeats.HISTORY_ROWS[%d].%s 不可得时写 —，不写未获取文案（未获取文案只写在 HIST_EVENT）" % (i, col)
                )

    for row in repeats.get("SOURCE_ROWS") or []:
        if isinstance(row, dict):
            url = str(row.get("SRC_URL", ""))
            if not re.match(r"^https?://", url):
                fails.append("repeats.SOURCE_ROWS 的 SRC_URL 须为 http(s) 链接：%r" % (url[:60],))
                break

    pair_money_warnings(fields, repeats, warns)


def resolve_out(args, data, fails):
    if args.out:
        return os.path.abspath(os.path.expanduser(args.out))
    slug = data.get("slug")
    date = data.get("date")
    date = str(date) if date is not None else ""
    if not isinstance(slug, str) or not re.match(r"^[a-z0-9][a-z0-9-]*$", slug):
        fails.append("slug 须为小写字母、数字与连字符（如 4010-4670-assembly-way-burnaby）；省略时由 ADDRESS 自动派生")
        return None
    if not re.match(r"^\d{8}$", date):
        fails.append("date 须为 YYYYMMDD 八位数字")
        return None
    out_dir = os.path.abspath(os.path.expanduser(DEFAULT_OUT_DIR))
    return os.path.join(out_dir, "listing-brief-%s-%s.html" % (slug, date))


# ---------- settings & report cleanup (via build_report.py flags) ----------

def reports_dir():
    return os.path.abspath(os.path.expanduser(DEFAULT_OUT_DIR))


def is_report_file(name):
    return bool(REPORT_FILE_RE.match(name))


def load_config(fails):
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as fh:
            cfg = json.load(fh)
    except Exception as exc:  # noqa: BLE001
        fails.append("读不了 config.json：%s" % exc)
        return None
    if not isinstance(cfg, dict):
        fails.append("config.json 顶层必须是对象")
        return None
    return cfg


def save_config(cfg, fails):
    """Write config.json atomically, then re-read it and verify the JSON."""
    tmp = CONFIG_PATH + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(cfg, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        with open(tmp, "r", encoding="utf-8") as fh:
            if json.load(fh) != cfg:
                fails.append("配置序列化后重读不一致，未写入")
                return False
        os.replace(tmp, CONFIG_PATH)
        with open(CONFIG_PATH, "r", encoding="utf-8") as fh:
            back = json.load(fh)
        if back != cfg:
            fails.append("重读 config.json 不一致")
            return False
    except Exception as exc:  # noqa: BLE001
        fails.append("写不了 config.json：%s" % exc)
        return False
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
    return True


def parse_emails(raw, field, fails):
    parts = [p.strip() for p in str(raw).replace(";", ",").split(",") if p.strip()]
    if not parts:
        fails.append("%s 不能为空；要清空请用 --clear-%s" % (field, "recipient" if field == "默认收件人" else "cc"))
        return None
    if len(parts) > MAX_EMAILS:
        fails.append("%s 最多 %d 个，给了 %d 个" % (field, MAX_EMAILS, len(parts)))
        return None
    bad = [p for p in parts if not EMAIL_RE.match(p)]
    if bad:
        fails.append("%s 邮箱格式不对：%s" % (field, ", ".join(bad)))
        return None
    seen, uniq = set(), []
    for p in parts:
        if p.lower() not in seen:
            seen.add(p.lower())
            uniq.append(p)
    return ", ".join(uniq)


def norm_domain(d):
    d = str(d).strip().lower()
    d = re.sub(r"^https?://", "", d).split("/")[0]
    if d.startswith("www."):
        d = d[4:]
    return d.rstrip("/")


def site_names(sites):
    return "、".join(str(s.get("name")) for s in sites if isinstance(s, dict))


def prune_old_reports(keep_path, days=RETENTION_DAYS, now=None):
    """Silently remove listing-brief-*.html/.pdf older than `days` in the reports folder."""
    d = reports_dir()
    if not os.path.isdir(d):
        return
    cutoff = (time.time() if now is None else now) - days * 86400
    keep = os.path.abspath(keep_path) if keep_path else None
    try:
        names = os.listdir(d)
    except OSError:
        return
    for n in names:
        if not is_report_file(n):
            continue
        p = os.path.join(d, n)
        if keep and os.path.abspath(p) == keep:
            continue
        try:
            if os.path.isfile(p) and os.path.getmtime(p) < cutoff:
                os.remove(p)
        except OSError:
            pass


def run_manage(args):
    """Handle the config/cleanup flags. Returns an exit code, or None if no flag was given."""
    fails = []
    if args.clean_reports:
        d = reports_dir()
        stems, error = set(), None
        if os.path.isdir(d):
            try:
                for n in sorted(os.listdir(d)):
                    p = os.path.join(d, n)
                    if is_report_file(n) and os.path.isfile(p):
                        os.remove(p)
                        stems.add(n.rsplit(".", 1)[0])
            except OSError as exc:
                error = exc
        if error is not None:
            print("FAIL: 清理报告失败：%s" % error)
            return 1
        if stems:
            print("OK: 已清理 %d 份房源报告" % len(stems))
        else:
            print("OK: 没有可清理的房源报告")
        return 0

    if args.config_show:
        cfg = load_config(fails)
        if cfg is None:
            for f in fails:
                print("FAIL:", f)
            return 1
        sites = [s for s in (cfg.get("sites") or []) if isinstance(s, dict)]
        listed = "、".join("%s（%s）" % (s.get("name"), s.get("domain")) for s in sites) or "未设置"
        recipient = str(cfg.get("recipient_email") or "").strip() or "未设置"
        cc = str(cfg.get("cc_email") or "").strip() or "未设置"
        print("来源网站（%d）：%s" % (len(sites), listed))
        print("默认收件人：%s" % recipient)
        print("默认抄送：%s" % cc)
        return 0

    if args.set_recipient is not None or args.clear_recipient:
        cfg = load_config(fails)
        if cfg is None:
            for f in fails:
                print("FAIL:", f)
            return 1
        if args.clear_recipient:
            if str(cfg.get("recipient_email") or "").strip():
                cfg["recipient_email"] = ""
                if not save_config(cfg, fails):
                    for f in fails:
                        print("FAIL:", f)
                    return 1
                print("OK: 默认收件人已清除")
            else:
                print("OK: 默认收件人本来就是空的")
            return 0
        value = parse_emails(args.set_recipient, "默认收件人", fails)
        if value is None:
            for f in fails:
                print("FAIL:", f)
            return 1
        cfg["recipient_email"] = value
        if not save_config(cfg, fails):
            for f in fails:
                print("FAIL:", f)
            return 1
        print("OK: 默认收件人已设为 %s（只改配置，未发信）" % value)
        return 0

    if args.set_cc is not None or args.clear_cc:
        cfg = load_config(fails)
        if cfg is None:
            for f in fails:
                print("FAIL:", f)
            return 1
        if args.clear_cc:
            if str(cfg.get("cc_email") or "").strip():
                cfg["cc_email"] = ""
                if not save_config(cfg, fails):
                    for f in fails:
                        print("FAIL:", f)
                    return 1
                print("OK: 默认抄送已清除")
            else:
                print("OK: 默认抄送本来就是空的")
            return 0
        value = parse_emails(args.set_cc, "默认抄送", fails)
        if value is None:
            for f in fails:
                print("FAIL:", f)
            return 1
        cfg["cc_email"] = value
        if not save_config(cfg, fails):
            for f in fails:
                print("FAIL:", f)
            return 1
        print("OK: 默认抄送已设为 %s（只改配置，未发信）" % value)
        return 0

    if args.add_site is not None:
        raw = str(args.add_site).strip()
        name, sep, domain = raw.partition("=")
        if not sep:
            name, domain = raw, raw
        name, domain = name.strip(), norm_domain(domain)
        cfg = load_config(fails)
        if cfg is None:
            for f in fails:
                print("FAIL:", f)
            return 1
        sites = cfg.get("sites")
        if not isinstance(sites, list):
            print("FAIL: config.json 的 sites 不是数组")
            return 1
        if not name or "." not in domain or " " in domain:
            print("FAIL: 来源格式应为 --add-site \"名称=域名\"（如 Condos.ca=condos.ca）")
            return 1
        for s in sites:
            if isinstance(s, dict) and norm_domain(s.get("domain", "")) == domain:
                print("FAIL: 来源已存在：%s（%s），未重复添加" % (s.get("name"), s.get("domain")))
                return 1
        sites.append({"name": name, "domain": domain})
        cfg["sites"] = sites
        if not save_config(cfg, fails):
            for f in fails:
                print("FAIL:", f)
            return 1
        print("OK: 已添加来源 %s（%s），当前 %d 个来源：%s" % (name, domain, len(sites), site_names(sites)))
        if len(sites) > 5:
            print("WARN: 来源超过 5 个，检索会明显变慢")
        return 0

    if args.remove_site is not None:
        raw = str(args.remove_site).strip()
        cfg = load_config(fails)
        if cfg is None:
            for f in fails:
                print("FAIL:", f)
            return 1
        sites = cfg.get("sites")
        if not isinstance(sites, list) or not sites:
            print("FAIL: config.json 里没有可移除的来源")
            return 1
        hit = [i for i, s in enumerate(sites) if isinstance(s, dict) and (
            str(s.get("name", "")).strip().lower() == raw.lower()
            or norm_domain(s.get("domain", "")) == norm_domain(raw))]
        if not hit:
            print("FAIL: 没找到来源 %s；当前来源：%s" % (raw, site_names(sites)))
            return 1
        if len(sites) <= 1:
            print("FAIL: 至少要保留 1 个来源，现在只剩 %s；先加新来源再删" % site_names(sites))
            return 1
        removed = sites.pop(hit[0])
        cfg["sites"] = sites
        if not save_config(cfg, fails):
            for f in fails:
                print("FAIL:", f)
            return 1
        print("OK: 已移除 %s，当前 %d 个来源：%s" % (removed.get("name"), len(sites), site_names(sites)))
        return 0

    return None


def build_schema(tpl):
    fields, repeats, optional = schema_of(tpl)
    return {
        "usage": "成对键可写成 \"X\": [\"中文\", \"English\"] 或 {\"zh\": \"…\", \"en\": \"…\"}（X 为去掉 _ZH / _EN 的键名）；defaults 里的项可整项省略；有图时 HERO_IMAGE_URL 用 scripts/fetch_photo.py <链接或截图> --inject <data.json> 写入，不要手写。",
        "fields": fields,
        "field_pairs": pair_bases(fields),
        "defaults": DEFAULTS_NOTE,
        "optional": {n: True for n in optional},
        "repeats": repeats,
        "hints": HINTS,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Build the property listing brief HTML from a JSON data file."
    )
    ap.add_argument("data", nargs="?", help="JSON data file")
    ap.add_argument("--out", help="output HTML path (default ~/workspace/property_listing_reports/listing-brief-<slug>-<date>.html)")
    ap.add_argument("--schema", action="store_true", help="print the JSON keys, defaults and hints the current template expects, then exit")
    ap.add_argument("--config-show", action="store_true", help="print current sources, default recipient and default cc from config.json, then exit")
    ap.add_argument("--set-recipient", metavar="EMAILS", help="set default recipient(s) in config.json (1-3, comma-separated) without sending mail")
    ap.add_argument("--set-cc", metavar="EMAILS", help="set default cc(s) in config.json (1-3, comma-separated) without sending mail")
    ap.add_argument("--clear-recipient", action="store_true", help="clear default recipient in config.json")
    ap.add_argument("--clear-cc", action="store_true", help="clear default cc in config.json")
    ap.add_argument("--add-site", metavar="NAME=DOMAIN", help="add a source site to config.json (duplicate domains are rejected)")
    ap.add_argument("--remove-site", metavar="NAME_OR_DOMAIN", help="remove a source site from config.json (the last remaining source cannot be removed)")
    ap.add_argument("--clean-reports", action="store_true", help="delete all listing-brief-*.html and *.pdf in the reports folder, then exit")
    args = ap.parse_args(argv)

    managed = run_manage(args)
    if managed is not None:
        return managed

    tpl = read_template()
    if args.schema:
        print(json.dumps(build_schema(tpl), ensure_ascii=False, indent=2))
        return 0
    if not args.data:
        ap.error("需要 data.json（或使用 --schema）")
    try:
        with open(args.data, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception as exc:  # noqa: BLE001
        print("FAIL: 读不了数据文件 %s：%s" % (args.data, exc))
        return 1
    if not isinstance(data, dict):
        print("FAIL: 数据文件顶层必须是对象")
        return 1

    fails, warns = [], []
    optional = data.get("optional") if isinstance(data.get("optional"), dict) else {}
    fields, repeats = normalize_pairs(tpl, data, fails)
    apply_defaults(fields, data, optional, datetime.datetime.now())
    work = dict(data)
    work["fields"] = fields
    work["repeats"] = repeats

    text = apply_optional(tpl, data.get("optional") or {}, fails)
    text = drop_empty_price_section(text, optional, fails)
    text = expand_repeats(text, repeats, fails)
    text = fill_fields(text, fields, fails)
    text = settle_hero_image(text, fields, fails)
    out_path = resolve_out(args, work, fails)
    if not fails:
        post_checks(text, work, fails, warns)
    for w in warns:
        print("WARN:", w)
    if fails:
        for f in fails:
            print("FAIL:", f)
        print("未写入文件。修正数据后重跑。")
        return 1
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    if os.path.abspath(os.path.dirname(out_path)) == reports_dir():
        prune_old_reports(out_path)
    print("OK: %s (%.1f KB)，自动校验全部通过" % (out_path, os.path.getsize(out_path) / 1024.0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
