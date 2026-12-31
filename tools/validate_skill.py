#!/usr/bin/env python3
"""Validate the property_listing_report skill package for Meta Muse.

Stdlib only. Checks the Muse native custom-skill format:
  custom-skills/<name>/{skill.yaml, SKILL.md, config.json, assets/report-template.html}

Usage:
  python3 tools/validate_skill.py <skill_folder> [--zip <zip>] [--report <report.html>]
"""
import argparse
import base64
import hashlib
import json
import os
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
import urllib.parse

RESULTS = []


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
    req = ["skill.yaml", "SKILL.md", "config.json", "assets/report-template.html"]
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
    check(isinstance(d, str) and 40 <= len(d) <= 300, "%s description length 40-300" % label, len(d))
    check(len(y) == len(need), "%s skill.yaml has no unknown keys" % label, len(y))
    check(y.get("include_in_prompt") in (True, False), "%s include_in_prompt is boolean" % label, y.get("include_in_prompt"))
    for kw in ["地址", "房源链接", "MLS", "report", "brief", "summary", "报告", "简报"]:
        check(kw in d, "%s description mentions trigger keyword %r" % (label, kw))

    # ---------- SKILL.md ----------
    s = read_text(os.path.join(folder, "SKILL.md"))
    lines = s.split("\n")
    check(not s.startswith("---"), "%s SKILL.md has no YAML frontmatter" % label)
    check(lines[0].startswith("# ") and y["title"].split(" · ")[-1] in lines[0], "%s SKILL.md opens with # title" % label, lines[0])
    h2 = [l for l in lines if l.startswith("## ")]
    check(len(h2) >= 3, "%s SKILL.md has >=3 level-2 sections" % label, len(h2))
    check(40 <= len(lines) <= 600, "%s SKILL.md line count 40-600" % label, len(lines))
    bad = re.findall(r"\{\{|\}\}|\bTODO\b|\bFIXME\b|\bTBD\b|XXX", s)
    check(not bad, "%s SKILL.md has no placeholder markers" % label, bad[:5])
    check("property-listing-report" not in s and "property-listing-report" not in y.get("description", ""),
          "%s no leftover kebab-case skill name" % label)
    check(h2 and h2[-1].strip() == "## Available connectors", "%s closing ## Available connectors section" % label, h2[-1] if h2 else "")
    for pathbit in ["~/workspace/custom-skills/property_listing_report/config.json",
                    "~/workspace/custom-skills/property_listing_report/assets/report-template.html",
                    "~/workspace/reports/"]:
        check(pathbit in s, "%s SKILL.md names path %s" % (label, pathbit))
    check("mkdir -p ~/workspace/reports" in s, "%s SKILL.md creates reports dir when missing" % label)
    check("muse.connector_search" in s and "muse.skill_search" in s, "%s SKILL.md names connector/skill search fallback" % label)

    # ---------- config.json ----------
    cfg = json.loads(read_text(os.path.join(folder, "config.json")))
    check(all(k in cfg for k in ["language", "currency", "browser_mode", "recipient_email", "cc_email", "sites"]),
          "%s config.json has required keys" % label, sorted(cfg.keys()))
    check(cfg.get("currency") == "CAD" and cfg.get("language") in ("zh-CN", "en"), "%s config currency/language ok" % label)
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
        if p in s:
            continue
        stem = p.rsplit("_", 1)[0]
        ok = stem + "_ZH" in s or stem + "_EN" in s or stem in s
        check(ok, "%s SKILL.md documents placeholder %s" % (label, p))
    rep = re.findall(r"<!--\s*REPEAT:([A-Z_]+)\s*-->(.*?)<!--\s*/REPEAT:\1\s*-->", tpl, re.S)
    rep_names = [r[0] for r in rep]
    opens = re.findall(r"<!--\s*REPEAT:([A-Z_]+)\s*-->", tpl)
    closes = re.findall(r"<!--\s*/REPEAT:([A-Z_]+)\s*-->", tpl)
    check(sorted(opens) == sorted(closes) and len(rep) == len(opens), "%s template REPEAT blocks balanced" % label, sorted(set(opens)))
    for n in sorted(set(opens)):
        check(n in s, "%s SKILL.md mentions REPEAT block %s" % (label, n))
    opts = re.findall(r"<!--\s*OPTIONAL:([A-Z_]+)\s*-->", tpl)
    optc = re.findall(r"<!--\s*/OPTIONAL:([A-Z_]+)\s*-->", tpl)
    check(sorted(opts) == sorted(optc), "%s template OPTIONAL blocks balanced" % label, sorted(opts))
    for n in sorted(set(opts)):
        check(n in s, "%s SKILL.md mentions OPTIONAL block %s" % (label, n))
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
    check(".table-wrap{overflow:visible}" in ptext and "table.hist{min-width:0}" in ptext, "%s template print rules for source column" % label)
    check("@media print and (max-width:460px)" in tpl and "@media print and (max-width:340px)" in tpl, "%s template narrow print breakpoints" % label)
    check('id="langswitch"' in tpl and "#langswitch:checked ~ .sheet .t-zh{display:none}" in tpl, "%s template CSS-only language switch" % label)
    check("http://" not in tpl.replace("http://www.w3.org", "") and "<script" not in tpl, "%s template has no external scripts or http assets" % label)

    # ---------- runtime path simulation ----------
    fake_home = tempfile.mkdtemp(prefix="muse_sim_home_")
    sim_skill = os.path.join(fake_home, "workspace", "custom-skills", base)
    for r in files:
        dst = os.path.join(sim_skill, r)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.abspath(os.path.join(folder, r)) != os.path.abspath(dst):
            open(dst, "wb").write(open(os.path.join(folder, r), "rb").read())
    # "~" in SKILL.md resolves to fake_home/workspace? No: skill paths are ~/workspace/... where ~ is home
    tpl_rel = os.path.join("workspace", "custom-skills", base, "assets", "report-template.html")
    cfg_rel = os.path.join("workspace", "custom-skills", base, "config.json")
    check(os.path.isfile(os.path.join(fake_home, tpl_rel)), "%s simulated install: template reachable at ~/workspace/custom-skills/%s/assets/..." % (label, base))
    check(os.path.isfile(os.path.join(fake_home, cfg_rel)), "%s simulated install: config reachable" % label)
    # reports dir creatable
    rdir = os.path.join(fake_home, "workspace", "reports")
    os.makedirs(rdir, exist_ok=True)
    check(os.path.isdir(rdir), "%s simulated install: ~/workspace/reports creatable" % label)

    # ---------- source identity hashes ----------
    hashes = {r: hashlib.sha256(open(os.path.join(folder, r), "rb").read()).hexdigest() for r in files}
    return dict(base=base, files=files, hashes=hashes, fake_home=fake_home, sim_skill=sim_skill)


def validate_report(path, label):
    print("\n== %s (%s)" % (label, path))
    s = read_text(path)
    check("{{" not in s and "}}" not in s, "%s no unreplaced placeholders" % label)
    check("<!-- REPEAT:" not in s and "<!-- OPTIONAL:" not in s and "<!-- /OPTIONAL:" not in s and "<!-- /REPEAT:" not in s,
          "%s no leftover REPEAT/OPTIONAL markers" % label)
    check('rel="icon" type="image/svg+xml"' in s and 'rel="apple-touch-icon"' in s, "%s favicon links present" % label)
    check("data:image/jpeg;base64," in s, "%s embedded listing photo present" % label)
    check("@media print and (max-width:460px)" in s and ".table-wrap{overflow:visible}" in s, "%s print rules present" % label)
    check("双平台" not in s and "两平台" not in s, "%s no legacy dual-platform wording" % label)
    check(len(s.encode("utf-8")) < 600 * 1024, "%s size under 600KB" % label, round(len(s.encode("utf-8")) / 1024, 1))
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
    ])
    check(sorted(names) == expected, "zip top-level folder == %s and holds exactly the 4 runtime files" % expect_name, names)
    check(all("\\" not in n and not n.startswith("/") and ".." not in n.split("/") for n in names), "zip paths use forward slashes and stay inside")
    check(z.testzip() is None, "zip CRCs valid")
    for n in names:
        rel = n.split("/", 1)[1]
        if rel in src["hashes"]:
            h = hashlib.sha256(z.read(n)).hexdigest()
            check(h == src["hashes"][rel], "zip content matches source: %s" % rel)
    # unpack as Muse would into ~/workspace/custom-skills/ (temp dir) and validate again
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
    ap.add_argument("--name", help="expected skill name (folder name inside custom-skills); defaults to folder basename")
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
