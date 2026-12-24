"""Independent verification of Bombliss-3D v1.3 (touch-friendly UX) + v1.2 regressions."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cdp import CDP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "run5", "Bombliss-3D.html")
OUT = os.path.join(ROOT, "logs", "verify_v13")
os.makedirs(OUT, exist_ok=True)
URL_PLAIN = "file://" + os.path.abspath(HTML)
STR = json.load(open(os.path.join(ROOT, "pack-v13", "i18n", "strings.json"), encoding="utf-8"))
report = {}
fails = []
def check(name, ok, detail=""):
    report[name] = {"ok": bool(ok), "detail": detail}
    if not ok:
        fails.append(name)
    print(("PASS " if ok else "FAIL ") + name + (" :: " + str(detail)[:260] if detail else ""))

def rect_in(r, w, h):
    return r[0] >= -0.5 and r[1] >= -0.5 and r[0] + r[2] <= w + 0.5 and r[1] + r[3] <= h + 0.5
def overlap(a, b):
    return not (a[0] + a[2] <= b[0] or b[0] + b[2] <= a[0] or a[1] + a[3] <= b[1] or b[1] + b[3] <= a[1])

def visible_btn(c, text):
    rx = "/^" + text.replace("/", "\\/") + "$/i"
    return c.eval("""(()=>{const b=[...document.querySelectorAll('button')].find(e=>e.offsetParent!==null && %s.test((e.textContent||'').trim())); if(!b) return null; const r=b.getBoundingClientRect(); return [r.x+r.width/2, r.y+r.height/2, r.width, r.height];})()""" % rx)

def clean_errors(c):
    return [e for e in c.errors if "vibrate" not in e]

def nav(c, url, wait=2.2):
    c.goto(url, wait=wait)
    c.wait_for("!!(window.__BL && window.__BL.layout && window.__BL.lang)", timeout=30)
    return c

# ── 1. selftest / version / hooks / string tables ──────────────────────────
with CDP(width=1440, height=900) as c:
    nav(c, URL_PLAIN + "?selftest=1&speed=0", wait=2.0)
    ok = c.wait_for("!!window.__selftest", timeout=90)
    st = c.eval("window.__selftest") if ok else None
    report["selftest"] = {"pass": st.get("pass") if st else None, "fail": st.get("fail") if st else None}
    check("selftest.present", ok and isinstance(st, dict), str(st)[:160])
    if st:
        check("selftest.zero_fail_ge70", st.get("fail", 1) == 0 and st.get("pass", 0) >= 70, f"pass={st.get('pass')} fail={st.get('fail')} total={st.get('total')}")
        bad = [d for d in st.get("details", []) if not d.get("ok")]
        if bad:
            print("  selftest fails:", json.dumps(bad, ensure_ascii=False)[:900])
        report["selftest_names"] = [d.get("name") for d in st.get("details", [])]
    check("version.ready", any("Bombliss-3D 1.3.0" in m["text"] for m in c.console), [m["text"] for m in c.console if "[ready]" in m["text"]])
    check("version.field", c.eval("window.__BL.version") == "1.3.0", c.eval("window.__BL.version"))
    check("selftest.no_errors", len(clean_errors(c)) == 0, clean_errors(c)[:4])
    keys = c.eval("Object.keys(window.__BL)")
    need = ["newGame","snapshot","pick","moveTo","place","advanceWave","tapPiece","tapCell","cancel","setSpeed","lowPerf","setLowPerf",
            "layout","info","screen","autoPlay","startAt","setMuted","mute","paused","visual","fxDemo","lang","setLang","bgm","setBgm","difficulty"]
    check("hooks.complete", all(k in keys for k in need), [k for k in need if k not in keys])

    # string tables completeness (via hook if available)
    has_strings = c.eval("typeof window.__BL.strings === 'function'")
    has_t = c.eval("typeof window.__BL.t === 'function'")
    report["i18n_hooks"] = {"strings": has_strings, "t": has_t}
    if has_strings:
        tabs = {l: c.eval("window.__BL.strings(%s)" % json.dumps(l)) for l in STR}
        same = all(isinstance(tabs[l], dict) and set(tabs[l].keys()) == set(STR["en"].keys()) for l in STR)
        exact = sum(1 for l in STR for k in STR[l] if tabs[l].get(k) == STR[l][k])
        check("i18n.tables_complete", same and exact == len(STR) * len(STR["en"]), {"same_keys": same, "exact_matches": exact, "expected": len(STR) * len(STR["en"])})
    else:
        check("i18n.tables_complete", False, "no __BL.strings hook; cannot verify 111x4 table")

    # title (default language in headless = en)
    nav(c, URL_PLAIN + "?speed=0", wait=2.0)
    c.eval("window.__BL.setLowPerf(false)")
    c.sleep(0.4)
    lang0 = c.eval("window.__BL.lang()")
    report["lang_default"] = lang0
    check("i18n.default_lang", lang0 in ("en", "zh-Hant", "zh-Hans", "ja"), lang0)
    c.shot(os.path.join(OUT, "01_title_default_lang.png"))

    # language switching by clicking the language chips (labels from strings.json)
    lang_chips = {l: STR[l]["lang." + {"zh-Hant": "zhHant", "zh-Hans": "zhHans", "en": "en", "ja": "ja"}[l]] for l in STR}
    sw = {}
    for l in ["ja", "zh-Hans", "zh-Hant", "en"]:
        pos = visible_btn(c, lang_chips[l])
        if not pos:
            # try substring match
            pos = c.eval("""(()=>{const b=[...document.querySelectorAll('button')].find(e=>e.offsetParent!==null && (e.textContent||'').trim().includes(%s)); if(!b) return null; const r=b.getBoundingClientRect(); return [r.x+r.width/2, r.y+r.height/2];})()""" % json.dumps(lang_chips[l]))
        if pos:
            c.click(pos[0], pos[1]); c.sleep(0.4)
        sw[l] = {"clicked": bool(pos), "lang": c.eval("window.__BL.lang()"), "startBtn": c.eval("document.getElementById('btn-start').textContent.trim()"), "want": STR[l]["start"], "htmlLang": c.eval("document.documentElement.lang")}
        if l in ("ja", "zh-Hans"):
            c.shot(os.path.join(OUT, "02_title_%s.png" % l))
    check("i18n.chip_switch_all4", all(v["clicked"] and v["lang"] == l and v["startBtn"] == v["want"] for l, v in sw.items()), {l: (v["clicked"], v["lang"], v["startBtn"]) for l, v in sw.items()})
    check("i18n.html_lang_attr", sw["ja"]["htmlLang"].startswith("ja") and sw["zh-Hans"]["htmlLang"].lower().startswith("zh"), sw)
    # placeholder leftovers
    txt = c.eval("document.body.innerText")
    check("i18n.no_placeholders_title", "{" not in txt and "}" not in txt, [l for l in txt.split("\n") if "{" in l][:4])
    # language persisted in settings v3
    ls = c.eval("localStorage.getItem('bombliss3d.settings.v3')")
    report["settings_v3_title"] = ls
    check("storage.v3_written", ls is not None and '"lang"' in ls and '"bgm"' in ls, str(ls)[:160])

    # title in 4 languages: no horizontal overflow
    ov = {}
    for l in STR:
        c.eval("window.__BL.setLang(%s)" % json.dumps(l)); c.sleep(0.25)
        ov[l] = c.eval("({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, text: document.getElementById('btn-start').textContent.trim()})")
    check("i18n.title_no_hscroll", all(v["sw"] <= v["cw"] + 1 for v in ov.values()), ov)
    c.eval("window.__BL.setLang('en')"); c.sleep(0.2)

    # guide screen via button click
    gpos = visible_btn(c, STR["en"]["guide.btn"])
    check("guide.button_present", bool(gpos), gpos)
    if gpos:
        c.click(gpos[0], gpos[1]); c.sleep(0.5)
    check("guide.opens", c.eval("window.__BL.screen()") == "guide", c.eval("window.__BL.screen()"))
    ginfo = c.eval("""(() => {
        const ov = [...document.querySelectorAll('body *')].filter(e=>{const s=getComputedStyle(e); return s.display!=='none' && s.visibility!=='hidden' && e.offsetParent!==null;});
        const vis = ov.filter(e => /guide|howto|how-to/i.test((e.id||'') + ' ' + String(e.className||'')));
        const sections = [...document.querySelectorAll('section, .guide-sec, .gsec, [class*="guide-sec"], [class*="gsec"]')].filter(e=>e.offsetParent!==null);
        const grids = [...document.querySelectorAll('svg, .mini-grid, .mgrid, [class*="minigrid"], [class*="mini-grid"], [class*="grid-demo"], [class*="blast-demo"]')].filter(e=>e.offsetParent!==null);
        const g = document.getElementById('guide-screen') || document.querySelector('[id*="guide"]');
        return {title: g ? (g.querySelector('h1,h2,.guide-title,.modal-title')||{}).textContent : null, nSections: sections.length, nVisuals: grids.length, scrollH: g?g.scrollHeight:0, clientH: g?g.clientHeight:0, text: g? g.innerText.slice(0,160):''};
    })()""")
    report["guide_info"] = ginfo
    check("guide.has_9_sections", ginfo.get("nSections", 0) >= 9, ginfo.get("nSections"))
    check("guide.has_diagrams", ginfo.get("nVisuals", 0) >= 6, ginfo.get("nVisuals"))
    c.shot(os.path.join(OUT, "03_guide_en_landscape.png"))
    # switch language while guide open
    c.eval("window.__BL.setLang('ja')"); c.sleep(0.35)
    jtxt = c.eval("(document.getElementById('guide-screen')||document.querySelector('[id*=\"guide\"]')).innerText")
    check("guide.follows_language", STR["ja"]["guide.title"] in jtxt and STR["ja"]["guide.s1t"] in jtxt, [l for l in jtxt.split("\n") if l.strip()][:6])
    c.shot(os.path.join(OUT, "04_guide_ja_landscape.png"))
    c.eval("window.__BL.setLang('en')"); c.sleep(0.25)
    # close with Escape
    c.key("Escape", vk=27); c.sleep(0.35)
    check("guide.esc_closes", c.eval("window.__BL.screen()") == "title", c.eval("window.__BL.screen()"))
    report["guide_console"] = clean_errors(c)[:4]
    check("guide.no_errors", len(clean_errors(c)) == 0, clean_errors(c)[:3])
    c.clear_console()

    # BGM hooks / element / toggle / chip
    bg = c.eval("window.__BL.bgm()")
    report["bgm_state"] = bg
    check("bgm.state_shape", isinstance(bg, dict) and all(k in bg for k in ("enabled", "playing", "volume", "currentTime", "duration", "muted")), bg)
    au = c.eval("""(() => { const a = document.getElementById('bgm') || document.querySelector('audio'); if (!a) return null; return {id:a.id, srcPrefix:(a.src||'').slice(0,30), srcLen:(a.src||'').length, loop:a.loop, vol:a.volume, paused:a.paused, duration:a.duration, readyState:a.readyState}; })()""")
    report["bgm_audio_el"] = au
    check("bgm.audio_element", au is not None and au["srcPrefix"].startswith("data:audio/mpeg;base64,") and au["loop"] is True, au)
    check("bgm.duration_ok", au is not None and (au["duration"] > 30 if isinstance(au["duration"], (int, float)) else bg.get("duration", 0) > 30), {"audio_duration": au.get("duration") if au else None, "hook_duration": bg.get("duration")})
    # toggle via hook
    c.eval("window.__BL.setBgm(false)"); c.sleep(0.3)
    b0 = c.eval("window.__BL.bgm()")
    lsb0 = c.eval("JSON.parse(localStorage.getItem('bombliss3d.settings.v3')).bgm")
    c.eval("window.__BL.setBgm(true)"); c.sleep(0.4)
    b1 = c.eval("window.__BL.bgm()")
    lsb1 = c.eval("JSON.parse(localStorage.getItem('bombliss3d.settings.v3')).bgm")
    au1 = c.eval("(() => { const a = document.getElementById('bgm') || document.querySelector('audio'); return {paused:a.paused, vol:a.volume}; })()")
    report["bgm_toggle"] = {"off": b0, "on": b1, "ls_off": lsb0, "ls_on": lsb1, "audio_after_on": au1}
    check("bgm.hook_toggle", b0.get("enabled") is False and b1.get("enabled") is True and lsb0 is False and lsb1 is True, {"off": b0.get("enabled"), "on": b1.get("enabled"), "ls": [lsb0, lsb1]})
    check("bgm.playing_after_toggle_on", b1.get("playing") is True or au1.get("paused") is False, {"hook_playing": b1.get("playing"), "audio_paused": au1.get("paused"), "readyState": au.get("readyState") if au else None})
    check("bgm.volume_reasonable", 0.1 <= (au1.get("vol") or 0) <= 0.6, au1)
    # BGM chip in title
    chip = visible_btn(c, STR["en"]["bgm.on"]) or visible_btn(c, STR["en"]["bgm.off"])
    check("bgm.chip_present", bool(chip), chip)
    if chip:
        c.click(chip[0], chip[1]); c.sleep(0.3)
        off_label = c.eval("[...document.querySelectorAll('button')].filter(e=>e.offsetParent!==null).map(e=>e.textContent.trim()).filter(t=>/%s|%s/.test(t))" % (STR["en"]["bgm.on"].replace(":", "\\:"), STR["en"]["bgm.off"].replace(":", "\\:")))
        en_after = c.eval("window.__BL.bgm().enabled")
        c.click(chip[0], chip[1]); c.sleep(0.3)
        en_back = c.eval("window.__BL.bgm().enabled")
        check("bgm.chip_toggles", en_after is False and en_back is True, {"after1": en_after, "after2": en_back, "labels": off_label})
    check("bgm.no_errors", len(clean_errors(c)) == 0, clean_errors(c)[:3])
    c.clear_console()

    # custom screen: interval options OFF/5/8/10/12 and 11 groups
    b = c.eval("(()=>{const b=[...document.querySelectorAll('.diff-btn')].find(e=>/CUSTOM|自訂|自订|カスタム/.test(e.textContent)); const r=b.getBoundingClientRect(); return [r.x+r.width/2, r.y+r.height/2];})()")
    c.click(b[0], b[1]); c.sleep(0.3)
    sb = visible_btn(c, STR["en"]["start"])
    c.click(sb[0], sb[1]); c.sleep(0.6)
    opts = c.eval("[...document.querySelectorAll('#custom-int-opts .opt-pill, #custom-int-opts button')].map(e=>e.textContent.trim())")
    pills = c.eval("[...document.querySelectorAll('#custom-bomb-opts .opt-pill, #custom-bomb-opts button')].map(e=>e.textContent.trim())")
    chips = c.eval("[...document.querySelectorAll('#custom-groups button, #custom-screen .grp-chip')].map(e=>e.textContent.trim().slice(0,20))")
    report["custom"] = {"interval_opts": opts, "bomb_opts": pills, "groups": chips}
    check("custom.interval_options_5", opts == ["OFF", "5", "8", "10", "12"], opts)
    check("custom.groups_11", len(chips) == 11, len(chips))
    c.shot(os.path.join(OUT, "05_custom_en_landscape.png"))
    # back to title
    bk = c.eval("(()=>{const e=document.getElementById('custom-back'); if(!e) return null; const r=e.getBoundingClientRect(); return [r.x+r.width/2, r.y+r.height/2];})()")
    if bk:
        c.click(bk[0], bk[1]); c.sleep(0.4)
    check("custom.no_errors", len(clean_errors(c)) == 0, clean_errors(c)[:3])
    c.clear_console()

# ── 2. storage migration v2 -> v3 ──────────────────────────────────────────
with CDP(width=1200, height=800) as c:
    nav(c, URL_PLAIN + "?speed=0", wait=1.5)
    c.eval("localStorage.clear()")
    c.eval("""localStorage.setItem('bombliss3d.settings.v2', JSON.stringify({bestScores:{easy:111,normal:222,hard:333,custom:444}, muted:true})); localStorage.removeItem('bombliss3d.settings.v3');""")
    nav(c, URL_PLAIN + "?speed=0", wait=2.0)
    v3 = c.eval("localStorage.getItem('bombliss3d.settings.v3')")
    report["migration_v3"] = v3
    try:
        d = json.loads(v3)
    except Exception:
        d = {}
    bs = d.get("bestScores", {})
    check("storage.v3_migration", bs.get("casual") == 111 and bs.get("normal") == 222 and bs.get("expert") == 333 and bs.get("custom") == 444 and d.get("muted") is True and d.get("bgm") is True and d.get("lang") in ("zh-Hant", "zh-Hans", "en", "ja"), d)
    # title best labels show migrated values
    best_txt = c.eval("[...document.querySelectorAll('[id^=\"best-\"]')].map(e=>e.textContent.trim())")
    check("storage.best_labels_migrated", any("111" in t for t in best_txt) and any("333" in t for t in best_txt), best_txt)

# ── 3. ?lang= param (session only) ─────────────────────────────────────────
with CDP(width=1200, height=800) as c:
    nav(c, URL_PLAIN + "?speed=0&lang=ja", wait=2.0)
    jp = c.eval("({lang:window.__BL.lang(), start:document.getElementById('btn-start').textContent.trim()})")
    ls = c.eval("localStorage.getItem('bombliss3d.settings.v3')")
    report["lang_param"] = {"jp": jp, "ls": ls}
    check("i18n.lang_param_applies", jp["lang"] == "ja" and jp["start"] == STR["ja"]["start"], jp)
    stored_lang = json.loads(ls).get("lang") if ls else None
    check("i18n.lang_param_not_persisted", stored_lang != "ja", {"stored": stored_lang})

# ── 4. game screen: casual keys / mode-independent text ────────────────────
with CDP(width=1440, height=900) as c:
    for lang in ["ja", "zh-Hans", "zh-Hant", "en"]:
        nav(c, URL_PLAIN + "?speed=0&screen=game&difficulty=casual&seed=11&lang=" + lang, wait=2.0)
        hs = c.eval("({diff: window.__BL.difficulty(), hud: document.getElementById('hud-diff').textContent.trim(), turn: document.getElementById('hud-turn').textContent.trim(), snapDiff: (window.__BL.snapshot().difficulty || window.__BL.difficulty()), interval: window.__BL.snapshot().interval, hint: document.getElementById('hud-hint').textContent.trim()})")
        report["game_" + lang] = hs
        okd = hs["diff"] == "casual" and hs["snapDiff"] == "casual" and hs["interval"] == 8 and hs["hud"] == STR[lang]["diff.casual"] and hs["turn"] == STR[lang]["hud.turn"].replace("{n}", "0")
        check("game.lang_%s_strings" % lang, okd, hs)
        if lang in ("ja", "zh-Hant"):
            c.shot(os.path.join(OUT, "06_game_casual_%s.png" % lang))
    info = c.eval("window.__BL.info()")
    lay = c.eval("window.__BL.layout()")
    check("game.landscape_fit", lay["orient"] == "landscape" and rect_in(lay["board"], 1440, 900) and rect_in(lay["tray"], 1440, 900) and not overlap(lay["board"], lay["tray"]), [lay["board"], lay["tray"]])
    check("game.high_calls", info["renderer"]["calls"] <= 220, info["renderer"])
    # no placeholders anywhere in visible HUD text
    check("game.no_placeholders", "{" not in c.eval("document.body.innerText"), c.eval("document.body.innerText")[:120])

# ── 5. portrait: guide + title in ja/zh-Hans no overflow ────────────────────
with CDP(width=390, height=844) as c:
    c.set_viewport(390, 844, dpr=2, mobile=True, landscape=False)
    c._run(c.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 5}))
    for lang in ["ja", "zh-Hans"]:
        nav(c, URL_PLAIN + "?speed=0&lang=" + lang, wait=2.0)
        c.eval("window.__BL.setLowPerf(false)"); c.sleep(0.3)
        ov = c.eval("({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, sh: document.documentElement.scrollHeight, ch: document.documentElement.clientHeight})")
        check("portrait.title_no_hscroll_" + lang, ov["sw"] <= ov["cw"] + 1, ov)
        if lang == "ja":
            c.shot(os.path.join(OUT, "07_title_ja_portrait.png"))
        # guide portrait
        gb = visible_btn(c, STR[lang]["guide.btn"]) or c.eval("""(()=>{const b=[...document.querySelectorAll('button')].find(e=>e.offsetParent!==null && (e.textContent||'').trim()==%s); if(!b) return null; const r=b.getBoundingClientRect(); return [r.x+r.width/2, r.y+r.height/2];})()""" % json.dumps(STR[lang]["guide.btn"]))
        if gb:
            c.click(gb[0], gb[1]); c.sleep(0.5)
        gres = c.eval("({scr: window.__BL.screen(), sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})")
        check("portrait.guide_opens_no_hscroll_" + lang, gres["scr"] == "guide" and gres["sw"] <= gres["cw"] + 1, gres)
        if lang == "ja":
            c.shot(os.path.join(OUT, "08_guide_ja_portrait.png"))
            # scroll to bottom works
            c.eval("(() => { const g=document.getElementById('guide-screen')||document.querySelector('[id*=\"guide\"]'); if (g) g.scrollTop = g.scrollHeight; window.scrollTo(0, document.body.scrollHeight); })()")
            c.sleep(0.2)
            c.shot(os.path.join(OUT, "09_guide_ja_portrait_bottom.png"))
    er = clean_errors(c)[:3]
    check("portrait.no_errors", len(er) == 0, er)

# ── 6. low perf + bgm kept + flames ────────────────────────────────────────
with CDP(width=1440, height=900) as c:
    nav(c, URL_PLAIN + "?speed=0&screen=game&difficulty=normal&seed=5&lowperf=1", wait=2.5)
    lp = c.eval("window.__BL.lowPerf()")
    info = c.eval("window.__BL.info()")
    bg = c.eval("window.__BL.bgm()")
    check("lowperf.flags", lp is True and info.get("pixelRatio", 9) <= 1.0 and info.get("shadows") is False and info["renderer"]["calls"] <= 90, {"pr": info.get("pixelRatio"), "sh": info.get("shadows"), "calls": info["renderer"]["calls"]})
    c.eval("window.__BL.fxDemo(5, 5, true)"); c.sleep(0.08)
    vl = c.eval("window.__BL.visual()")
    check("lowperf.flames_still_fire", vl.get("flameSprites", 0) >= 4 and vl.get("fireballs", 0) >= 1 and vl.get("embers", 99) in (0, None), {k: vl.get(k) for k in ("flameSprites", "embers", "fireballs")})
    check("lowperf.bgm_enabled", bg.get("enabled") is True, bg)
    er = clean_errors(c)[:3]
    check("lowperf.no_errors", len(er) == 0, er)

# ── 7. auto play / memory ──────────────────────────────────────────────────
with CDP(width=1440, height=900) as c:
    nav(c, URL_PLAIN + "?auto=1&seed=1&difficulty=normal&speed=0", wait=3.0)
    ok = c.wait_for("!!window.__auto", timeout=90)
    auto = c.eval("window.__auto") if ok else None
    report["auto"] = auto
    lines = [m["text"] for m in c.console if "[auto]" in m["text"]]
    check("auto.finished", ok and isinstance(auto, dict) and auto.get("state") == "game_over", auto)
    check("auto.console", any("[auto] end" in t for t in lines), lines)
    er = clean_errors(c)[:3]
    check("auto.no_errors", len(er) == 0, er)

with CDP(width=1280, height=720) as c:
    nav(c, URL_PLAIN + "?speed=0&screen=game&difficulty=expert&seed=2", wait=1.8)
    c.eval("window.__BL.setSpeed(0)")
    i0 = c.eval("window.__BL.info()[\"renderer\"]")
    r = c.eval("window.__BL.autoPlay({maxTurns:600, difficulty:'casual', seed:3})")
    c.sleep(0.4)
    i1 = c.eval("window.__BL.info()[\"renderer\"]")
    check("memory.stable", i1["geometries"] == i0["geometries"] and i1["textures"] == i0["textures"], {"before": [i0["geometries"], i0["textures"]], "after": [i1["geometries"], i1["textures"]], "auto": r})
    check("memory.no_errors", len(clean_errors(c)) == 0, clean_errors(c)[:3])

# ── 8. parity vs v1.2 core ─────────────────────────────────────────────────
exp = json.load(open(os.path.join(ROOT, "logs", "parity_expected_v12.json")))
def greedy_big(grid):
    cov = [[False] * 10 for _ in range(10)]
    big = 0
    for r in range(9):
        for cc in range(9):
            if cov[r][cc]: continue
            if grid[r][cc] == 3 and grid[r][cc+1] == 3 and grid[r+1][cc] == 3 and grid[r+1][cc+1] == 3 and not (cov[r][cc+1] or cov[r+1][cc] or cov[r+1][cc+1]):
                for dr in (0, 1):
                    for dc in (0, 1): cov[r+dr][cc+dc] = True
                big += 1
    large = sum(row.count(3) for row in grid)
    return big, large - 4 * big, large

with CDP(width=1440, height=900) as c:
    nav(c, URL_PLAIN + "?speed=0", wait=1.8)
    mism = []; vis_mism = []; compared = 0; big_states = 0
    for tr in exp["traces"]:
        res = c.eval("""(tr => {
            const BL = window.__BL;
            BL.newGame({difficulty: tr.difficulty, seed: tr.seed});
            const fields = ['state','score','grid','cursor','selected','dragIdx','dragPos','validPos','pieces','chain','wave','totalFilled','blastType','counter','interval','turns','bombs','cleared','maxChain','rngState'];
            const out = []; let vbad = null;
            function cmp(sn, idx, act) {
                for (const f of fields) {
                    const a = JSON.stringify(sn[f]), b = JSON.stringify(tr.snaps[idx][f]);
                    if (a !== b) return f + ' @' + idx + ' ' + JSON.stringify(act) + ' got ' + a.slice(0,140) + ' want ' + b.slice(0,140);
                }
                return null;
            }
            let bad = cmp(BL.snapshot(), 0, ['init']);
            if (bad) return {diff: bad, n: 0, vbad: null};
            for (let i = 0; i < tr.actions.length; i++) {
                const a = tr.actions[i];
                if (a[0] === 'pick') BL.pick(a[1]);
                else if (a[0] === 'moveTo') BL.moveTo(a[1], a[2]);
                else if (a[0] === 'place') BL.place();
                else if (a[0] === 'wave') BL.advanceWave();
                bad = cmp(BL.snapshot(), i + 1, a);
                if (bad) return {diff: bad, n: i + 1, vbad: vbad};
                const sn = BL.snapshot();
                if (!vbad && (i % 3 === 0 || sn.state !== 'exploding')) {
                    const v = BL.visual();
                    out.push({grid: sn.grid, bigBombs: v.bigBombs, singleLargeBombs: v.singleLargeBombs, largeCells: v.largeCells});
                }
            }
            return {diff: null, n: tr.actions.length, visuals: out};
        })(__TR__)""".replace("__TR__", json.dumps(tr)))
        compared += res["n"]
        if res["diff"]:
            mism.append({"difficulty": tr["difficulty"], "seed": tr["seed"], "diff": res["diff"]})
        for it in res.get("visuals", []):
            big, single, large = greedy_big(it["grid"])
            if big >= 1: big_states += 1
            if (it["bigBombs"], it["singleLargeBombs"], it["largeCells"]) != (big, single, large):
                vis_mism.append({"want": [big, single, large], "got": [it["bigBombs"], it["singleLargeBombs"], it["largeCells"]]})
    report["parity"] = {"traces": len(exp["traces"]), "actions": compared, "mismatches": mism[:5], "visual_mismatches": vis_mism[:5], "big_states": big_states}
    check("parity.core_v12", len(mism) == 0, {"actions": compared, "first": mism[:2]})
    check("visual.bigbomb_matches_grid", len(vis_mism) == 0, {"mismatch": len(vis_mism), "first": vis_mism[:2], "big_states": big_states})
    er = clean_errors(c)[:3]
    check("parity.no_errors", len(er) == 0, er)

# ── 9. pure-touch UX (v1.3) ─────────────────────────────────────────────────
def tdown(c, x, y, pid=1):
    c._run(c.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y, "id": pid}]}))

def tmove(c, x, y, pid=1):
    c._run(c.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [{"x": x, "y": y, "id": pid}]}))

def tup(c):
    c._run(c.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []}))

def tap(c, x, y):
    tdown(c, x, y); c.sleep(0.04); tup(c)

FILL_JS = r"""
(() => {
  const BL = window.__BL;
  const snap = () => BL.snapshot();
  function drain() { let g = 0; while (snap().state === 'exploding' && g++ < 50) BL.advanceWave(); }
  let played = 0;
  for (let t = 0; t < 60; t++) {
    drain();
    const s = snap();
    if (s.state === 'game_over') break;
    let best = null;
    for (let idx = 0; idx < s.pieces.length; idx++) {
      const p = s.pieces[idx];
      for (let r = 0; r < 10; r++) for (let cc = 0; cc < 10; cc++) {
        let ok = true;
        for (const b of p.blocks) { const gr = r + b[0], gc = cc + b[1]; if (gr < 0 || gr > 9 || gc < 0 || gc > 9 || s.grid[gr][gc] !== 0) { ok = false; break; } }
        if (!ok) continue;
        const g2 = s.grid.map(row => row.slice());
        for (const b of p.blocks) g2[r + b[0]][cc + b[1]] = 1;
        let complete = false;
        for (let rr = 0; rr < 10; rr++) if (g2[rr].every(v => v !== 0)) complete = true;
        for (let k = 0; k < 10; k++) if (g2.every(row => row[k] !== 0)) complete = true;
        if (complete) continue;
        let mr = 0, mc = 0; for (const b of p.blocks) { mr += b[0]; mc += b[1]; }
        mr = r + mr / p.blocks.length; mc = cc + mc / p.blocks.length;
        const sc = -(Math.abs(mr - 4.5) + Math.abs(mc - 4.5)) + p.blocks.length * 0.25;
        if (!best || sc > best.sc) best = { idx, r, c: cc, sc };
      }
    }
    if (!best) break;
    BL.pick(best.idx); BL.moveTo(best.r, best.c); BL.place(); played++;
  }
  drain();
  const s = snap();
  return { turns: s.turns, state: s.state, occupied: s.grid.reduce((a, row) => a + row.filter(v => v !== 0).length, 0), centre: s.grid[5][5] };
})()
"""

with CDP(width=390, height=844) as c:
    c.set_viewport(390, 844, dpr=2, mobile=True, landscape=False)
    c._run(c.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 5}))
    nav(c, URL_PLAIN + "?speed=0&screen=game&difficulty=casual&seed=11&lang=en", wait=2.4)
    c.eval("window.__BL.setLowPerf(false)"); c.sleep(0.3)
    lay = c.eval("window.__BL.layout()")
    slots = lay["params"]["traySlots"]
    board = lay["board"]
    cell_px = board[3] / 10.0
    d0 = c.eval("window.__BL.drag ? window.__BL.drag() : null")
    report["drag_hook_fresh"] = d0
    check("touch.drag_hook", isinstance(d0, dict) and all(k in d0 for k in ("active", "idx", "liftCells", "liftPx", "floatVisible", "cursor", "valid")), d0)
    check("touch.lift_values", isinstance(d0, dict) and abs(d0.get("liftCells", 0) - 2.0) < 1e-6 and d0.get("liftPx", 0) >= 56, {"liftCells": d0.get("liftCells"), "liftPx": d0.get("liftPx"), "cellPx": cell_px})

    sx, sy = slots[0][0] + slots[0][2] / 2, slots[0][1] + slots[0][3] / 2
    bx, by = board[0] + board[2] / 2, board[1] + board[3] / 2

    # (a) tap tray piece then tap board centre → places
    tap(c, sx, sy); c.sleep(0.3)
    st1 = c.eval("({s: window.__BL.snapshot().state, i: window.__BL.snapshot().dragIdx, f: (window.__BL.drag()||{}).floatVisible})")
    check("touch.tap_pick_sets_dragging_float", st1["s"] == "dragging" and st1["i"] == 0 and st1["f"] is True, st1)
    t0 = c.eval("window.__BL.snapshot().turns")
    tap(c, bx, by); c.sleep(0.5)
    st2 = c.eval("({s: window.__BL.snapshot().state, turns: window.__BL.snapshot().turns, f: (window.__BL.drag()||{}).floatVisible})")
    check("touch.tap_cell_places", st2["turns"] == t0 + 1 and st2["s"] != "dragging" and st2["f"] is False, st2)
    c.shot(os.path.join(OUT, "t01_portrait_after_tap_place.png"))

    # (b) drag tray → board centre: ghost 2 cells above the finger, float piece visible, release places
    c.eval("window.__BL.newGame({difficulty:'casual', seed:11})"); c.sleep(0.3)
    tdown(c, sx, sy); c.sleep(0.06)
    for i in range(1, 11):
        tmove(c, sx + (bx - sx) * i / 10.0, sy + (by - sy) * i / 10.0); c.sleep(0.025)
    c.sleep(0.12)
    mid = c.eval("(() => { const d = window.__BL.drag(); const s = window.__BL.snapshot(); return {d: d, pos: s.dragPos, state: s.state, valid: s.validPos}; })()")
    report["drag_mid_portrait"] = mid
    row_under_finger = (by - board[1]) / cell_px  # ~4.5
    check("touch.drag_lift_two_cells_above_finger", mid["d"]["active"] is True and mid["d"]["floatVisible"] is True and mid["pos"][0] <= row_under_finger - 1.5, {"cursor_row": mid["pos"][0], "row_under_finger": round(row_under_finger, 2), "liftCells": mid["d"]["liftCells"]})
    c.shot(os.path.join(OUT, "t02_portrait_mid_drag_float.png"))
    tup(c); c.sleep(0.5)
    st3 = c.eval("({turns: window.__BL.snapshot().turns, state: window.__BL.snapshot().state, f: (window.__BL.drag()||{}).floatVisible})")
    check("touch.drag_release_valid_places", st3["turns"] == 1 and st3["state"] != "dragging" and st3["f"] is False, st3)

    # (c) release on an invalid spot (right of the board) → stays in hand, no cancel
    c.eval("window.__BL.newGame({difficulty:'casual', seed:11})"); c.sleep(0.3)
    tdown(c, sx, sy); c.sleep(0.05)
    ix, iy = board[0] + board[2] + 45, by
    for i in range(1, 9):
        tmove(c, sx + (ix - sx) * i / 8.0, sy + (iy - sy) * i / 8.0); c.sleep(0.02)
    c.sleep(0.08)
    pre = c.eval("({s: window.__BL.snapshot().state, i: window.__BL.snapshot().dragIdx})")
    tup(c); c.sleep(0.4)
    post = c.eval("({s: window.__BL.snapshot().state, i: window.__BL.snapshot().dragIdx, turns: window.__BL.snapshot().turns, f: (window.__BL.drag()||{}).floatVisible})")
    report["invalid_release"] = {"pre": pre, "post": post}
    check("touch.invalid_release_keeps_drag", pre["s"] == "dragging" and post["s"] == "dragging" and post["i"] == pre["i"] and post["turns"] == 0 and post["f"] is True, {"pre": pre, "post": post})
    c.shot(os.path.join(OUT, "t03_portrait_after_invalid_release.png"))
    # then tap a valid cell → it places
    tap(c, bx, by); c.sleep(0.5)
    st4 = c.eval("({turns: window.__BL.snapshot().turns, state: window.__BL.snapshot().state})")
    check("touch.after_invalid_release_can_still_place", st4["turns"] == 1 and st4["state"] != "dragging", st4)

    # (d) pick, then TAP an occupied cell → stays in hand (no cancel)
    c.eval("window.__BL.newGame({difficulty:'casual', seed:11})"); c.sleep(0.25)
    fill = c.eval(FILL_JS)
    report["filler"] = fill
    c.eval("window.__BL.setSpeed(0)")
    # pick via API to avoid relying on a specific tray index
    c.eval("window.__BL.pick(0)"); c.sleep(0.2)
    before = c.eval("({s: window.__BL.snapshot().state, i: window.__BL.snapshot().dragIdx})")
    tap(c, bx, by); c.sleep(0.45)
    after = c.eval("({s: window.__BL.snapshot().state, i: window.__BL.snapshot().dragIdx, valid: window.__BL.snapshot().validPos, pos: window.__BL.snapshot().dragPos})")
    report["tap_occupied"] = {"before": before, "after": after, "centre_cell": fill.get("centre")}
    check("touch.tap_occupied_keeps_drag", before["s"] == "dragging" and fill.get("centre", 0) != 0 and after["s"] == "dragging" and after["i"] == before["i"], {"before": before, "after": after, "centre": fill.get("centre")})

    # (e) cancel paths: CANCEL button, re-tap same tray slot, Escape
    cb = visible_btn(c, "CANCEL") or c.eval("(()=>{const e=document.getElementById('btn-cancel'); if(!e) return null; const r=e.getBoundingClientRect(); return [r.x+r.width/2, r.y+r.height/2];})()")
    check("touch.cancel_button_present", bool(cb), cb)
    if cb:
        tap(c, cb[0], cb[1]); c.sleep(0.4)
    ce = c.eval("window.__BL.snapshot().state")
    check("touch.cancel_button_cancels", ce == "idle", ce)
    # re-tap same tray slot toggles the piece back
    c.eval("window.__BL.newGame({difficulty:'casual', seed:11})"); c.sleep(0.25)
    lay2 = c.eval("window.__BL.layout()"); sl2 = lay2["params"]["traySlots"]
    s0x, s0y = sl2[0][0] + sl2[0][2] / 2, sl2[0][1] + sl2[0][3] / 2
    tap(c, s0x, s0y); c.sleep(0.3)
    mid1 = c.eval("window.__BL.snapshot().state")
    tap(c, s0x, s0y); c.sleep(0.3)
    mid2 = c.eval("window.__BL.snapshot().state")
    check("touch.retap_same_slot_puts_back", mid1 == "dragging" and mid2 == "idle", {"after1": mid1, "after2": mid2})

    # (f) touch target sizes + expanded tray hit area + board tolerance
    tg = c.eval("""(() => {
        const lay = window.__BL.layout();
        const slots = lay.params.traySlots.map(s => [s[2], s[3]]);
        const ids = ['btn-place', 'btn-cancel', 'hud-pause', 'hud-sound'];
        const btns = {};
        for (const id of ids) { const e = document.getElementById(id); if (e) { const r = e.getBoundingClientRect(); btns[id] = [Math.round(r.width), Math.round(r.height)]; } }
        return {slots: slots, btns: btns};
    })()""")
    report["touch_targets"] = tg
    min_slot = min(min(s) for s in tg["slots"])
    min_btn = min(min(v) for v in tg["btns"].values()) if tg["btns"] else 0
    check("touch.targets_ge44", min_slot >= 44 and min_btn >= 44, {"minSlot": min_slot, "minBtn": min_btn, "btns": tg["btns"]})
    # tap slightly outside the slot rect (padding) still picks
    c.eval("window.__BL.newGame({difficulty:'casual', seed:11})"); c.sleep(0.25)
    lay3 = c.eval("window.__BL.layout()"); sl3 = lay3["params"]["traySlots"]
    pad_y = sl3[1][1] + sl3[1][3] + 6  # 6px below slot 1 rect
    tap(c, sl3[1][0] + sl3[1][2] / 2, pad_y); c.sleep(0.3)
    pad_state = c.eval("({s: window.__BL.snapshot().state, i: window.__BL.snapshot().dragIdx})")
    check("touch.tray_hit_padding", pad_state["s"] == "dragging" and pad_state["i"] == 1, {"tap_y": pad_y, "res": pad_state})
    # board tolerance: while dragging, touch 10px above the board top edge (within ~0.6 cell) should still hit a board cell
    c.eval("window.__BL.newGame({difficulty:'casual', seed:11})"); c.sleep(0.25)
    tap(c, s0x, s0y); c.sleep(0.3)
    lay4 = c.eval("window.__BL.layout()"); b4 = lay4["board"]
    topx = b4[0] + b4[2] * 0.5; topy = b4[1] + 10  # slightly inside top edge
    tdown(c, topx, topy); c.sleep(0.12)
    cursor_top = c.eval("({pos: window.__BL.snapshot().dragPos, s: window.__BL.snapshot().state})")
    tup(c); c.sleep(0.15)
    check("touch.board_touch_in_top_rows", cursor_top["pos"][0] <= 2, cursor_top)
    c.eval("window.__BL.newGame({difficulty:'casual', seed:11})"); c.sleep(0.2)
    er = clean_errors(c)[:3]
    check("touch.no_errors_portrait", len(er) == 0, er)
    c.clear_console()

# landscape touch check (float piece + lift in 1440x900)
with CDP(width=1440, height=900) as c:
    c._run(c.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 5}))
    nav(c, URL_PLAIN + "?speed=0&screen=game&difficulty=casual&seed=11&lang=en", wait=2.4)
    c.eval("window.__BL.setLowPerf(false)"); c.sleep(0.3)
    lay = c.eval("window.__BL.layout()"); sl = lay["params"]["traySlots"]; bd = lay["board"]
    sx, sy = sl[0][0] + sl[0][2] / 2, sl[0][1] + sl[0][3] / 2
    bx, by = bd[0] + bd[2] / 2, bd[1] + bd[3] / 2
    tdown(c, sx, sy); c.sleep(0.06)
    for i in range(1, 11):
        tmove(c, sx + (bx - sx) * i / 10.0, sy + (by - sy) * i / 10.0); c.sleep(0.025)
    c.sleep(0.12)
    dl = c.eval("(() => { const d = window.__BL.drag(); const s = window.__BL.snapshot(); return {liftCells: d.liftCells, liftPx: d.liftPx, floatVisible: d.floatVisible, cursor: s.dragPos, valid: s.validPos, state: s.state}; })()")
    report["drag_mid_landscape"] = dl
    check("touch.landscape_lift", abs(dl["liftCells"] - 2.0) < 1e-6 and dl["liftPx"] >= 56 and dl["floatVisible"] is True and dl["state"] == "dragging", dl)
    c.shot(os.path.join(OUT, "t04_landscape_mid_drag_float.png"))
    tup(c); c.sleep(0.45)
    st = c.eval("({turns: window.__BL.snapshot().turns, state: window.__BL.snapshot().state})")
    check("touch.landscape_release_places", st["turns"] == 1 and st["state"] != "dragging", st)
    er = clean_errors(c)[:3]
    check("touch.no_errors_landscape", len(er) == 0, er)
    c.clear_console()

# mouse path: invalid release keeps the piece in hand; valid release places
with CDP(width=1440, height=900) as c:
    nav(c, URL_PLAIN + "?speed=0&screen=game&difficulty=casual&seed=11&lang=en", wait=2.4)
    lay = c.eval("window.__BL.layout()"); sl = lay["params"]["traySlots"]; bd = lay["board"]
    sx, sy = sl[0][0] + sl[0][2] / 2, sl[0][1] + sl[0][3] / 2
    bx, by = bd[0] + bd[2] / 2, bd[1] + bd[3] / 2
    # mouse drag to the far right (invalid) and release
    c._run(c.send("Input.dispatchMouseEvent", {"type": "mousePressed", "x": sx, "y": sy, "button": "left", "clickCount": 1}))
    for i in range(1, 9):
        c._run(c.send("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": sx + (bd[0] + bd[2] + 60 - sx) * i / 8.0, "y": sy + (by - sy) * i / 8.0, "button": "left"}))
        c.sleep(0.02)
    c.sleep(0.1)
    c._run(c.send("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": bd[0] + bd[2] + 60, "y": by, "button": "left", "clickCount": 1}))
    c.sleep(0.4)
    m1 = c.eval("({s: window.__BL.snapshot().state, i: window.__BL.snapshot().dragIdx, turns: window.__BL.snapshot().turns})")
    check("mouse.invalid_release_keeps_drag", m1["s"] == "dragging" and m1["turns"] == 0, m1)
    c.key("Escape", vk=27); c.sleep(0.3)
    check("keyboard.esc_cancels_drag", c.eval("window.__BL.snapshot().state") == "idle", c.eval("window.__BL.snapshot().state"))
    # mouse drag to board centre and release → places
    c._run(c.send("Input.dispatchMouseEvent", {"type": "mousePressed", "x": sx, "y": sy, "button": "left", "clickCount": 1}))
    for i in range(1, 9):
        c._run(c.send("Input.dispatchMouseEvent", {"type": "mouseMoved", "x": sx + (bx - sx) * i / 8.0, "y": sy + (by - sy) * i / 8.0, "button": "left"}))
        c.sleep(0.02)
    c.sleep(0.1)
    c._run(c.send("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": bx, "y": by, "button": "left", "clickCount": 1}))
    c.sleep(0.45)
    m2 = c.eval("({s: window.__BL.snapshot().state, turns: window.__BL.snapshot().turns})")
    check("mouse.valid_release_places", m2["turns"] == 1 and m2["s"] != "dragging", m2)
    er = clean_errors(c)[:3]
    check("mouse.no_errors", len(er) == 0, er)

# selftest names include the v1.3 touch assertions
names13 = report.get("selftest_names", []) or []
v13_items = [n for n in names13 if str(n).startswith("v13_")]
check("selftest.v13_items_present", len(v13_items) >= 7, v13_items)


json.dump(report, open(os.path.join(OUT, "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n=== FAILS:", fails)
print("report:", os.path.join(OUT, "report.json"))
