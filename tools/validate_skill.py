#!/usr/bin/env python3
"""Validate the property_listing_report skill package for Meta Muse.

Stdlib only. Checks the Muse native custom-skill format:
  <skill_folder>/{skill.yaml, SKILL.md, config.json, assets/report-template.html,
                  scripts/build_report.py, scripts/fetch_photo.py,
                  references/sources.md, references/placeholder-spec.md,
                  references/troubleshooting.md}
The install location is chosen by Muse; nothing here assumes a fixed path.

Usage:
  python3 tools/validate_skill.py <skill_folder> [--zip <zip>] [--report <report.html>]
"""
import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
import zipfile
import urllib.parse
from html.parser import HTMLParser

RESULTS = []
TINY_JPEG = ("/9j/4AAQSkZJRgABAQEAYABgAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0a"
             "HBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/2wBDAQkJCQwLDBgNDRgyIRwhMjIyMjIy"
             "MjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjIyMjL/wAARCAABAAEDASIA"
             "AhEBAxEB/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQA"
             "AAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3"
             "ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWm"
             "p6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/8QAHwEA"
             "AwEBAQEBAQEBAQAAAAAAAAECAwQFBgcICQoL/8QAtREAAgECBAQDBAcFBAQAAQJ3AAECAxEEBSEx"
             "BhJBUQdhcRMiMoEIFEKRobHBCSMzUvAVYnLRChYkNOEl8RcYGRomJygpKjU2Nzg5OkNERUZHSElK"
             "U1RVVldYWVpjZGVmZ2hpanN0dXZ3eHl6goOEhYaHiImKkpOUlZaXmJmaoqOkpaanqKmqsrO0tba3"
             "uLm6wsPExcbHyMnK0tPU1dbX2Nna4uPk5ebn6Onq8vP09fb3+Pn6/9oADAMBAAIRAxEAPwD3+iii"
             "gD//2Q==")


def check(ok, label, detail=""):
    RESULTS.append((bool(ok), label, detail))
    mark = "PASS" if ok else "FAIL"
    line = "[%s] %s" % (mark, label)
    if detail:
        line += " — " + str(detail)
    print(line)
    return bool(ok)


def read_text(path):
    raw = open(path, "rb").read()
    assert raw[:3] != b"\xef\xbb\xbf", "BOM present: %s" % path
    assert b"\r\n" not in raw, "CRLF present: %s" % path
    return raw.decode("utf-8")


def parse_flat_yaml(text):
    data = {}
    for ln in text.split("\n"):
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        assert not ln.startswith("\t"), "tab indentation in YAML"
        m = re.match(r"^([A-Za-z0-9_]+):\s*(.*)$", ln)
        assert m, "unexpected YAML line: %r" % ln
        key, val = m.group(1), m.group(2).strip()
        if val in ("true", "false"):
            data[key] = val == "true"
        elif val.startswith('"'):
            assert val.endswith('"'), "unterminated quote for key %s" % key
            data[key] = json.loads(val)
        else:
            data[key] = val
    return data


def validate_folder(folder, label, expect_name=None):
    folder_base = os.path.basename(os.path.normpath(folder))
    base = expect_name or folder_base
    print("\n== %s (%s)" % (label, folder))
    if expect_name is not None and label != "source":
        check(folder_base == expect_name, "%s folder basename == %s" % (label, expect_name), folder_base)

    # ---------- layout ----------
    req = ["skill.yaml", "SKILL.md", "config.json", "assets/report-template.html",
           "scripts/build_report.py", "scripts/fetch_photo.py", "references/sources.md",
           "references/placeholder-spec.md", "references/troubleshooting.md"]
    for r in req:
        check(os.path.isfile(os.path.join(folder, r)), "%s exists: %s" % (label, r))
    check(bool(re.match(r"^[a-z0-9_]+$", base)), "%s skill name is snake_case (lowercase letters, digits, underscore)" % label, base)
    files = []
    for root, dirs, names in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__")]
        for n in names:
            files.append(os.path.relpath(os.path.join(root, n), folder).replace(os.sep, "/"))
    allowed_extra = {"assets/favicon.svg", "README.md", "sample-report.html"}
    stray = [f for f in files if f not in req and f not in allowed_extra and not f.startswith("tools/")]
    check(not stray, "%s has no stray files" % label, stray or sorted(files))
    stray_py = [f for f in files if f.startswith("assets/") and f.endswith(".py")]
    check(not stray_py, "%s keeps Python scripts out of assets/ (all under scripts/)" % label, stray_py)
    files = [f for f in files if f in req or f in allowed_extra]

    # ---------- encodings ----------
    for r in files:
        p = os.path.join(folder, r)
        raw = open(p, "rb").read()
        ok = raw[:3] != b"\xef\xbb\xbf" and b"\r\n" not in raw
        try:
            raw.decode("utf-8")
        except UnicodeDecodeError:
            ok = False
        check(ok, "%s UTF-8 / no BOM / LF: %s" % (label, r))

    # ---------- skill.yaml ----------
    y = parse_flat_yaml(read_text(os.path.join(folder, "skill.yaml")))
    need = ["name", "title", "description", "category", "include_in_prompt"]
    check(all(k in y for k in need), "%s skill.yaml has all required keys" % label, list(y.keys()))
    check(y.get("name") == base, "%s skill.yaml name == folder name" % label, y.get("name"))
    check(isinstance(y.get("title"), str) and 2 <= len(y["title"]) <= 80, "%s title length ok" % label, len(y.get("title", "")))
    d = y.get("description", "")
    check(isinstance(d, str) and 40 <= len(d) <= 1024, "%s description length 40-1024 (Muse cap 1024)" % label, len(d))
    check(len(y) == len(need), "%s skill.yaml has no unknown keys" % label, len(y))
    check(y.get("include_in_prompt") in (True, False), "%s include_in_prompt is boolean" % label, y.get("include_in_prompt"))
    check(y.get("include_in_prompt") is False, "%s include_in_prompt is false (not pinned into every prompt)" % label, y.get("include_in_prompt"))
    for kw in ["地址", "房源链接", "MLS", "report", "brief", "summary", "报告", "简报",
               "房源设置", "默认收件人", "清理房源报告", "listing sources", "default recipient"]:
        check(kw in d, "%s description mentions trigger keyword %r" % (label, kw))

    # ---------- SKILL.md ----------
    s = read_text(os.path.join(folder, "SKILL.md"))
    lines = s.split("\n")
    check(not s.startswith("---"), "%s SKILL.md has no YAML frontmatter" % label)
    check(lines[0].startswith("# ") and y["title"].split(" · ")[-1] in lines[0], "%s SKILL.md opens with # title" % label, lines[0])
    h2 = [l for l in lines if l.startswith("## ")]
    check(len(h2) >= 3, "%s SKILL.md has >=3 level-2 sections" % label, len(h2))
    check(40 <= len(lines) <= 260, "%s SKILL.md stays slim: 40-260 lines" % label, len(lines))
    check(len(s.encode("utf-8")) <= 32 * 1024, "%s SKILL.md stays slim: <= 32 KB (raised from 24 KB; settings & cleanup)" % label, round(len(s.encode("utf-8")) / 1024, 1))
    check(not re.search(r"[\u2460-\u2473]|[（(]\s*[1-9]\s*[)）]", s),
          "%s SKILL.md uses no circled or bracketed numbering" % label)
    bad = re.findall(r"\{\{|\}\}|\bTODO\b|\bFIXME\b|\bTBD\b|XXX", s)
    check(not bad, "%s SKILL.md has no placeholder markers" % label, bad[:5])
    check("property-listing-report" not in s and "property-listing-report" not in y.get("description", ""),
          "%s no leftover kebab-case skill name" % label)
    check(h2 and h2[-1].strip() == "## Available connectors", "%s closing ## Available connectors section" % label, h2[-1] if h2 else "")
    check("custom-skills" not in s, "%s SKILL.md does not hardcode the skill install path" % label)
    check("本文件 `SKILL.md` 所在目录" in s, "%s SKILL.md defines skill directory as the folder holding SKILL.md" % label)
    for rel in ["assets/report-template.html", "scripts/build_report.py", "scripts/fetch_photo.py",
                "config.json", "skill.yaml", "references/sources.md", "references/placeholder-spec.md",
                "references/troubleshooting.md"]:
        check(rel in s, "%s SKILL.md names relative file %s" % (label, rel))
    check("~/workspace/property_listing_reports/" in s, "%s SKILL.md names reports output path ~/workspace/property_listing_reports/" % label)
    CD_PREFIX = 'cd "<技能目录>" && '
    check(CD_PREFIX + "python3 scripts/build_report.py" in s and "--schema" in s,
          "%s SKILL.md gives build command (quoted cd into skill dir) and schema mode" % label)
    check(CD_PREFIX + "python3 scripts/fetch_photo.py" in s and "--inject" in s,
          "%s SKILL.md explains photo injection via fetch_photo.py (quoted cd into skill dir)" % label)
    bare_cmds = []
    for m in re.finditer(r"python3 scripts/(?:build_report|fetch_photo)\.py", s):
        prefix = s[max(0, m.start() - len(CD_PREFIX)):m.start()]
        bare_cmds.append(prefix == CD_PREFIX)
    check(len(bare_cmds) >= 3 and all(bare_cmds),
          "%s every script command in SKILL.md changes into the skill dir first" % label, bare_cmds)
    check("授权提示" in s and "点「允许」" in s, "%s SKILL.md tells the user to approve Muse's send-permission prompt" % label)
    check("`@muse.ai`" in s and "Muse Mail" in s and "muse-mail mailbox get" in s and "mailbox create" in s
          and "三条路都没有" in s
          and "设置 → 连接器" in s and "未连接邮箱" not in s
          and "设置你的邮箱地址" not in s and "set up your email address" not in s,
          "%s SKILL.md sends via Muse's own @muse.ai address first and, when unavailable, offers to create Muse Mail in place (mailbox get / create) instead of pointing to app setup, with connector fallback" % label)
    check("不主动安排退信检查" in s and "不设定时提醒" in s and "不建定时任务" in s
          and "用 Muse 提醒" not in s and "2 分钟后的单次复查" not in s and "发送前记下发送时刻" not in s,
          "%s SKILL.md sends-accepted report does not schedule any bounce recheck or reminder" % label)
    check("一个详情页只读一次" in s, "%s SKILL.md says read each detail page once" % label)
    check("合并登录提示" in s and "只发一条合并提示" in s and "任意时刻最多一条待处理登录提示" in s,
          "%s SKILL.md serialises/merges login prompts across sources" % label)
    check("时间盒" in s and "登录墙按 1.0 发提示等用户，其余降级" in s and "停止重试并降级" not in s,
          "%s SKILL.md timebox sends login walls to the 1.0 prompt instead of downgrading straight away, and downgrades other blocks" % label)
    check("每个来源各发起一个浏览器任务" in s and "同一轮一起发出" in s and "browser.spawn_task" in s
          and "同时打开各来源，不串行等待" not in s and "不要只用一个任务逐站串着开" in s
          and "每个来源在自己的任务里打开详情页并读取" in s,
          "%s SKILL.md dispatches one browser task per source in the same turn (parallel), not one after another" % label)
    check("以云浏览器页面为准" in s and "各来源都由自己的浏览器任务在云浏览器里打开并读取" in s
          and "判读一律以打开的页面为准" in s and "不用搜索结果、搜索摘录或纯文本抓取" in s
          and "`browser.open`" in s and "也不凭它们认定有没有登录墙" in s and "停在要登录的这页" in s,
          "%s SKILL.md reads each source in the cloud browser and never judges a login wall from search snippets or plain-text fetches" % label)
    check("发提示前，要用户操作的页必须在窗口里" in s and "切到窗口当前页" in s and "不是别的来源" in s
          and "显示 `(Agreement required)` 的打码页" in s and "先打开、切好再发提示" in s
          and "点名是哪一站的页面" not in s,
          "%s SKILL.md requires the login or agreement page to be the active page in the browser window before prompting" % label)
    check("这页要登录才能看全（HouseSigma）" in s and "点 HouseSigma 那张浏览器卡片下方的按钮" in s
          and "窗口里已经停在要登录的这页" in s
          and "下方模板以 HouseSigma 为例；把「HouseSigma」换成实际要登录的那一站，卡片名一并换" in s
          and "只有一站时，第 1 条写它那张浏览器卡片" in s
          and "点任一浏览器卡片下方的按钮" in s,
          "%s SKILL.md names the site and its browser card in the login prompt, says the window already shows the page to sign in on, marks HouseSigma as the example to substitute, and names either card when several sources need a login" % label)
    check("哪些站点、哪些字段需要登录或同意协议见 `references/sources.md`" in s
          and "各站触发字段见 `references/sources.md`" in s
          and "下方模板以 HouseSigma 为例；把「HouseSigma」换成实际出现协议门的站，卡片名一并换" in s
          and "HouseSigma 的挂牌历史与 Realtor.ca 的部分资料需登录后才完整" not in s
          and "（HouseSigma 历史、估值等）" not in s,
          "%s SKILL.md keeps site-specific login/agreement facts in references/sources.md and uses HouseSigma only as a marked example" % label)
    check("用完就关页" in s and "复用已开的页" in s and "读完、抽完字段就关掉它的页" in s and "不留本轮打开的页" in s
          and "多轮任务也不累积" in s and "关页不影响" in s and "开着不关" not in s,
          "%s SKILL.md closes each source page after reading and leaves no tabs from the run behind (reuse open pages, keep login/agreement page only until re-read)" % label)
    check("窗口里已经停在要同意协议的这页" in s and "也不直接记未获取" in s
          and "不同意或没法同意（看不见协议或没有同意按钮）就回我一句" in s and "说看不见协议或没有同意按钮" in s
          and "先登录，登录后再看协议并选择" in s and "点浏览器卡片下方的按钮打开窗口（「打开浏览器」" not in s,
          "%s SKILL.md agreement prompt names the HouseSigma card, says the window already shows the agreement page, never gives up without asking, and orders login before the agreement when merged" % label)
    check("拒绝写「用户未同意协议」" in s and "其余写「需同意协议」" in s and "都记「未获取（需同意协议）」" in s
          and "需同意协议，未获取" not in s and "需登录查看，未获取" not in s
          and "未获取（需登录）" in s and "未获取（需同意协议）" in s,
          "%s SKILL.md records agreement outcomes in the caveats (declined vs unanswered), uses the placeholder-spec not-retrieved wording, and never silently drops masked fields" % label)
    check("回确认词且控制权已交还" in s and "只回确认词、还没交还的，按「接管与交还」提醒一次" in s,
          "%s SKILL.md only re-reads after control is actually handed back, and reminds the user once if they replied without clicking Done or closing the window" % label)
    check("## 进度反馈" in s and "不编号" in s and "每进入一步先发一行进度" in s and "不用「1/4」" in s and "空等" in s
          and "4 步计划" not in s and "1/4 正在检索" not in s,
          "%s SKILL.md shows an unnumbered plan and one-line progress updates without step numbering" % label)
    check("原生任务或计划工具" in s and "侧栏" in s, "%s SKILL.md syncs step status to Muse's native task/plan display" % label)
    check("协议门由用户决定" in s and "不代点同意或拒绝" in s and "请用户本人看协议并选择" in s
          and "你帮我点同意" in s and "不解读协议内容、不建议同意与否" in s
          and "协议门不是登录门" not in s and "不请用户登录、不点同意" not in s,
          "%s SKILL.md lets the user review the HouseSigma agreement in the controlled window and choose; the agent never clicks for them" % label)
    check("能反映房屋本身面貌" in s and "航拍" in s and "户型图" in s and "不盲取第一张" in s,
          "%s SKILL.md requires a photo that shows the home itself (skips aerial/floor-plan images)" % label)
    check("优先 Realtor.ca 图库照片" in s, "%s SKILL.md prefers Realtor.ca's small gallery photos" % label)
    check("1MB" in s and "1.6MB" in s and "python3 -m pip install --user Pillow" in s,
          "%s SKILL.md states the 1 MB photo / 1.6 MB HTML limits and the Pillow install attempt" % label)
    check("muse.connector_search" in s and "muse.skill_search" in s, "%s SKILL.md names connector/skill search fallback" % label)
    check("「打开浏览器」" in s and "「打开预览」" in s and "点聊天里的「打开浏览器」" not in s and "点「控制浏览器」暂停我" not in s,
          "%s SKILL.md describes the browser card button as 打开浏览器 -> 打开预览 (same cloud browser), without inventing a fixed second button" % label)
    check("登完点「Done」把控制权交还给我" in s and "点好后点「Done」交还控制（直接关掉窗口也行）" in s
          and "交还控制权" in s and "不是停止任务" in s and "关掉预览窗口" in s
          and "不重复催" in s and "只在聊天里回「好了」不算交还" in s and "停止控制浏览器" not in s,
          "%s SKILL.md tells users to click Done (or close the viewer) to hand browser control back, not as a stop-task button, in both the login and agreement prompts" % label)
    check("以 Muse 设置的语言为准" in s and "设为其他任何语言就全程英文" in s and "只听用户明确提出的换语言要求" in s
          and "为打字方便发英文" in s and "仍回中文" in s
          and "跟随用户语言" not in s and "报告默认语言取本轮提问语言" not in s,
          "%s SKILL.md follows Muse's language setting (Chinese -> Chinese, any other language -> English) unless the user explicitly asks to switch; English typing in a Chinese UI does not switch" % label)
    check("不转 PDF" not in s and "HTML → PDF" in s and "PDF 预览版" in s and "listing-brief-<slug>-<YYYYMMDD>.pdf" in s,
          "%s SKILL.md exports the generated HTML to a same-name PDF preview (Muse HTML -> PDF), not 'no PDF'" % label)
    check("只挂 PDF 一个文件卡片" in s and "聊天附件只放 PDF 一个文件" in s and "PDF 只供聊天预览" in s,
          "%s SKILL.md shows only the PDF file card in chat (never PDF + HTML cards together)" % label)
    check("邮件附件固定为 HTML" in s and "不要附 PDF" in s and "发信附件永远是 HTML" in s,
          "%s SKILL.md pins the email attachment to the HTML file, not the PDF" % label)
    check("HTML 路径（文字写出）" not in s and "把 HTML 路径交给用户" not in s and "只给 HTML 路径" not in s
          and "属内部流程" in s and "不写进回复" in s and "不向用户汇报" in s,
          "%s SKILL.md keeps the HTML path and PDF self-check results internal (never shown to the user)" % label)
    check("## 设置与清理（不生成报告）" in s and "域词" in s and "先问一句" in s and "不手改 `config.json`" in s,
          "%s SKILL.md adds the settings & cleanup section with domain-word anchoring and script-only config writes" % label)
    check(all(k in s for k in ["--config-show", "--set-recipient", "--set-cc", "--clear-recipient", "--clear-cc",
                               "--add-site", "--remove-site", "--clean-reports"]),
          "%s SKILL.md routes settings and cleanup through build_report.py flags" % label)
    check("清理房源报告" in s and "已清理 N 份房源报告" in s and "没有可清理的房源报告" in s,
          "%s SKILL.md defines the clear-reports command and its one-line result" % label)
    check("至少保留 1 个" in s and "先加后删" in s and "按域名查重" in s and "超过 5 个" in s,
          "%s SKILL.md keeps at least one source, dedupes by domain and warns past five sources" % label)
    check("超过 30 天" in s and "静默" in s and "不回报" in s and "不提示" in s,
          "%s SKILL.md auto-prunes reports older than 30 days silently (no user-facing notice)" % label)
    check("打不开" in s and "更新技能包会重置" in s and "只写配置，不发信" in s,
          "%s SKILL.md explains testing a new source before adding, settings reset on update, and config-only email writes" % label)
    check("只改房源设置或清理房源报告" in s and "不进报告流程" in s,
          "%s SKILL.md says settings/cleanup commands skip the report pipeline" % label)
    refs = {}
    for rp in ["references/sources.md", "references/placeholder-spec.md", "references/troubleshooting.md"]:
        refs[rp] = read_text(os.path.join(folder, rp))
        check("custom-skills" not in refs[rp], "%s %s does not hardcode the skill install path" % (label, rp))
    for rp in ["references/placeholder-spec.md", "references/troubleshooting.md"]:
        check("fetch_photo.py" in refs[rp], "%s %s mentions fetch_photo.py" % (label, rp))
    src_doc = refs["references/sources.md"]
    check("HouseSigma" in src_doc and "Realtor.ca" in src_doc and "MLS" in src_doc and "同构字段表" in src_doc,
          "%s references/sources.md holds per-site rules and the field table" % label)
    check(all(k in src_doc for k in ["Days on Market", "SigmaEstimate", "Agreement required", "id_listing", "Time on REALTOR.ca"]),
          "%s references/sources.md keeps the key site-specific caveats" % label)
    check("## 5. 封面照片" in src_doc and "航拍" in src_doc and "户型图" in src_doc and "Realtor.ca 优先" in src_doc and "85–170KB" in src_doc,
          "%s references/sources.md section 5 explains how to pick a real cover photo per site" % label)
    spec_doc = refs["references/placeholder-spec.md"]
    check("≤ 1MB" in spec_doc and "1.6MB" in spec_doc and "300KB" not in spec_doc and "600KB" not in spec_doc,
          "%s references/placeholder-spec.md carries the 1 MB / 1.6 MB limits (no stale 300KB/600KB)" % label)
    check(spec_doc.count('cd "<技能目录>" && python3 scripts/') >= 5 and "cd <技能目录>" not in spec_doc,
          "%s references/placeholder-spec.md commands quote the skill dir path" % label)
    trb_doc = refs["references/troubleshooting.md"]
    check("航拍" in trb_doc and "户型图" in trb_doc and "python3 -m pip install --user Pillow" in trb_doc and "300KB" not in trb_doc,
          "%s references/troubleshooting.md covers non-house photos and the Pillow install fallback" % label)
    check("两个文件卡片" in trb_doc and "PDF 导出失败" in trb_doc and "HTML 作附件" in trb_doc,
          "%s references/troubleshooting.md covers the single PDF card rule, PDF export failure and HTML attachment" % label)
    check("属内部流程" in trb_doc and "HTML 路径" in trb_doc and "不展示给用户" in trb_doc,
          "%s references/troubleshooting.md keeps HTML path / PDF self-check results out of user-facing replies" % label)
    check("打开浏览器" in trb_doc and "打开预览" in trb_doc and "同一个" in trb_doc,
          "%s references/troubleshooting.md explains 打开浏览器 / 打开预览 are the same cloud browser at different stages" % label)
    check("Done" in trb_doc and "交还" in trb_doc and "不是停止任务" in trb_doc and "只等待" in trb_doc
          and "只在聊天里回「好了」不算交还" in trb_doc,
          "%s references/troubleshooting.md explains Done hands browser control back (not stop task), that a chat reply alone is not enough, and that skipping it leaves Muse waiting" % label)
    check("打开浏览器却只看到别的站" in trb_doc and "切到窗口当前页" in trb_doc and "先把该页打开并切到前台再发提示" in trb_doc
          and "`browser.open`" in trb_doc,
          "%s references/troubleshooting.md covers 'login prompt for one site but the browser shows another site' (open/activate the right page before prompting)" % label)
    check("窗口里已停在要登录的这页" in trb_doc and "各站要登录的页都已在云浏览器里打开" in trb_doc,
          "%s references/troubleshooting.md says the login page is already open in the window when the prompt goes out" % label)
    check("很多旧标签页" in trb_doc and "用完就关页" in trb_doc and "同一房源复用已开的页" in trb_doc and "关页不影响登录态" in trb_doc,
          "%s references/troubleshooting.md covers leftover browser tabs across runs and says to close pages after reading" % label)
    check("也不直接记未获取" in trb_doc and "点 HouseSigma 那张浏览器卡片" in trb_doc and "说看不见协议 / 没有同意按钮" in trb_doc,
          "%s references/troubleshooting.md agreement row requires naming the card, an active agreement page and never giving up without asking" % label)
    check("也不直接记未获取" in src_doc and "先把该页切到窗口前台" in src_doc and "读完关页" in src_doc
          and "按 `SKILL.md` 1.0" in src_doc and "HouseSigma 的过往记录（Listing History / Price Changes）、估值等会出现" in src_doc
          and "部分资料需登录后才完整" in src_doc and "提示写 HouseSigma、点 HouseSigma 那张浏览器卡片" in src_doc,
          "%s references/sources.md holds per-site login/agreement triggers and field outcomes and points to SKILL.md 1.0 for the flow" % label)
    check("以 Muse 设置的语言为准" in trb_doc and "不触发换语言" in trb_doc and "为打字方便发英文" in trb_doc,
          "%s references/troubleshooting.md keeps dialogue/report language on Muse's setting unless the user asks to switch (English typing does not)" % label)
    check("没有域词" in trb_doc and "格式不对" in trb_doc and "更新技能包会整体覆盖重置" in trb_doc
          and "不回报、不提示" in trb_doc and "没有可清理的房源报告" in trb_doc and "至少保留 1 个" in trb_doc,
          "%s references/troubleshooting.md covers settings domain anchoring, email validation, update reset and silent auto-cleanup" % label)
    check("不主动安排退信检查" in trb_doc and "只认与本次发送对得上的退信" in trb_doc and "对不上则忽略" in trb_doc
          and "用户反馈没收到" in trb_doc,
          "%s references/troubleshooting.md keeps bounce handling passive (only on encounter or user report) with matching rules" % label)
    check("muse-mail mailbox create" in trb_doc and "内置邮件工具都没有" in trb_doc
          and "经用户确认" in trb_doc and "设置你的邮箱地址" not in trb_doc,
          "%s references/troubleshooting.md offers in-place Muse Mail creation after user-confirmed handle/name, not app setup guidance" % label)
    check("300KB" not in s and "600KB" not in s and "300 KB" not in s,
          "%s SKILL.md has no stale 300KB/600KB limits" % label)
    doc = s + "\n" + "\n".join(refs.values())
    check("需登录查看，未获取" not in doc and "需同意协议，未获取" not in doc
          and all("未获取（需登录）" in d and "未获取（需同意协议）" in d for d in (s, src_doc, trb_doc, spec_doc))
          and "Not retrieved (sign-in required)" in spec_doc and "Not retrieved (agreement required)" in spec_doc,
          "%s skill docs use the placeholder-spec not-retrieved wording everywhere (no legacy 需登录查看，未获取 / 需同意协议，未获取)" % label)

    # ---------- build_report.py (static) ----------
    bs = read_text(os.path.join(folder, "scripts", "build_report.py"))
    import ast
    try:
        tree = ast.parse(bs)
        mods = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                mods.update(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                mods.add(node.module.split(".")[0])
        allowed_mods = {"argparse", "base64", "datetime", "html", "json", "os", "re", "sys", "time", "unicodedata"}
        check(mods <= allowed_mods, "%s build_report.py imports stdlib only" % label, sorted(mods - allowed_mods))
    except SyntaxError as exc:
        check(False, "%s build_report.py parses cleanly" % label, exc)
    check("os.path.dirname(os.path.abspath(__file__))" in bs, "%s build_report.py locates the template relative to itself" % label)
    check("os.path.dirname(HERE)" in bs and '"assets", "report-template.html"' in bs,
          "%s build_report.py reads assets/report-template.html from the sibling assets/ folder" % label)
    check("assets/build_report.py" not in doc and "assets/fetch_photo.py" not in doc,
          "%s docs have no stale assets/ script paths (scripts live in scripts/)" % label)
    check("property_listing_reports" in bs and "os.makedirs" in bs, "%s build_report.py writes to ~/workspace/property_listing_reports and creates it" % label)
    for needle in ["DEFAULT_STAT_LABELS", "DEFAULT_DISCLAIMER_ZH", "derive_slug", "collapse_pairs", "pair_money_warnings"]:
        check(needle in bs, "%s build_report.py provides %s" % (label, needle))
    check("CONFIG_PATH" in bs and "RETENTION_DAYS = 30" in bs and "MAX_EMAILS = 3" in bs,
          "%s build_report.py defines config path, 30-day retention and 3-email cap" % label)
    for needle in ["--config-show", "--set-recipient", "--set-cc", "--clear-recipient", "--clear-cc",
                   "--add-site", "--remove-site", "--clean-reports", "run_manage"]:
        check(needle in bs, "%s build_report.py provides %s" % (label, needle))
    check("prune_old_reports(out_path)" in bs and "def prune_old_reports" in bs and "REPORT_FILE_RE" in bs,
          "%s build_report.py prunes >30-day listing-brief-*.html/.pdf after a successful write" % label)
    check("至少要保留 1 个来源" in bs and "未重复添加" in bs and "未发信" in bs,
          "%s build_report.py enforces one remaining source, rejects duplicate domains and notes config-only writes" % label)
    check("os.replace" in bs and "json.load(fh) != cfg" in bs,
          "%s build_report.py writes config.json atomically and re-reads it to verify the JSON" % label)
    check("Not retrieved (sign-in required)" in bs and "Not retrieved (agreement required)" in bs,
          "%s build_report.py --schema hint names both English not-retrieved wordings from placeholder-spec" % label)
    check("HIST_EVENT 用了旧写法" in bs and "未获取文案只写在 HIST_EVENT" in bs,
          "%s build_report.py rejects legacy not-retrieved wording in HISTORY_ROWS" % label)

    # ---------- fetch_photo.py (static) ----------
    fs = read_text(os.path.join(folder, "scripts", "fetch_photo.py"))
    try:
        ftree = ast.parse(fs)
        fmods = set()
        for node in ast.walk(ftree):
            if isinstance(node, ast.Import):
                fmods.update(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                fmods.add(node.module.split(".")[0])
        f_allowed = {"argparse", "base64", "io", "json", "os", "re", "shutil", "subprocess",
                     "sys", "tempfile", "urllib"}
        f_optional = {"PIL"}
        check(fmods <= (f_allowed | f_optional), "%s fetch_photo.py imports stdlib (PIL optional) only" % label,
              sorted(fmods - f_allowed - f_optional))
        check("PIL" in fmods, "%s fetch_photo.py offers Pillow compression" % label)
        check("ffmpeg" in fs, "%s fetch_photo.py offers ffmpeg fallback" % label)
    except SyntaxError as exc:
        check(False, "%s fetch_photo.py parses cleanly" % label, exc)
    check("MAX_BYTES = 1024 * 1024" in fs and "300 * 1024" not in fs and "300 KB" not in fs,
          "%s fetch_photo.py enforces the 1 MB photo limit (no stale 300 KB limit)" % label)
    check("pip install --user Pillow" in fs, "%s fetch_photo.py failure message points to the Pillow install fallback" % label)
    check("MAX_PHOTO_BYTES = 1024 * 1024" in bs and "MAX_HTML_BYTES = 1600 * 1024" in bs,
          "%s build_report.py allows a 1 MB photo inside a 1.6 MB report" % label)
    check('reconfigure(errors="replace")' in fs and 'reconfigure(errors="replace")' in bs,
          "%s scripts stay printable on non-UTF-8 consoles (stdout errors=replace)" % label)
    check("LONG_EDGE = 1280" in fs and "QUALITY = 80" in fs, "%s fetch_photo.py uses 1280 px / quality 80 targets" % label)
    check("HERO_IMAGE_URL" in fs and "HERO_PLACEHOLDER" in fs and "os.replace" in fs,
          "%s fetch_photo.py injects data URI and flips HERO_PLACEHOLDER atomically" % label)
    check("urllib.request" in fs and 're.match(r"^https?://"' in fs, "%s fetch_photo.py accepts http(s) URLs and local files" % label)

    # ---------- config.json ----------
    cfg = json.loads(read_text(os.path.join(folder, "config.json")))
    check(all(k in cfg for k in ["language", "currency", "browser_mode", "recipient_email", "cc_email", "sites"]),
          "%s config.json has required keys" % label, sorted(cfg.keys()))
    check(cfg.get("currency") == "CAD" and cfg.get("language") in ("zh-CN", "en"), "%s config currency/language ok" % label)
    check("以 Muse 设置的语言为准" in cfg.get("_note", "") and "兜底" in cfg.get("_note", ""),
          "%s config.json note says language follows Muse's setting and the value is only a fallback" % label)
    check("至少保留 1 个" in cfg.get("_note", "") and "按域名查重" in cfg.get("_note", "")
          and "超过 30 天" in cfg.get("_note", "") and "更新技能包会重置" in cfg.get("_note", ""),
          "%s config.json note documents min-one source, domain dedupe, 30-day cleanup and reset on skill update" % label)
    check(cfg.get("browser_mode") in ("auto", "cloud", "local"), "%s config browser_mode ok" % label, cfg.get("browser_mode"))
    check(isinstance(cfg.get("recipient_email"), str) and cfg.get("recipient_email") == "", "%s recipient_email starts empty (not forced)" % label, repr(cfg.get("recipient_email")))
    sites = cfg.get("sites") or []
    check(len(sites) >= 2 and all(isinstance(x, dict) and x.get("name") and x.get("domain") for x in sites),
          "%s config sites well-formed" % label, [(x.get("name"), x.get("domain")) for x in sites])
    check(all(set(x.keys()) == {"name", "domain"} for x in sites), "%s config sites entries are {name, domain}" % label)

    # ---------- template ----------
    tpl = read_text(os.path.join(folder, "assets", "report-template.html"))
    ph = sorted(set(re.findall(r"\{\{([A-Z0-9_]+)\}\}", tpl)))
    check(all(re.match(r"^[A-Z0-9_]+$", p) for p in ph), "%s template placeholders are UPPER_SNAKE" % label, len(ph))
    for p in ph:
        if p in doc:
            continue
        stem = p.rsplit("_", 1)[0]
        ok = stem + "_ZH" in doc or stem + "_EN" in doc or stem in doc
        check(ok, "%s skill docs cover placeholder %s" % (label, p))
    rep = re.findall(r"<!--\s*REPEAT:([A-Z_]+)\s*-->(.*?)<!--\s*/REPEAT:\1\s*-->", tpl, re.S)
    rep_names = [r[0] for r in rep]
    opens = re.findall(r"<!--\s*REPEAT:([A-Z_]+)\s*-->", tpl)
    closes = re.findall(r"<!--\s*/REPEAT:([A-Z_]+)\s*-->", tpl)
    check(sorted(opens) == sorted(closes) and len(rep) == len(opens), "%s template REPEAT blocks balanced" % label, sorted(set(opens)))
    for n in sorted(set(opens)):
        check(n in doc, "%s skill docs mention REPEAT block %s" % (label, n))
    opts = re.findall(r"<!--\s*OPTIONAL:([A-Z_]+)\s*-->", tpl)
    optc = re.findall(r"<!--\s*/OPTIONAL:([A-Z_]+)\s*-->", tpl)
    check(sorted(opts) == sorted(optc), "%s template OPTIONAL blocks balanced" % label, sorted(opts))
    for n in sorted(set(opts)):
        check(n in doc, "%s skill docs mention OPTIONAL block %s" % (label, n))
    m = re.search(r'<link rel="icon" type="image/svg\+xml" href="data:image/svg\+xml,([^"]+)">', tpl)
    ok_svg = False
    if m:
        try:
            root = ET.fromstring(urllib.parse.unquote(m.group(1)))
            ok_svg = root.tag.endswith("svg") and "viewBox" in root.attrib
        except Exception:
            ok_svg = False
    check(bool(m) and ok_svg, "%s template has valid inline SVG favicon" % label)
    m = re.search(r'<link rel="apple-touch-icon" href="data:image/png;base64,([^"]+)">', tpl)
    ok_png = False
    if m:
        try:
            png = base64.b64decode(m.group(1))
            ok_png = png[:8] == b"\x89PNG\r\n\x1a\n" and int.from_bytes(png[16:20], "big") == 180 and int.from_bytes(png[20:24], "big") == 180
        except Exception:
            ok_png = False
    check(bool(m) and ok_png, "%s template has 180x180 inline PNG apple-touch-icon" % label)
    pprint = re.search(r"@media print\{(.*?)\n  \}", tpl, re.S)
    ptext = pprint.group(1) if pprint else ""
    check('name="viewport" content="width=794"' in tpl and "@page{size:A4;margin:0}" in tpl
          and ".wrap{max-width:794px;margin:0 auto;padding:0 28px}" in tpl,
          "%s template fixes A4/794px layout so HTML on phone/PC, A4 print and PDF match" % label)
    check("@media (max-width:" not in tpl and not re.search(r"\d+(?:\.\d+)?vw\b", tpl),
          "%s template has no responsive breakpoints or viewport-relative font sizes" % label)
    check(".table-wrap{overflow:visible}" in ptext and "table.hist{min-width:0}" in ptext
          and "max-width:none" not in ptext and "background:#fff" not in ptext
          and ".block," not in ptext and "display:none !important" not in ptext,
          "%s template print rules change only overflow and page breaks (same margins, colors and layout)" % label)
    check('<img class="fig-img" src="{{HERO_IMAGE_URL}}" alt="">' in tpl,
          "%s template renders the cover photo as a real <img> (survives PDF export without backgrounds)" % label)
    check('class="fig-frame" style=' not in tpl and "background-image:url('{{HERO_IMAGE_URL}}'" not in tpl,
          "%s template does not paint the cover photo as a CSS background-image" % label)
    check(".fig-img{display:block;width:100%;max-width:100%;height:auto}" in tpl and "object-fit" not in tpl
          and "aspect-ratio" not in tpl and "inset:0" not in tpl,
          "%s template keeps the cover <img> a plain in-flow image (no aspect-ratio/object-fit/inset needed by some PDF exporters)" % label)
    check(".fig-frame{border-radius:18px;overflow:hidden}" in tpl and "box-shadow" not in tpl and "text-shadow" not in tpl,
          "%s template cover frame uses rounding only, no box-shadow/text-shadow (some PDF exporters paint shadows as solid black)" % label)
    check(".fig-ph{padding:17% 0;" in tpl,
          "%s template placeholder box sizes itself without aspect-ratio" % label)
    check("settle_hero_image" in bs and '"fig-img"' in bs,
          "%s build_report.py drops the hero <img> on the no-photo path and guards the markup" % label)
    check('if "aspect-ratio" in out or "object-fit" in out:' in bs and "流式 <img>" in bs,
          "%s build_report.py rejects covers that depend on aspect-ratio/object-fit" % label)
    check('if "box-shadow" in out or "text-shadow" in out:' in bs and "实心黑边" in bs,
          "%s build_report.py rejects box-shadow/text-shadow (PDF-safe)" % label)
    check('id="langswitch"' in tpl and "#langswitch:checked ~ .sheet .t-zh{display:none}" in tpl, "%s template CSS-only language switch" % label)
    check("http://" not in tpl.replace("http://www.w3.org", "") and "<script" not in tpl, "%s template has no external scripts or http assets" % label)

    # every visible text node in the template must be inside t-zh/t-en or built only from single-value placeholders
    class _BareText(HTMLParser):
        def __init__(self):
            HTMLParser.__init__(self)
            self.stack = []
            self.skip = 0
            self.bare = []

        def handle_starttag(self, tag, attrs):
            cls = dict(attrs).get("class", "") or ""
            self.stack.append((tag, cls))
            if tag in ("style", "script"):
                self.skip += 1

        def handle_endtag(self, tag):
            for k in range(len(self.stack) - 1, -1, -1):
                if self.stack[k][0] == tag:
                    if tag in ("style", "script"):
                        self.skip = max(0, self.skip - 1)
                    del self.stack[k:]
                    break

        def handle_data(self, data):
            if self.skip or not data.strip():
                return
            cls = " ".join(c for _, c in self.stack)
            if "t-zh" in cls or "t-en" in cls:
                return
            self.bare.append(data.strip())

    hp = _BareText()
    hp.feed(tpl)
    bad_bare = []
    for txt in hp.bare:
        names = re.findall(r"\{\{([A-Z0-9_]+)\}\}", txt)
        rest = re.sub(r"\{\{[A-Z0-9_]+\}\}", "", txt)
        if any(n.endswith(("_ZH", "_EN")) for n in names) or re.sub(r"[ ·\-–—/:,()]", "", rest).strip():
            bad_bare.append(txt[:60])
    check(len(hp.bare) >= 8 and not bad_bare,
          "%s template: all visible text is inside t-zh/t-en or built from single-value placeholders" % label,
          bad_bare[:5] or len(hp.bare))

    # ---------- runtime path simulation (install location is arbitrary) ----------
    fake_home = tempfile.mkdtemp(prefix="muse_sim_home_")
    sim_skill = os.path.join(fake_home, "muse-skills", base)
    for r in files:
        dst = os.path.join(sim_skill, r)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.abspath(os.path.join(folder, r)) != os.path.abspath(dst):
            open(dst, "wb").write(open(os.path.join(folder, r), "rb").read())
    check(os.path.isfile(os.path.join(sim_skill, "assets", "report-template.html")),
          "%s simulated install (arbitrary dir): template found relative to SKILL.md" % label)
    check(os.path.isfile(os.path.join(sim_skill, "config.json")),
          "%s simulated install (arbitrary dir): config found relative to SKILL.md" % label)
    # reports dir creatable
    rdir = os.path.join(fake_home, "workspace", "property_listing_reports")
    os.makedirs(rdir, exist_ok=True)
    check(os.path.isdir(rdir), "%s simulated install: ~/workspace/property_listing_reports creatable" % label)

    # ---------- build_report.py + fetch_photo.py runtime self-test (from the arbitrary install dir) ----------
    selftest_build(sim_skill, label, tpl)
    selftest_photo(sim_skill, label, tpl)

    # ---------- source identity hashes ----------
    hashes = {r: hashlib.sha256(open(os.path.join(folder, r), "rb").read()).hexdigest() for r in files}
    return dict(base=base, files=files, hashes=hashes, fake_home=fake_home, sim_skill=sim_skill)


def build_fixture(tpl):
    """Minimal valid data set derived from the template itself."""
    field_part = re.sub(r"<!--\s*REPEAT:([A-Z_]+)\s*-->.*?<!--\s*/REPEAT:\1\s*-->", "", tpl, flags=re.S)
    fields = {}
    for n in sorted(set(re.findall(r"\{\{([A-Z0-9_]+)\}\}", field_part))):
        if n == "LANG_EN_CHECKED":
            v = ""
        elif n == "HERO_IMAGE_URL":
            v = "data:image/jpeg;base64," + TINY_JPEG
        elif n == "GENERATED_DATE":
            v = "2026-12-31"
        elif n == "GENERATED_TIME":
            v = "12:00"
        elif n == "TITLE":
            v = "4010 - 4670 Assembly Way, Burnaby · 房源简报"
        elif n == "ADDRESS":
            v = "4010 - 4670 Assembly Way"
        elif n == "ADDRESS_SUB":
            v = "Burnaby, BC V5H 0H3"
        elif n == "HERO_IMAGE_CAPTION_ZH":
            v = "封面照片 · 来源 Example"
        elif n == "HERO_IMAGE_CAPTION_EN":
            v = "Cover photo · via Example"
        elif n == "BADGE_META_ZH":
            v = "MLS® W12345678 · 2 处来源核验"
        elif n == "BADGE_META_EN":
            v = "MLS® W12345678 · verified across 2 sources"
        elif n.endswith("_ZH"):
            v = "示例中文文本"
        elif n.endswith("_EN"):
            v = "Sample English text"
        elif n.endswith("_VALUE") or n == "HIST_PRICE":
            v = "$899,900"
        else:
            v = "示例值"
        fields[n] = v
    counts = {"FACT_ROWS": 8, "HIGHLIGHTS": 3, "HISTORY_ROWS": 2, "VALUATION_ROWS": 1,
              "SOURCE_ROWS": 2, "VERIFY_NOTES": 2, "CAVEATS": 4}
    repeats = {}
    for name, block in re.findall(r"<!--\s*REPEAT:([A-Z_]+)\s*-->(.*?)<!--\s*/REPEAT:\1\s*-->", tpl, re.S):
        keys = sorted(set(re.findall(r"\{\{([A-Z0-9_]+)\}\}", block)))
        rows = []
        for _ in range(counts.get(name, 1)):
            row = {}
            for k in keys:
                if k.endswith("_ZH"):
                    row[k] = "中文内容"
                elif k.endswith("_EN"):
                    row[k] = "English content"
                elif k == "SRC_URL":
                    row[k] = "https://example.com/listing"
                elif k == "SRC_NAME":
                    row[k] = "Example"
                elif k == "SRC_FETCHED":
                    row[k] = "2026-12-31 12:00 (UTC+8)"
                elif k == "HIST_DATE":
                    row[k] = "2026-01-01"
                elif k == "HIST_PRICE":
                    row[k] = "$899,900"
                elif k == "VALU_SOURCE":
                    row[k] = "Example · Estimate"
                else:
                    row[k] = "示例"
            rows.append(row)
        repeats[name] = rows
    return {
        "slug": "example-address",
        "date": "20261231",
        "optional": {"HIGHLIGHTS": True, "HISTORY": True, "VALUATION": True,
                     "VERIFY_NOTES": True, "HERO_PLACEHOLDER": False},
        "fields": fields,
        "repeats": repeats,
    }


def selftest_build(skill_dir, label, tpl):
    script = os.path.join(skill_dir, "scripts", "build_report.py")
    tmp = tempfile.mkdtemp(prefix="muse_build_test_")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")

    def run(args, extra_env=None):
        e = dict(env)
        if extra_env:
            e.update(extra_env)
        r = subprocess.run([sys.executable, script] + args, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, env=e)
        out = (r.stdout + r.stderr).decode("utf-8", "replace").strip()
        return r.returncode, out

    def write_json(name, obj):
        p = os.path.join(tmp, name)
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(obj, fh, ensure_ascii=False)
        return p

    try:
        rc, out = run(["--schema"])
        check(rc == 0 and "FACT_ROWS" in out and "SUMMARY_ZH" in out,
              "%s build_report.py --schema lists keys" % label, out[:200] if rc else "")
        try:
            schema = json.loads(out)
            check("field_pairs" in schema and "defaults" in schema and "hints" in schema
                  and len(schema.get("hints", {})) >= 35,
                  "%s build_report.py --schema gives pairs, defaults and hints" % label)
            he_hint = schema.get("hints", {}).get("HIST_EVENT", "")
            check("未获取（需登录）" in he_hint and "未获取（需同意协议）" in he_hint
                  and "Not retrieved (sign-in required)" in he_hint and "Not retrieved (agreement required)" in he_hint
                  and "需登录查看" not in he_hint and "需同意协议，未获取" not in he_hint,
                  "%s build_report.py --schema HIST_EVENT hint lists both not-retrieved wordings from placeholder-spec" % label)
        except Exception as exc:  # noqa: BLE001
            check(False, "%s build_report.py --schema is valid JSON" % label, exc)

        data = build_fixture(tpl)
        dpath = write_json("data.json", data)
        out_html = os.path.join(tmp, "out.html")
        rc, msg = run([dpath, "--out", out_html])
        ok = rc == 0 and os.path.isfile(out_html)
        check(ok, "%s build_report.py builds a valid report from fixture data" % label, msg[:300] if not ok else "")
        if ok:
            html = read_text(out_html)
            check("{{" not in html and "<!-- REPEAT" not in html and "<!-- OPTIONAL" not in html,
                  "%s fixture output keeps no placeholders or markers" % label)
            check("data:image/jpeg;base64," in html, "%s fixture output embeds the photo" % label)
            check('<img class="fig-img" src="data:image/jpeg;base64,' in html
                  and not re.search(r'background-image\s*:\s*url\([\'"]?data:image', html)
                  and "aspect-ratio" not in html and "object-fit" not in html
                  and "box-shadow" not in html and "text-shadow" not in html,
                  "%s fixture output embeds the cover photo as <img>, not a CSS background; no shadows" % label)
            check('rel="icon" type="image/svg+xml"' in html and 'id="langswitch"' in html,
                  "%s fixture output keeps favicon and CSS switch" % label)

        # non-UTF-8 console (e.g. legacy cp1252 Windows): status lines must not crash the build
        cp_html = os.path.join(tmp, "cp1252.html")
        rc_cp, out_cp = run([dpath, "--out", cp_html], {"PYTHONIOENCODING": "cp1252:strict"})
        check(rc_cp == 0 and os.path.isfile(cp_html) and "Traceback" not in out_cp,
              "%s build_report.py still succeeds when stdout is cp1252:strict" % label,
              out_cp[-200:] if rc_cp != 0 else "")

        # missing field rejected
        bad = json.loads(json.dumps(data))
        bad["fields"].pop("SUMMARY_EN")
        rc, _ = run([write_json("bad.json", bad), "--out", os.path.join(tmp, "bad.html")])
        check(rc != 0 and not os.path.isfile(os.path.join(tmp, "bad.html")),
              "%s build_report.py rejects a missing field and writes nothing" % label)

        # photo present but placeholder kept
        bad2 = json.loads(json.dumps(data))
        bad2["optional"]["HERO_PLACEHOLDER"] = True
        rc, _ = run([write_json("bad2.json", bad2), "--out", os.path.join(tmp, "bad2.html")])
        check(rc != 0, "%s build_report.py rejects photo present with placeholder kept" % label)

        # caption contradicts photo state
        bad3 = json.loads(json.dumps(data))
        bad3["fields"]["HERO_IMAGE_CAPTION_ZH"] = "主图未获取 · 以来源页面为准"
        bad3["fields"]["HERO_IMAGE_CAPTION_EN"] = "Photo not retrieved — see source pages"
        rc, _ = run([write_json("bad3.json", bad3), "--out", os.path.join(tmp, "bad3.html")])
        check(rc != 0, "%s build_report.py rejects a not-retrieved caption on a report that has a photo" % label)

        # >1 MB photo rejected by the builder
        big_photo = json.loads(json.dumps(data))
        big_photo["fields"]["HERO_IMAGE_URL"] = "data:image/jpeg;base64," + base64.b64encode(
            b"\xff\xd8\xff\xe0" + b"\x00" * (1025 * 1024)).decode("ascii")
        rc, out = run([write_json("bigphoto.json", big_photo), "--out", os.path.join(tmp, "bigphoto.html")])
        check(rc != 0 and "1 MB" in out, "%s build_report.py rejects an embedded photo over 1 MB" % label)

        # external photo URL rejected (report must work offline)
        bad4 = json.loads(json.dumps(data))
        bad4["fields"]["HERO_IMAGE_URL"] = "https://example.com/photo.jpg"
        rc, _ = run([write_json("bad4.json", bad4), "--out", os.path.join(tmp, "bad4.html")])
        check(rc != 0, "%s build_report.py rejects an external HERO_IMAGE_URL" % label)

        # badge source count mismatch rejected
        bad5 = json.loads(json.dumps(data))
        bad5["fields"]["BADGE_META_ZH"] = "MLS® W12345678 · 3 处来源核验"
        rc, _ = run([write_json("bad5.json", bad5), "--out", os.path.join(tmp, "bad5.html")])
        check(rc != 0, "%s build_report.py rejects a badge source count that disagrees with SOURCE_ROWS" % label)

        # legacy not-retrieved wording rejected; canonical wording + — accepted
        bad6 = json.loads(json.dumps(data))
        for row in bad6["repeats"]["HISTORY_ROWS"]:
            row["HIST_EVENT_ZH"] = "需同意协议，未获取"
            row["HIST_EVENT_EN"] = "Not retrieved (agreement required)"
        rc, out = run([write_json("bad6.json", bad6), "--out", os.path.join(tmp, "bad6.html")])
        check(rc != 0 and "旧写法" in out, "%s build_report.py rejects legacy not-retrieved wording in HIST_EVENT" % label)

        bad7 = json.loads(json.dumps(data))
        bad7["repeats"]["HISTORY_ROWS"][0]["HIST_PRICE"] = "需同意协议，未获取"
        rc, out = run([write_json("bad7.json", bad7), "--out", os.path.join(tmp, "bad7.html")])
        check(rc != 0 and "不可得时写 —" in out, "%s build_report.py rejects not-retrieved wording in HIST_PRICE / HIST_DATE (must be —)" % label)

        okw = json.loads(json.dumps(data))
        for row in okw["repeats"]["HISTORY_ROWS"]:
            row["HIST_DATE"] = "—"
            row["HIST_EVENT_ZH"] = "未获取（需同意协议）"
            row["HIST_EVENT_EN"] = "Not retrieved (agreement required)"
            row["HIST_PRICE"] = "—"
        rc, msg = run([write_json("okword.json", okw), "--out", os.path.join(tmp, "okword.html")])
        check(rc == 0, "%s build_report.py accepts the canonical not-retrieved wording and — placeholders" % label, msg[:200] if rc else "")

        # money token mismatch is a WARN, not a failure
        warn_data = json.loads(json.dumps(data))
        warn_data["fields"]["SUMMARY_ZH"] = "要价 $899,900，月管理费 $486"
        warn_data["fields"]["SUMMARY_EN"] = "Asking $899,000, monthly fee $486"
        rc, out = run([write_json("warn.json", warn_data), "--out", os.path.join(tmp, "warn.html")])
        check(rc == 0 and "WARN:" in out and "金额" in out,
              "%s build_report.py warns on _ZH/_EN money mismatch without failing" % label, out[:200] if rc else "")

        # no-photo path: HERO_IMAGE_URL may be omitted, placeholder kept, caption says not retrieved
        np_data = json.loads(json.dumps(data))
        np_data["optional"]["HERO_PLACEHOLDER"] = True
        np_data["fields"].pop("HERO_IMAGE_URL")
        np_data["fields"]["HERO_IMAGE_CAPTION_ZH"] = "主图未获取 · 以来源页面为准"
        np_data["fields"]["HERO_IMAGE_CAPTION_EN"] = "Photo not retrieved — see source pages"
        rc, msg = run([write_json("nophoto.json", np_data), "--out", os.path.join(tmp, "nophoto.html")])
        ok_np = rc == 0 and os.path.isfile(os.path.join(tmp, "nophoto.html"))
        check(ok_np, "%s build_report.py accepts the no-photo path with HERO_IMAGE_URL omitted" % label, msg[:200] if not ok_np else "")
        if ok_np:
            nhtml = read_text(os.path.join(tmp, "nophoto.html"))
            check("data:image/jpeg" not in nhtml and "fig-ph" in nhtml and '<img class="fig-img"' not in nhtml,
                  "%s no-photo output keeps the placeholder layer and embeds no photo <img>" % label)

        # paired shorthand + omitted defaults; slug/date derived into the default output path
        sd = json.loads(json.dumps(data))
        field_part = re.sub(r"<!--\s*REPEAT:([A-Z_]+)\s*-->.*?<!--\s*/REPEAT:\1\s*-->", "", tpl, flags=re.S)
        f_ph = set(re.findall(r"\{\{([A-Z0-9_]+)\}\}", field_part))
        for base in sorted({k[:-3] for k in f_ph if k.endswith("_ZH") and k[:-3] + "_EN" in f_ph}):
            zh, en = sd["fields"].pop(base + "_ZH"), sd["fields"].pop(base + "_EN")
            sd["fields"][base] = {"zh": zh, "en": en} if base.startswith("STAT_") else [zh, en]
        for k in ["GENERATED_DATE", "GENERATED_TIME", "TITLE", "STAT_1_LABEL", "STAT_2_LABEL",
                  "STAT_3_LABEL", "STAT_4_LABEL", "DISCLAIMER"]:
            sd["fields"].pop(k, None)
        sd.pop("slug", None)
        sd.pop("date", None)
        for rows in sd["repeats"].values():
            for row in rows:
                rk = set(row)
                for base in sorted({k[:-3] for k in rk if k.endswith("_ZH") and k[:-3] + "_EN" in rk}):
                    row[base] = [row.pop(base + "_ZH"), row.pop(base + "_EN")]
        fake_home = os.path.join(tmp, "home")
        os.makedirs(fake_home, exist_ok=True)
        rc, msg = run([write_json("short.json", sd)], {"HOME": fake_home, "USERPROFILE": fake_home})
        rdir = os.path.join(fake_home, "workspace", "property_listing_reports")
        made = sorted(os.listdir(rdir)) if os.path.isdir(rdir) else []
        want_prefix = "listing-brief-4010-4670-assembly-way-burnaby-"
        ok_sd = rc == 0 and len(made) == 1 and made[0].startswith(want_prefix) and made[0].endswith(".html")
        check(ok_sd, "%s shorthand + defaults build OK and derive slug/date into the default filename" % label,
              msg[:300] if not ok_sd else made[0])
        if ok_sd:
            shtml = read_text(os.path.join(rdir, made[0]))
            check("挂牌价" in shtml and "Asking price" in shtml and "本报告由 AI 汇总多个房地产来源" in shtml,
                  "%s omitted labels and disclaimer are filled with defaults" % label)
            check("4010 - 4670 Assembly Way, Burnaby, BC V5H 0H3 · 房源简报" in shtml,
                  "%s omitted TITLE defaults to <ADDRESS>, <ADDRESS_SUB> · 房源简报" % label)

        # ---------- settings flags: config.json read/write, validation, min-one source ----------
        cfg_path = os.path.join(skill_dir, "config.json")

        def cfg_now():
            with open(cfg_path, "r", encoding="utf-8") as fh:
                return json.load(fh)

        before = cfg_now()
        rc, out = run(["--config-show"])
        check(rc == 0 and "来源网站（2）" in out and "HouseSigma" in out and "Realtor.ca" in out
              and "默认收件人：未设置" in out and "默认抄送：未设置" in out,
              "%s --config-show lists sources and unset defaults" % label, out[:200] if rc else "")

        rc, out = run(["--set-recipient", "a@example.com, b@example.com"])
        c = cfg_now()
        check(rc == 0 and c.get("recipient_email") == "a@example.com, b@example.com"
              and c.get("sites") == before.get("sites") and c.get("currency") == "CAD"
              and c.get("language") == before.get("language") and c.get("_note") == before.get("_note")
              and c.get("browser_mode") == before.get("browser_mode"),
              "%s --set-recipient writes valid emails and keeps every other config field" % label, out[:200])
        rc, out = run(["--set-recipient", "not-an-email"])
        check(rc != 0 and "FAIL" in out and cfg_now().get("recipient_email") == "a@example.com, b@example.com",
              "%s --set-recipient rejects a bad address without writing" % label, out[:200])
        rc, out = run(["--set-recipient", "a@b.com, c@d.com, e@f.com, g@h.com"])
        check(rc != 0 and "最多 3 个" in out and cfg_now().get("recipient_email") == "a@example.com, b@example.com",
              "%s --set-recipient rejects more than 3 addresses" % label, out[:200])
        rc, out = run(["--set-cc", "c@example.com"])
        check(rc == 0 and cfg_now().get("cc_email") == "c@example.com" and "未发信" in out,
              "%s --set-cc writes the default cc (config only, no mail)" % label, out[:200])
        rc, out = run(["--clear-cc"])
        check(rc == 0 and cfg_now().get("cc_email") == "" and "已清除" in out,
              "%s --clear-cc empties the default cc" % label, out[:200])
        rc, out = run(["--config-show"])
        check("默认收件人：a@example.com, b@example.com" in out and "默认抄送：未设置" in out,
              "%s --config-show reflects stored defaults" % label, out[:200])
        rc, out = run(["--clear-recipient"])
        check(rc == 0 and cfg_now().get("recipient_email") == "", "%s --clear-recipient empties the default recipient" % label, out[:200])
        rc, out = run(["--clear-recipient"])
        check(rc == 0 and "本来就是空的" in out, "%s --clear-recipient on an empty value reports a no-op" % label, out[:200])

        rc, out = run(["--add-site", "Condos.ca=https://www.condos.ca/"])
        c = cfg_now()
        check(rc == 0 and len(c.get("sites", [])) == 3 and c["sites"][-1] == {"name": "Condos.ca", "domain": "condos.ca"},
              "%s --add-site appends {name, domain} with a normalised domain" % label, out[:200])
        rc, out = run(["--add-site", "Dup=www.condos.ca"])
        check(rc != 0 and "已存在" in out and len(cfg_now().get("sites", [])) == 3,
              "%s --add-site rejects duplicate domains (ignores protocol/www/case)" % label, out[:200])
        rc, out = run(["--remove-site", "Condos.ca"])
        check(rc == 0 and len(cfg_now().get("sites", [])) == 2, "%s --remove-site removes by name" % label, out[:200])
        rc, out = run(["--remove-site", "realtor.ca"])
        check(rc == 0 and len(cfg_now().get("sites", [])) == 1, "%s --remove-site removes by domain" % label, out[:200])
        rc, out = run(["--remove-site", "HouseSigma"])
        check(rc != 0 and "至少要保留 1 个来源" in out and len(cfg_now().get("sites", [])) == 1,
              "%s --remove-site refuses to remove the last remaining source" % label, out[:200])
        rc, out = run(["--add-site", "Realtor.ca=realtor.ca"])
        check(rc == 0 and len(cfg_now().get("sites", [])) == 2, "%s --add-site restores a second source" % label, out[:200])

        # ---------- --clean-reports: only listing-brief-*.html/.pdf, count is report stems ----------
        home2 = os.path.join(tmp, "home2")
        rdir2 = os.path.join(home2, "workspace", "property_listing_reports")
        os.makedirs(rdir2, exist_ok=True)
        for n in ["listing-brief-a-20260101.html", "listing-brief-a-20260101.pdf",
                  "listing-brief-b-20260102.html", "notes.txt", "other.pdf", "summary.html"]:
            with open(os.path.join(rdir2, n), "w", encoding="utf-8") as fh:
                fh.write("x")
        env2 = {"HOME": home2, "USERPROFILE": home2}
        rc, out = run(["--clean-reports"], env2)
        left = sorted(os.listdir(rdir2))
        check(rc == 0 and "已清理 2 份房源报告" in out and left == ["notes.txt", "other.pdf", "summary.html"],
              "%s --clean-reports deletes only listing-brief-*.html/.pdf and counts report pairs" % label, (out[:160], left))
        rc, out = run(["--clean-reports"], env2)
        check(rc == 0 and "没有可清理的房源报告" in out,
              "%s --clean-reports on an empty folder says there is nothing to clear" % label, out[:160])
        nodir = os.path.join(tmp, "home_nodir")
        rc, out = run(["--clean-reports"], {"HOME": nodir, "USERPROFILE": nodir})
        check(rc == 0 and "没有可清理的房源报告" in out,
              "%s --clean-reports on a missing reports folder does not fail" % label, out[:160])

        # ---------- auto-cleanup: >30-day reports disappear silently after a successful write ----------
        home3 = os.path.join(tmp, "home3")
        rdir3 = os.path.join(home3, "workspace", "property_listing_reports")
        os.makedirs(rdir3, exist_ok=True)
        old_ts = time.time() - 31 * 86400
        recent_ts = time.time() - 5 * 86400

        def touch(name, ts):
            p = os.path.join(rdir3, name)
            with open(p, "w", encoding="utf-8") as fh:
                fh.write("old")
            os.utime(p, (ts, ts))
            return p

        old_html = touch("listing-brief-old-one-20260101.html", old_ts)
        old_pdf = touch("listing-brief-old-one-20260101.pdf", old_ts)
        old_other = touch("notes-old.txt", old_ts)
        keep_recent = touch("listing-brief-recent-20261230.html", recent_ts)
        target = os.path.join(rdir3, "listing-brief-new-20270102.html")
        rc, out = run([dpath, "--out", target], {"HOME": home3, "USERPROFILE": home3})
        check(rc == 0 and os.path.exists(target)
              and not os.path.exists(old_html) and not os.path.exists(old_pdf)
              and os.path.exists(old_other) and os.path.exists(keep_recent)
              and "清理" not in out and "OK:" in out,
              "%s auto-cleanup removes >30-day reports silently, keeps recent ones and other files" % label,
              (out[-160:], sorted(os.listdir(rdir3))))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def selftest_photo(skill_dir, label, tpl):
    photo = os.path.join(skill_dir, "scripts", "fetch_photo.py")
    builder = os.path.join(skill_dir, "scripts", "build_report.py")
    tmp = tempfile.mkdtemp(prefix="muse_photo_test_")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")

    def run(script, args, extra_env=None):
        e = dict(env)
        if extra_env:
            e.update(extra_env)
        r = subprocess.run([sys.executable, script] + args, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, env=e)
        return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace").strip()

    try:
        tiny = os.path.join(tmp, "tiny.jpg")
        with open(tiny, "wb") as fh:
            fh.write(base64.b64decode(TINY_JPEG))
        data = build_fixture(tpl)
        dpath = os.path.join(tmp, "data.json")
        with open(dpath, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
        rc, out = run(photo, [tiny, "--inject", dpath])
        ok = rc == 0 and "OK:" in out
        check(ok, "%s fetch_photo.py embeds a local JPEG into data.json" % label, out[:300] if not ok else "")
        # non-UTF-8 console: OK line must still print and the data file must still be injected
        dpath_cp = os.path.join(tmp, "data_cp1252.json")
        with open(dpath_cp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
        rc_cp, out_cp = run(photo, [tiny, "--inject", dpath_cp], {"PYTHONIOENCODING": "cp1252:strict"})
        check(rc_cp == 0 and "OK:" in out_cp and "Traceback" not in out_cp,
              "%s fetch_photo.py still succeeds when stdout is cp1252:strict" % label, out_cp[-200:] if rc_cp != 0 else "")
        if ok:
            with open(dpath, "r", encoding="utf-8") as fh:
                injected = json.load(fh)
            uri = injected["fields"]["HERO_IMAGE_URL"]
            check(uri.startswith("data:image/jpeg;base64,") and injected["optional"]["HERO_PLACEHOLDER"] is False,
                  "%s fetch_photo.py sets HERO_IMAGE_URL and HERO_PLACEHOLDER=false" % label)
            out_html = os.path.join(tmp, "out.html")
            rc2, msg2 = run(builder, [dpath, "--out", out_html])
            check(rc2 == 0 and os.path.isfile(out_html) and "data:image/jpeg;base64," in read_text(out_html),
                  "%s build_report.py accepts the injected data file end to end" % label, msg2[:200] if rc2 else "")

        # non-image input: rejected, data file untouched
        fake = os.path.join(tmp, "page.jpg")
        with open(fake, "w", encoding="utf-8") as fh:
            fh.write("<html><body>Sign in required</body></html>")
        d2 = os.path.join(tmp, "data2.json")
        with open(d2, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
        before = open(d2, "rb").read()
        rc, out = run(photo, [fake, "--inject", d2])
        check(rc != 0 and "FAIL:" in out and open(d2, "rb").read() == before,
              "%s fetch_photo.py rejects a non-image (e.g. login HTML) and leaves data.json untouched" % label,
              out.splitlines()[0][:160] if out else "")

        # between 300 KB and 1 MB: embedded as-is without PyPI/ffmpeg (the relaxed limit)
        mid = os.path.join(tmp, "mid.jpg")
        mid_blob = base64.b64decode(TINY_JPEG) + b"\x00" * (420 * 1024)
        with open(mid, "wb") as fh:
            fh.write(mid_blob)
        d2b = os.path.join(tmp, "data2b.json")
        with open(d2b, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
        rc, out = run(photo, [mid, "--inject", d2b])
        ok_mid = rc == 0 and "原图已达标直接内嵌" in out
        if ok_mid:
            injected_mid = json.load(open(d2b, "r", encoding="utf-8"))
            uri_mid = injected_mid["fields"]["HERO_IMAGE_URL"]
            ok_mid = base64.b64decode(uri_mid.split(",", 1)[1]) == mid_blob
        check(ok_mid, "%s fetch_photo.py embeds a 300 KB-1 MB image as-is (no Pillow/ffmpeg needed)" % label,
              out[:200] if not ok_mid else "")
        out_html2 = os.path.join(tmp, "out_mid.html")
        rc_mid, msg_mid = run(builder, [d2b, "--out", out_html2])
        check(rc_mid == 0 and os.path.isfile(out_html2),
              "%s build_report.py accepts a report with a >300 KB (<=1 MB) photo" % label,
              msg_mid[:200] if rc_mid else "")

        # over 1 MB, undecodable payload: rejected, data file untouched
        big = os.path.join(tmp, "big.jpg")
        with open(big, "wb") as fh:
            fh.write(b"\xff\xd8\xff\xe0" + b"\x00" * (1100 * 1024))
        d3 = os.path.join(tmp, "data3.json")
        with open(d3, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False)
        before3 = open(d3, "rb").read()
        rc, out = run(photo, [big, "--inject", d3])
        check(rc != 0 and "FAIL:" in out and "1 MB" in out and open(d3, "rb").read() == before3,
              "%s fetch_photo.py rejects an >1 MB undecodable image and leaves data.json untouched" % label,
              out.splitlines()[0][:160] if out else "")

        # --uri-out writes only the data URI
        uri_path = os.path.join(tmp, "uri.txt")
        rc, out = run(photo, [tiny, "--uri-out", uri_path])
        check(rc == 0 and os.path.isfile(uri_path) and read_text(uri_path).startswith("data:image/jpeg;base64,"),
              "%s fetch_photo.py --uri-out writes a data URI" % label)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def validate_report(path, label):
    print("\n== %s (%s)" % (label, path))
    s = read_text(path)
    check("{{" not in s and "}}" not in s, "%s no unreplaced placeholders" % label)
    check("<!-- REPEAT:" not in s and "<!-- OPTIONAL:" not in s and "<!-- /OPTIONAL:" not in s and "<!-- /REPEAT:" not in s,
          "%s no leftover REPEAT/OPTIONAL markers" % label)
    check('rel="icon" type="image/svg+xml"' in s and 'rel="apple-touch-icon"' in s, "%s favicon links present" % label)
    check("data:image/jpeg;base64," in s, "%s embedded listing photo present" % label)
    check('<img class="fig-img" src="data:image/jpeg;base64,' in s
          and not re.search(r'background-image\s*:\s*url\([\'"]?data:image', s)
          and "aspect-ratio" not in s and "object-fit" not in s
          and "box-shadow" not in s and "text-shadow" not in s,
          "%s cover photo is a plain in-flow <img> (PDF-safe, no background/aspect-ratio/object-fit/shadow)" % label)
    check('name="viewport" content="width=794"' in s and "@page{size:A4;margin:0}" in s
          and ".wrap{max-width:794px" in s and ".table-wrap{overflow:visible}" in s,
          "%s fixed-layout and print rules present" % label)
    check("双平台" not in s and "两平台" not in s, "%s no legacy dual-platform wording" % label)
    check(len(s.encode("utf-8")) < 1600 * 1024, "%s size under 1.6MB" % label, round(len(s.encode("utf-8")) / 1024, 1))
    check("<html lang=\"zh-CN\">" in s, "%s html lang kept" % label)


def validate_zip(zip_path, expect_name, src):
    print("\n== zip (%s)" % zip_path)
    z = zipfile.ZipFile(zip_path)
    names = z.namelist()
    print("entries:", names)
    expected = sorted([
        expect_name + "/SKILL.md",
        expect_name + "/skill.yaml",
        expect_name + "/config.json",
        expect_name + "/assets/report-template.html",
        expect_name + "/scripts/build_report.py",
        expect_name + "/scripts/fetch_photo.py",
        expect_name + "/references/sources.md",
        expect_name + "/references/placeholder-spec.md",
        expect_name + "/references/troubleshooting.md",
    ])
    check(sorted(names) == expected, "zip top-level folder == %s and holds exactly the 9 runtime files" % expect_name, names)
    check(all("\\" not in n and not n.startswith("/") and ".." not in n.split("/") for n in names), "zip paths use forward slashes and stay inside")
    check(z.testzip() is None, "zip CRCs valid")
    for n in names:
        rel = n.split("/", 1)[1]
        if rel in src["hashes"]:
            h = hashlib.sha256(z.read(n)).hexdigest()
            check(h == src["hashes"][rel], "zip content matches source: %s" % rel)
    # unpack the zip into an arbitrary dir (Muse decides where it installs) and validate again
    sim = tempfile.mkdtemp(prefix="muse_sim_install_")
    z.extractall(sim)
    installed = os.path.join(sim, expect_name)
    check(os.path.isdir(installed), "unzipped folder name == %s" % expect_name)
    res = validate_folder(installed, "installed", expect_name)
    for n in names:
        rel = n.split("/", 1)[1]
        if rel in src["hashes"]:
            assert res["hashes"].get(rel) == src["hashes"][rel]
    return installed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--name", help="expected skill name (Muse skill folder name); defaults to folder basename")
    ap.add_argument("--zip")
    ap.add_argument("--report", action="append", default=[])
    args = ap.parse_args()

    expect = args.name or os.path.basename(os.path.normpath(args.folder))
    src = validate_folder(args.folder, "source", None if args.name is None else expect)
    if args.zip:
        validate_zip(args.zip, expect, src)
    for r in args.report:
        validate_report(r, os.path.basename(r))

    fails = [r for r in RESULTS if not r[0]]
    print("\n==== SUMMARY: %d checks, %d failed ====" % (len(RESULTS), len(fails)))
    for _, label, detail in fails:
        print("FAILED:", label, "|", detail)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
