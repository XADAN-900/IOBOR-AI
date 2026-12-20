"""IOBOR AI interactive menu (/help).
↑/↓ move · Enter select · Esc / ← back · number keys jump.
Every menu item returns a command string (e.g. "/lang en") or a plain message that the chat loop runs as if typed."""
import shutil
import sys

from rich.table import Table
from rich import box

import dil
import dunya
import iskelet

MAVI = "#4c94ff"

LANG_QUICK = ["en", "tr", "de", "fr", "es", "it", "pt", "ru", "ar", "ja", "zh", "ko", "az"]

MODES = [  # (key, label, description)
    ("normal", "Normal", "balanced everyday assistant"),
    ("kod", "Coder", "senior engineer: working code first"),
    ("ogretmen", "Teacher", "explains step by step with examples"),
    ("yazar", "Writer", "creative, rich, literary writing"),
    ("kisa", "Brief", "answers in at most 3 sentences"),
    ("analist", "Analyst", "deep analysis, pros/cons, clear recommendation"),
    ("cevirmen", "Translator", "translates everything you type"),
]
MODE_ALIAS = {"normal": "normal", "code": "kod", "coder": "kod", "teacher": "ogretmen", "tutor": "ogretmen", "writer": "yazar",
              "brief": "kisa", "short": "kisa", "analyst": "analist", "translator": "cevirmen", "translate": "cevirmen"}

TEMPS = [("Precise", 0.2, "facts, code, exact answers"), ("Balanced", 0.5, "recommended"),
         ("Creative", 0.8, "stories, ideas, marketing"), ("Wild", 1.1, "very free, may wander")]
LENGTHS = [("Short", 512, "quick answers"), ("Normal", 1024, "most questions"), ("Long", 2048, "recommended · essays, speeches, code"),
           ("Very long", 4096, "long documents (needs a big context)")]


def mode_label(key):
    return next((m[1] for m in MODES if m[0] == key), key)


# ------------------------------------------------------------------ widgets
def sec(console, baslik, ogeler, secili=0, ipucu=None, geri="Back"):
    """ogeler: [(label, description)] -> selected index or None (Esc, Ctrl+C or the Back item).
    Only Esc / Ctrl+C / the last "Back" item leave a menu; ← → and unknown keys do nothing, so a wrong key never cancels.
    Long lists scroll and can be filtered by typing."""
    if not ogeler:
        return None
    ogeler = list(ogeler)
    n0 = len(ogeler)
    if geri:
        ogeler.append(("‹ " + geri, ""))
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        r = _sec_duz(console, baslik, ogeler)
        return None if (r is None or r >= n0) else r
    try:
        from prompt_toolkit.application import Application
        from prompt_toolkit.key_binding import KeyBindings
        from prompt_toolkit.layout import Layout, HSplit, Window
        from prompt_toolkit.layout.controls import FormattedTextControl
        from prompt_toolkit.styles import Style
        from prompt_toolkit.keys import Keys
    except Exception:
        r = _sec_duz(console, baslik, ogeler)
        return None if (r is None or r >= n0) else r

    filtreli = n0 > 12
    ipucu = ipucu or ("↑↓ move · Enter select · type to filter · Esc back" if filtreli else "↑↓ move · Enter select · Esc back")
    try:
        satir = shutil.get_terminal_size().lines
    except Exception:
        satir = 24
    pencere = max(6, min(16, satir - 8))
    gen = min(34, max(len(o[0]) for o in ogeler) + 2)
    durum = {"i": max(0, min(secili, len(ogeler) - 1)), "q": "", "ust": 0}

    def gorunen():
        q = durum["q"].lower()
        liste = [k for k, (et, ac) in enumerate(ogeler)
                 if not q or q in et.lower() or q in ac.lower() or k == len(ogeler) - 1 and geri]
        return liste

    def ciz():
        liste = gorunen()
        durum["i"] = max(0, min(durum["i"], len(liste) - 1))
        i = durum["i"]
        if i < durum["ust"]:
            durum["ust"] = i
        if i >= durum["ust"] + pencere:
            durum["ust"] = i - pencere + 1
        ust = durum["ust"]
        out = [("class:baslik", f"  ☾ {baslik}\n")]
        out.append(("class:ac", f"  filter: {durum['q']}▏\n\n") if filtreli else ("", "\n"))
        if ust > 0:
            out.append(("class:ipucu", "      ↑ more\n"))
        for pos in range(ust, min(len(liste), ust + pencere)):
            k = liste[pos]
            et, ac = ogeler[k]
            no = f"{k + 1}" if (not filtreli and k < 9) else " "
            if pos == i:
                out += [("class:ok", "  ❯ "), ("class:secili", f"{et:<{gen}}"), ("class:secili-ac", f"{ac}\n")]
            else:
                out += [("class:no", f"  {no} "), ("class:oge", f"{et:<{gen}}"), ("class:ac", f"{ac}\n")]
        if ust + pencere < len(liste):
            out.append(("class:ipucu", "      ↓ more\n"))
        out.append(("class:ipucu", f"\n  {ipucu}"))
        return out

    kb = KeyBindings()

    def hareket(d):
        liste = gorunen()
        if liste:
            durum["i"] = (durum["i"] + d) % len(liste)

    @kb.add("up")
    def _(e):
        hareket(-1)

    @kb.add("down")
    @kb.add("tab")
    def _(e):
        hareket(1)

    @kb.add("pageup")
    def _(e):
        hareket(-pencere)

    @kb.add("pagedown")
    def _(e):
        hareket(pencere)

    @kb.add("home")
    def _(e):
        durum["i"] = 0

    @kb.add("end")
    def _(e):
        durum["i"] = max(0, len(gorunen()) - 1)

    @kb.add("enter")
    def _(e):
        liste = gorunen()
        if not liste:
            return
        k = liste[max(0, min(durum["i"], len(liste) - 1))]
        e.app.exit(result=None if (geri and k == len(ogeler) - 1) else k)

    @kb.add("escape", eager=True)
    @kb.add("c-c")
    def _(e):
        if durum["q"]:
            durum["q"] = ""
            durum["i"] = 0
        else:
            e.app.exit(result=None)

    @kb.add("left")
    @kb.add("right")
    @kb.add("delete")
    @kb.add("insert")
    def _(e):
        pass

    if filtreli:
        @kb.add("backspace")
        @kb.add("c-h")
        def _(e):
            durum["q"] = durum["q"][:-1]
            durum["i"] = 0

        @kb.add(Keys.Any)
        def _(e):
            d = e.data
            if d and d.isprintable() and len(d) == 1:
                durum["q"] += d
                durum["i"] = 0
    else:
        @kb.add("k")
        def _(e):
            hareket(-1)

        @kb.add("j")
        def _(e):
            hareket(1)

        for d in range(1, min(n0, 9) + 1):
            @kb.add(str(d))
            def _(e, d=d):
                e.app.exit(result=d - 1)

    stil = Style.from_dict({
        "baslik": f"bold {MAVI}", "ok": f"bold {MAVI}", "secili": "bold #ffffff", "secili-ac": "#9cc9ff",
        "no": "#4a5a78", "oge": "#d6e2f5", "ac": "#6b7c99", "ipucu": "#4a5a78",
    })
    app = Application(layout=Layout(HSplit([Window(FormattedTextControl(ciz), always_hide_cursor=True)])),
                      key_bindings=kb, style=stil, full_screen=False, erase_when_done=True, mouse_support=False)
    try:
        return app.run()
    except Exception:
        r = _sec_duz(console, baslik, ogeler)
        return None if (r is None or r >= n0) else r


def _sec_duz(console, baslik, ogeler):
    console.print(f"[bold {MAVI}]☾ {baslik}[/bold {MAVI}]")
    for k, (et, ac) in enumerate(ogeler, 1):
        console.print(f"  [cyan]{k:>2}[/cyan]  {et}  [grey50]{ac}[/grey50]", highlight=False)
    try:
        s = console.input("Number (Enter = back): ").strip()
    except (EOFError, KeyboardInterrupt):
        return None
    return int(s) - 1 if s.isdigit() and 1 <= int(s) <= len(ogeler) else None


def sor(console, soru, varsayilan=""):
    """Free-text input. Empty -> default (or None when there is no default)."""
    ek = f" [grey50](Enter = {varsayilan})[/grey50]" if varsayilan else " [grey50](Enter = cancel)[/grey50]"
    try:
        s = console.input(f"[bold {MAVI}]›[/bold {MAVI}] {soru}{ek}: ").strip()
    except (EOFError, KeyboardInterrupt):
        return None
    return s or (varsayilan or None)


def dil_sec(console, otomatik=True, baslik="Reply language"):
    """Picker with ALL supported languages (scrollable, type to filter)."""
    ogeler, kodlar = [], []
    if otomatik:
        ogeler.append(("Auto", "reply in the language I write in"))
        kodlar.append("auto")
    sirali = LANG_QUICK + sorted((k for k in dil.DILLER if k not in LANG_QUICK), key=lambda k: dil.en_ad(k))
    # every other living language from Unicode CLDR (via Babel): Icelandic, Yoruba, Zulu, Welsh, Basque, ...
    diger = [k for k in dunya.kodlar() if k not in dil.DILLER and dunya.en_ad(k) and dunya.ad(k)]
    sirali += sorted(diger, key=lambda k: dunya.en_ad(k))
    for k in sirali:
        ogeler.append((dil.ad(k), dil.en_ad(k) + f" · {k}"))
        kodlar.append(k)
    ogeler.append(("Other…", "type any language name or code"))
    s = sec(console, f"{baslik} ({len(sirali)} languages)", ogeler)
    if s is None:
        return None
    if s == len(ogeler) - 1:
        yaz = sor(console, "Language (e.g. Swedish, hi, Ελληνικά)")
        return dil.kod_coz(yaz) if yaz else None
    return kodlar[s]


# ------------------------------------------------------------------ menu tree
def ana_menu(console, d):
    """d: current state {lang, mode, think, voice, temp, length, auto_ok, agent, plan, model}. -> command / message / None"""
    while True:
        s = sec(console, "IOBOR AI", [
            ("Chat", "mode, deep thinking, translate, retry"),
            ("Create", "projects, websites, documents, save code"),
            ("Web & knowledge", "web search, answer from your files"),
            ("Memory", "what IOBOR AI remembers about you"),
            ("Voice", "read answers aloud, talk with your microphone"),
            ("Settings", "language · model · creativity · length · speed test"),
            ("Session & files", "status, save, clear, folders, git"),
            ("Exit IOBOR AI", ""),
        ], geri="Close menu")
        if s is None:
            return None
        alt = [menu_sohbet, menu_uret, menu_web, menu_hafiza, menu_ses, menu_ayarlar, menu_oturum][s] if s < 7 else None
        if s == 7:
            return "/exit"
        r = alt(console, d)
        if r:
            return r


def menu_sohbet(console, d):
    think = {"auto": "Auto", True: "On", False: "Off"}.get(d["think"], "Auto")
    s = sec(console, "Chat", [
        ("Mode", f"now: {mode_label(d['mode'])}"),
        ("Deep thinking", f"now: {think} · reasons step by step before answering"),
        ("Translate…", "translate a text (or the last answer)"),
        ("Retry last answer", "generate the last answer again"),
        ("Copy last answer", "to the clipboard"),
    ])
    if s == 0:
        m = sec(console, "Mode", [(lbl, desc) for _, lbl, desc in MODES], [x[0] for x in MODES].index(d["mode"]) if d["mode"] in [x[0] for x in MODES] else 0)
        if m is None:
            return None
        if MODES[m][0] == "cevirmen":
            k = dil_sec(console, otomatik=False, baslik="Translate everything into")
            return f"/mode translator {k}" if k else None
        return f"/mode {MODES[m][0]}"
    if s == 1:
        t = sec(console, "Deep thinking", [("Auto", "only for hard questions (recommended)"), ("On", "always · slower, more careful"),
                                           ("Off", "fastest")])
        return {0: "/think auto", 1: "/think on", 2: "/think off"}.get(t)
    if s == 2:
        k = dil_sec(console, otomatik=False, baslik="Translate into")
        if not k:
            return None
        metin = sor(console, "Text to translate", "last answer")
        return f"/translate {k}" + ("" if metin in (None, "last answer") else f" {metin}")
    return {3: "/retry", 4: "/copy"}.get(s)


def menu_uret(console, d):
    agent = {"oto": "Auto", "ac": "Always", "kapat": "Off"}.get(d["agent"], "Auto")
    s = sec(console, "Create", [
        ("New project from template", "tested, working starter: API, web app, game, extension…"),
        ("Build a website…", "describe it; IOBOR AI designs and writes it"),
        ("Create a document…", "Word, PDF, PowerPoint, Excel with cover & charts"),
        ("Write code…", "describe what you need"),
        ("Save code from last answer", "writes the code blocks to files"),
        ("Agent mode", f"now: {agent} · when IOBOR AI may create files and run commands"),
        ("Plan mode", f"now: {'On' if d['plan'] else 'Off'} · read-only, changes nothing"),
        ("Undo last changes", "restore files changed by the last task"),
    ])
    if s == 0:
        sab = iskelet.listele()
        t = sec(console, "Project template", [(k, ad) for k, ad, _ in sab])
        if t is None:
            return None
        k = sab[t][0]
        ad = sor(console, "Project name", k.replace("-", " ").title())
        klasor = sor(console, "Folder", "desktop/" + iskelet._slug(ad or k))
        klasor = (klasor or "").replace("desktop/", "masaustu/", 1)
        return f"/new {k} {klasor} {ad or ''}".strip()
    if s == 1:
        x = sor(console, "Describe the website (business, style, sections)")
        return f"Build a website on my desktop: {x}" if x else None
    if s == 2:
        t = sec(console, "Document type", [("Word (.docx)", ""), ("PDF", ""), ("PowerPoint (.pptx)", ""), ("Excel (.xlsx)", ""),
                                           ("Web page (.html)", "")])
        if t is None:
            return None
        tur = ["Word", "PDF", "PowerPoint", "Excel", "HTML"][t]
        x = sor(console, "What should the document be about?")
        return f"Create a {tur} document on my desktop: {x}" if x else None
    if s == 3:
        x = sor(console, "What should the code do?")
        return f"Write code: {x}" if x else None
    if s == 4:
        x = sor(console, "Folder", "auto")
        return "/savecode" + ("" if x in (None, "auto") else f" {x}")
    if s == 5:
        t = sec(console, "Agent mode", [("Auto", "turns on when you ask to create/run something (recommended)"),
                                        ("Always", "every message can create files and run commands"), ("Off", "chat only")])
        return {0: "/agent auto", 1: "/agent on", 2: "/agent off"}.get(t)
    return {6: "/plan", 7: "/undo"}.get(s)


def menu_web(console, d):
    s = sec(console, "Web & knowledge", [
        ("Search the web…", "reads the best pages and answers with sources"),
        ("Add files to knowledge base…", "PDF, Word, Excel, PowerPoint, text, code or a whole folder"),
        ("Knowledge base contents", "documents IOBOR AI answers from"),
        ("Search knowledge base…", ""),
        ("Clear knowledge base", ""),
        ("Attach a file to next message…", ""),
    ])
    if s == 0:
        x = sor(console, "Search for")
        return f"/search {x}" if x else None
    if s == 1:
        x = sor(console, "File or folder path")
        return f"/kb add {x}" if x else None
    if s == 2:
        return "/kb"
    if s == 3:
        x = sor(console, "Search words")
        return f"/kb search {x}" if x else None
    if s == 4:
        return "/kb clear" if sec(console, "Clear the knowledge base?", [("No", ""), ("Yes, clear it", "")]) == 1 else None
    if s == 5:
        x = sor(console, "File path")
        return f"/file {x}" if x else None
    return None


def menu_hafiza(console, d):
    s = sec(console, "Memory", [
        ("Remember something…", "a fact about you, kept across sessions"),
        ("Show my memory", ""),
        ("Forget…", "one note or everything"),
        ("Project notes", "IOBOR.md in the working folder"),
        ("Create project notes", "IOBOR AI studies the project and writes IOBOR.md"),
    ])
    if s == 0:
        x = sor(console, "What should I remember?")
        return f"/remember {x}" if x else None
    if s == 1:
        return "/memory"
    if s == 2:
        x = sor(console, "Note number, or 'all'")
        return f"/forget {x}" if x else None
    return {3: "/notes", 4: "/init"}.get(s)


def menu_ses(console, d):
    s = sec(console, "Voice", [
        ("Read answers aloud", f"now: {'On' if d['voice'] else 'Off'} · uses a voice in the answer's language"),
        ("Talk", "speak into the microphone; the language is detected"),
    ])
    return {0: "/voice", 1: "/listen"}.get(s)


def menu_ayarlar(console, d):
    temp = next((f"{n} ({v})" for n, v, _ in TEMPS if abs(v - d["temp"]) < 0.01), str(d["temp"]))
    length = next((f"{n} ({v})" for n, v, _ in LENGTHS if v == d["length"]), str(d["length"]))
    lang = "Auto (the language you write in)" if d["lang"] == "oto" else f"{dil.ad(d['lang'])} · {dil.en_ad(d['lang'])}"
    s = sec(console, "Settings", [
        ("Language", f"now: {lang} · 300+ languages"),
        ("Model", f"now: {d['model']}"),
        ("Creativity", f"now: {temp}"),
        ("Response length", f"now: {length}"),
        ("Auto web search", "On · searches the internet for news, prices, weather" if d.get("oto_web", True) else "Off · only when you use /search"),
        ("Command approval", "Off · runs commands without asking" if d["auto_ok"] else "On · asks before running commands"),
        ("Speed test", "benchmark this model on your PC"),
        ("Advanced", "health check, system prompt, tools, MCP"),
    ])
    if s == 0:
        k = dil_sec(console)
        return f"/lang {k}" if k else None
    if s == 1:
        return "/model pick"
    if s == 2:
        t = sec(console, "Creativity", [(f"{n}", f"{v} · {a}") for n, v, a in TEMPS])
        return f"/temp {TEMPS[t][1]}" if t is not None else None
    if s == 3:
        t = sec(console, "Response length", [(f"{n}", f"{v} tokens · {a}") for n, v, a in LENGTHS])
        return f"/length {LENGTHS[t][1]}" if t is not None else None
    if s == 7:
        a = sec(console, "Advanced", [("Health check", "packages, engine, git, disk, internet"), ("System prompt", ""),
                                      ("Installed tools", "compilers, package managers, paths"), ("MCP servers", "connect extra tools")])
        return {0: "/doctor", 1: "/system", 2: "/tools", 3: "/mcp"}.get(a)
    return {4: "/autoweb", 5: "/auto", 6: "/bench"}.get(s)


def menu_oturum(console, d):
    s = sec(console, "Session & files", [
        ("Status", "context, mode, language, memory"),
        ("Save conversation", "as a Markdown file"),
        ("Clear conversation", "start fresh"),
        ("Continue last session", ""),
        ("Compact history", "summarise to free up context"),
        ("Open last folder", "in File Explorer"),
        ("Change working folder…", ""),
        ("Git", "changes, commit, code review"),
    ])
    if s == 6:
        x = sor(console, "Folder path")
        return f"/cd {x}" if x else None
    return {0: "/status", 1: "/save", 2: "/clear", 3: "/continue", 4: "/compact", 5: "/open", 7: "/git"}.get(s)


# ------------------------------------------------------------------ command reference
KOMUT_LISTESI = [
    ("Menu", [
        ("/help", "open the menu (everything is reachable from here)"),
        ("/git [commit|review]", "changes, commit (AI writes the message), code review"),
        ("!command", "run a shell command yourself"),
    ]),
    ("Chat", [
        ("/lang [auto|name|code]", "reply language · auto = the language you write in"),
        ("/mode [name]", "normal, coder, teacher, writer, brief, analyst, translator <language>"),
        ("/think [auto|on|off]", "deep thinking before answering"),
        ("/translate <language> [text]", "translate (no text = last answer)"),
        ("/retry", "generate the last answer again"),
        ("/copy · /paste", "copy last answer · attach clipboard text"),
        ("/calc <expression>", "exact calculator (plain math like 18% * 1250 is solved instantly)"),
        ("/autoweb [on|off]", "search the web by itself for news, prices, weather, latest info"),
    ]),
    ("Create", [
        ("/new [type folder name]", "project from a tested template"),
        ("/savecode [folder]", "save code blocks from the last answer to files"),
        ("/agent auto|on|off", "when IOBOR AI may create files and run commands"),
        ("/plan", "read-only plan mode"),
        ("/undo", "restore files changed by the last task"),
        ("/auto", "toggle command approval"),
    ]),
    ("Web & knowledge", [
        ("/search <question>", "answer from the web with sources"),
        ("/kb add <file|folder>", "add documents to the knowledge base"),
        ("/kb [list|search|remove|clear]", "manage the knowledge base"),
        ("/file <path>  ·  @path", "attach a file to the next message"),
    ]),
    ("Memory", [
        ("/remember <note>", "remember something about you"),
        ("/memory · /forget <n|all>", "show · forget"),
        ("/notes [note] · /init", "project notes (IOBOR.md)"),
    ]),
    ("Voice", [("/voice [on|off]", "read answers aloud"), ("/listen", "talk with your microphone")]),
    ("Settings", [
        ("/model [name|pick|search <word>]", "list, pick or download models"),
        ("/temp <0.1-1.5> · /length <tokens>", "creativity · response length"),
        ("/bench", "speed & quality test on this PC"),
        ("/system · /tools · /mcp", "system prompt · installed tools · MCP servers"),
    ]),
    ("Session & files", [
        ("/status · /save · /clear", "status · save chat · start fresh"),
        ("/continue · /compact", "load last session · summarise history"),
        ("/open · /cd <path> · /folder", "open folder · change folder"),
        ("/exit", "quit"),
    ]),
]


def komut_tablosu(console):
    t = Table(box=box.ROUNDED, border_style="#1d3a66", title=f"[bold {MAVI}]IOBOR AI · commands[/bold {MAVI}]", padding=(0, 2))
    t.add_column("Command", style="bold cyan", no_wrap=True)
    t.add_column("What it does")
    for grup, satirlar in KOMUT_LISTESI:
        t.add_row(f"[bold {MAVI}]{grup}[/bold {MAVI}]", "")
        for k, a in satirlar:
            t.add_row("  " + k.replace("[", "\\["), a)
    console.print(t)
    console.print("[grey50]Tip: end a line with \\ to write several lines · Ctrl+C stops an answer.[/grey50]")
