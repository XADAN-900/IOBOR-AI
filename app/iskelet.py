"""Proje iskeletleri: IOBOR AI yeni bir proje istendiğinde sıfırdan yazmak yerine test edilmiş, çalışan bir iskeletle başlar,
sonra isteğe göre düzenler. Küçük yerel modellerde hem hızlı hem hatasız sonuç verir.

Kullanım:  iskelet.olustur("fastapi", "C:/Users/ben/Desktop/gorev-api", "Görev API", dil="tr")
"""
import os
import re
import json
import textwrap


def _d(s):
    return textwrap.dedent(s).lstrip("\n")


def _slug(ad):
    t = (ad or "proje").lower()
    t = t.translate(str.maketrans("çğıöşüâîû", "cgiosuaiu"))
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return t or "proje"


def _modul(ad):
    m = _slug(ad).replace("-", "_")
    return ("p_" + m) if m[0].isdigit() else m


GITIGNORE_PY = "__pycache__/\n*.pyc\n.venv/\nvenv/\n.pytest_cache/\n.env\ndist/\nbuild/\n*.egg-info/\n"
GITIGNORE_NODE = "node_modules/\ndist/\n.env\n*.log\n.DS_Store\n"

# Ay teması: tüm arayüzlü iskeletlerde ortak CSS (siyah, mavi, beyaz)
AY_CSS = _d("""
:root{--gece:#070b14;--yuzey:#0f1a2e;--kenar:#1e2d4a;--mavi:#2f7af0;--acik:#9cc9ff;--metin:#eaf2ff;--soluk:#9fb2d4;--r:14px}
*{box-sizing:border-box;margin:0;padding:0}
body{min-height:100vh;font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--metin);
 background:radial-gradient(900px 500px at 80% -10%,rgba(47,122,240,.25),transparent 60%),linear-gradient(160deg,#03060d,#0b1630);}
.kap{max-width:760px;margin:0 auto;padding:48px 20px}
h1{font-size:2.2rem;display:flex;align-items:center;gap:12px}
.ay{width:34px;height:34px;border-radius:50%;box-shadow:-9px 5px 0 0 #eef4ff;transform:translateX(9px);filter:drop-shadow(0 0 10px rgba(150,190,255,.7))}
.alt{color:var(--soluk);margin:8px 0 28px}
.kart{background:var(--yuzey);border:1px solid var(--kenar);border-radius:var(--r);padding:20px;margin-bottom:14px}
form{display:flex;gap:10px;margin-bottom:22px}
input{flex:1;padding:13px 15px;border-radius:12px;border:1px solid var(--kenar);background:#0a1324;color:var(--metin);font-size:1rem}
input:focus{outline:2px solid var(--mavi);border-color:transparent}
button{padding:12px 20px;border:0;border-radius:12px;background:var(--mavi);color:#fff;font-weight:600;cursor:pointer}
button:hover{filter:brightness(1.1)}button.sil{background:transparent;color:var(--soluk);padding:6px 10px}
ul{list-style:none;display:grid;gap:10px}
li{display:flex;justify-content:space-between;align-items:center;gap:10px;background:var(--yuzey);border:1px solid var(--kenar);border-radius:12px;padding:12px 16px}
li.bitti span{text-decoration:line-through;color:var(--soluk)}
.bos{color:var(--soluk);text-align:center;padding:30px}
footer{color:var(--soluk);font-size:.85rem;text-align:center;margin-top:36px}
""")


def _readme(ad, aciklama, kurulum, calistir, test, dil, ek=""):
    if dil == "tr":
        return _d(f"""
        # {ad}

        {aciklama}

        ## Kurulum
        ```bash
        {kurulum}
        ```

        ## Çalıştırma
        ```bash
        {calistir}
        ```
        """) + (f"\n## Test\n```bash\n{test}\n```\n" if test else "") + ek + "\n---\n☾ IOBOR AI ile oluşturuldu.\n"
    return _d(f"""
    # {ad}

    {aciklama}

    ## Setup
    ```bash
    {kurulum}
    ```

    ## Run
    ```bash
    {calistir}
    ```
    """) + (f"\n## Test\n```bash\n{test}\n```\n" if test else "") + ek + "\n---\n☾ Created with IOBOR AI.\n"


# ---------------------------------------------------------------------------------------------- şablonlar
def python_cli(ad, dil):
    m = _modul(ad)
    s = _slug(ad)
    return {
        f"{m}/__init__.py": f'"""{ad}"""\n__version__ = "0.1.0"\n',
        f"{m}/cekirdek.py": _d('''
            """İş mantığı: komut satırından bağımsız, test edilebilir fonksiyonlar."""


            def selamla(ad: str, dil: str = "tr") -> str:
                kalip = {"tr": "Merhaba, {ad}!", "en": "Hello, {ad}!", "de": "Hallo, {ad}!"}
                return kalip.get(dil, kalip["en"]).format(ad=ad.strip() or "dünya")


            def istatistik(sayilar: list[float]) -> dict:
                if not sayilar:
                    raise ValueError("en az bir sayı gerekli")
                s = sorted(sayilar)
                n = len(s)
                orta = s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2
                return {"adet": n, "toplam": sum(s), "ortalama": sum(s) / n, "medyan": orta, "en_kucuk": s[0], "en_buyuk": s[-1]}
            '''),
        f"{m}/cli.py": _d(f'''
            """Komut satırı arayüzü."""
            import argparse
            import json
            import sys

            from . import __version__
            from .cekirdek import selamla, istatistik


            def parser() -> argparse.ArgumentParser:
                p = argparse.ArgumentParser(prog="{s}", description="{ad}")
                p.add_argument("--version", action="version", version=f"%(prog)s {{__version__}}")
                alt = p.add_subparsers(dest="komut", required=True)
                a = alt.add_parser("selam", help="selam verir")
                a.add_argument("ad", nargs="?", default="dünya")
                a.add_argument("--dil", default="tr", choices=["tr", "en", "de"])
                b = alt.add_parser("istatistik", help="sayıların istatistiği")
                b.add_argument("sayilar", nargs="+", type=float)
                b.add_argument("--json", action="store_true", help="JSON çıktı")
                return p


            def main(argv=None) -> int:
                ns = parser().parse_args(argv)
                try:
                    if ns.komut == "selam":
                        print(selamla(ns.ad, ns.dil))
                    elif ns.komut == "istatistik":
                        sonuc = istatistik(ns.sayilar)
                        if ns.json:
                            print(json.dumps(sonuc, ensure_ascii=False))
                        else:
                            for k, v in sonuc.items():
                                print(f"{{k:>10}}: {{v:g}}")
                except ValueError as e:
                    print(f"hata: {{e}}", file=sys.stderr)
                    return 1
                return 0
            '''),
        "main.py": f"import sys\n\nfrom {m}.cli import main\n\nif __name__ == \"__main__\":\n    sys.exit(main())\n",
        "tests/test_cli.py": _d(f'''
            import pytest

            from {m}.cekirdek import selamla, istatistik
            from {m}.cli import main


            def test_selam():
                assert selamla("Ay") == "Merhaba, Ay!"
                assert selamla("Moon", "en") == "Hello, Moon!"


            def test_istatistik():
                s = istatistik([3, 1, 2])
                assert s["medyan"] == 2 and s["toplam"] == 6


            def test_bos_liste():
                with pytest.raises(ValueError):
                    istatistik([])


            def test_cli(capsys):
                assert main(["selam", "IOBOR"]) == 0
                assert "IOBOR" in capsys.readouterr().out
            '''),
        "pyproject.toml": _d(f'''
            [project]
            name = "{s}"
            version = "0.1.0"
            description = "{ad}"
            requires-python = ">=3.10"

            [project.scripts]
            {s} = "{m}.cli:main"

            [tool.pytest.ini_options]
            testpaths = ["tests"]
            pythonpath = ["."]
            '''),
        "requirements.txt": "pytest>=8\n",
        ".gitignore": GITIGNORE_PY,
        "README.md": _readme(ad, "Python komut satırı aracı." if dil == "tr" else "Python command-line tool.",
                             "python -m venv .venv\n.venv\\Scripts\\activate   # Linux/Mac: source .venv/bin/activate\npip install -r requirements.txt",
                             "python main.py selam Ahmet\npython main.py istatistik 4 8 15 16 23 42", "python -m pytest -q", dil),
    }


def fastapi(ad, dil):
    return {
        "app/__init__.py": "",
        "app/main.py": _d(f'''
            """{ad}: REST API (FastAPI). Belgeler: http://127.0.0.1:8000/docs"""
            from datetime import datetime, timezone
            from itertools import count

            from fastapi import FastAPI, HTTPException, status
            from fastapi.middleware.cors import CORSMiddleware
            from pydantic import BaseModel, Field

            app = FastAPI(title="{ad}", version="0.1.0")
            app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


            class GorevGiris(BaseModel):
                baslik: str = Field(min_length=1, max_length=200)
                aciklama: str = ""
                bitti: bool = False


            class Gorev(GorevGiris):
                id: int
                olusturma: datetime


            _db: dict[int, Gorev] = {{}}
            _sayac = count(1)


            @app.get("/saglik")
            def saglik():
                return {{"durum": "ok", "zaman": datetime.now(timezone.utc).isoformat()}}


            @app.get("/gorevler", response_model=list[Gorev])
            def listele(bitti: bool | None = None):
                g = list(_db.values())
                return [x for x in g if bitti is None or x.bitti == bitti]


            @app.post("/gorevler", response_model=Gorev, status_code=status.HTTP_201_CREATED)
            def olustur(veri: GorevGiris):
                g = Gorev(id=next(_sayac), olusturma=datetime.now(timezone.utc), **veri.model_dump())
                _db[g.id] = g
                return g


            @app.get("/gorevler/{{gid}}", response_model=Gorev)
            def getir(gid: int):
                if gid not in _db:
                    raise HTTPException(404, "görev bulunamadı")
                return _db[gid]


            @app.put("/gorevler/{{gid}}", response_model=Gorev)
            def guncelle(gid: int, veri: GorevGiris):
                if gid not in _db:
                    raise HTTPException(404, "görev bulunamadı")
                g = _db[gid].model_copy(update=veri.model_dump())
                _db[gid] = g
                return g


            @app.delete("/gorevler/{{gid}}", status_code=status.HTTP_204_NO_CONTENT)
            def sil(gid: int):
                if _db.pop(gid, None) is None:
                    raise HTTPException(404, "görev bulunamadı")
            '''),
        "tests/test_api.py": _d('''
            from fastapi.testclient import TestClient

            from app.main import app

            c = TestClient(app)


            def test_saglik():
                assert c.get("/saglik").json()["durum"] == "ok"


            def test_crud():
                r = c.post("/gorevler", json={"baslik": "Ayı izle"})
                assert r.status_code == 201
                gid = r.json()["id"]
                assert c.get(f"/gorevler/{gid}").json()["baslik"] == "Ayı izle"
                assert c.put(f"/gorevler/{gid}", json={"baslik": "Ayı izle", "bitti": True}).json()["bitti"] is True
                assert c.delete(f"/gorevler/{gid}").status_code == 204
                assert c.get(f"/gorevler/{gid}").status_code == 404


            def test_dogrulama():
                assert c.post("/gorevler", json={"baslik": ""}).status_code == 422
            '''),
        "requirements.txt": "fastapi>=0.110\nuvicorn[standard]>=0.29\nhttpx>=0.27\npytest>=8\n",
        "pytest.ini": "[pytest]\npythonpath = .\n",
        ".gitignore": GITIGNORE_PY,
        "README.md": _readme(ad, "FastAPI ile REST API (görev CRUD, doğrulama, CORS, testler)." if dil == "tr" else
                             "REST API with FastAPI (task CRUD, validation, CORS, tests).",
                             "python -m venv .venv\n.venv\\Scripts\\activate\npip install -r requirements.txt",
                             "uvicorn app.main:app --reload\n# http://127.0.0.1:8000/docs", "python -m pytest -q", dil),
    }


def flask(ad, dil):
    return {
        "app.py": _d(f'''
            """{ad}: Flask web uygulaması + JSON API."""
            from itertools import count

            from flask import Flask, jsonify, render_template, request

            app = Flask(__name__)
            _notlar: dict[int, dict] = {{}}
            _sayac = count(1)


            @app.get("/")
            def ana():
                return render_template("index.html", baslik="{ad}")


            @app.get("/api/notlar")
            def notlar():
                return jsonify(list(_notlar.values()))


            @app.post("/api/notlar")
            def not_ekle():
                veri = request.get_json(silent=True) or {{}}
                metin = str(veri.get("metin", "")).strip()
                if not metin:
                    return jsonify(hata="metin boş olamaz"), 400
                n = {{"id": next(_sayac), "metin": metin[:500], "bitti": False}}
                _notlar[n["id"]] = n
                return jsonify(n), 201


            @app.patch("/api/notlar/<int:nid>")
            def not_degistir(nid):
                if nid not in _notlar:
                    return jsonify(hata="bulunamadı"), 404
                _notlar[nid]["bitti"] = bool((request.get_json(silent=True) or {{}}).get("bitti", True))
                return jsonify(_notlar[nid])


            @app.delete("/api/notlar/<int:nid>")
            def not_sil(nid):
                _notlar.pop(nid, None)
                return "", 204


            if __name__ == "__main__":
                app.run(debug=True)
            '''),
        "templates/index.html": _d('''
            <!doctype html>
            <html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
            <title>{{ baslik }}</title><link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}"></head>
            <body><main class="kap">
              <h1><span class="ay"></span>{{ baslik }}</h1>
              <p class="alt">Notlarını ekle, bitenleri işaretle.</p>
              <form id="form"><input id="metin" placeholder="Yeni not..." autocomplete="off" required><button>Ekle</button></form>
              <ul id="liste"></ul>
              <footer>☾ IOBOR AI ile oluşturuldu</footer>
            </main><script src="{{ url_for('static', filename='app.js') }}"></script></body></html>
            '''),
        "static/style.css": AY_CSS,
        "static/app.js": _d('''
            const liste = document.getElementById("liste"), form = document.getElementById("form"), metin = document.getElementById("metin");
            async function yukle() {
              const notlar = await (await fetch("/api/notlar")).json();
              liste.innerHTML = notlar.length ? "" : '<p class="bos">Henüz not yok.</p>';
              for (const n of notlar) {
                const li = document.createElement("li");
                li.className = n.bitti ? "bitti" : "";
                li.innerHTML = `<span></span><div><button class="sil" data-b>✓</button><button class="sil" data-s>✕</button></div>`;
                li.querySelector("span").textContent = n.metin;
                li.querySelector("[data-b]").onclick = async () => { await fetch(`/api/notlar/${n.id}`, {method: "PATCH", headers: {"Content-Type": "application/json"}, body: JSON.stringify({bitti: !n.bitti})}); yukle(); };
                li.querySelector("[data-s]").onclick = async () => { await fetch(`/api/notlar/${n.id}`, {method: "DELETE"}); yukle(); };
                liste.append(li);
              }
            }
            form.onsubmit = async (e) => {
              e.preventDefault();
              await fetch("/api/notlar", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({metin: metin.value})});
              metin.value = ""; yukle();
            };
            yukle();
            '''),
        "tests/test_app.py": _d('''
            from app import app


            def test_akis():
                c = app.test_client()
                assert c.get("/").status_code == 200
                assert c.post("/api/notlar", json={"metin": ""}).status_code == 400
                n = c.post("/api/notlar", json={"metin": "Ay tutulmasını izle"}).get_json()
                assert c.patch(f"/api/notlar/{n['id']}", json={"bitti": True}).get_json()["bitti"] is True
                assert c.delete(f"/api/notlar/{n['id']}").status_code == 204
            '''),
        "requirements.txt": "flask>=3.0\npytest>=8\n",
        "pytest.ini": "[pytest]\npythonpath = .\n",
        ".gitignore": GITIGNORE_PY,
        "README.md": _readme(ad, "Flask web uygulaması: ay temalı arayüz + JSON API + testler." if dil == "tr" else
                             "Flask web app: moon-themed UI + JSON API + tests.",
                             "python -m venv .venv\n.venv\\Scripts\\activate\npip install -r requirements.txt",
                             "python app.py\n# http://127.0.0.1:5000", "python -m pytest -q", dil),
    }


def _not_arayuzu(baslik, api=True):
    """Express ve Electron için ortak not arayüzü (api=False: localStorage)."""
    js = _d('''
        const liste = document.getElementById("liste"), form = document.getElementById("form"), metin = document.getElementById("metin");
        const depo = {
          async hepsi() { return API ? (await fetch("/api/notlar")).json() : JSON.parse(localStorage.getItem("notlar") || "[]"); },
          async ekle(m) { if (API) return fetch("/api/notlar", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({metin: m})});
                          const n = await this.hepsi(); n.push({id: Date.now(), metin: m, bitti: false}); localStorage.setItem("notlar", JSON.stringify(n)); },
          async sil(id) { if (API) return fetch(`/api/notlar/${id}`, {method: "DELETE"});
                          localStorage.setItem("notlar", JSON.stringify((await this.hepsi()).filter(x => x.id !== id))); },
        };
        async function ciz() {
          const notlar = await depo.hepsi();
          liste.innerHTML = notlar.length ? "" : '<p class="bos">Henüz not yok.</p>';
          for (const n of notlar) {
            const li = document.createElement("li");
            li.innerHTML = '<span></span><button class="sil">✕</button>';
            li.querySelector("span").textContent = n.metin;
            li.querySelector("button").onclick = async () => { await depo.sil(n.id); ciz(); };
            liste.append(li);
          }
        }
        form.onsubmit = async (e) => { e.preventDefault(); if (!metin.value.trim()) return; await depo.ekle(metin.value.trim()); metin.value = ""; ciz(); };
        ciz();
        ''')
    html = _d(f'''
        <!doctype html>
        <html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
        <meta http-equiv="Content-Security-Policy" content="default-src 'self'; style-src 'self' 'unsafe-inline'">
        <title>{baslik}</title><link rel="stylesheet" href="style.css"></head>
        <body><main class="kap">
          <h1><span class="ay"></span>{baslik}</h1>
          <p class="alt" id="alt">Notlarını ekle ve yönet.</p>
          <form id="form"><input id="metin" placeholder="Yeni not..." autocomplete="off"><button>Ekle</button></form>
          <ul id="liste"></ul>
          <footer>☾ IOBOR AI ile oluşturuldu</footer>
        </main><script src="ayar.js"></script><script src="app.js"></script></body></html>
        ''')
    return html, js, f"const API = {'true' if api else 'false'};\n"


def express(ad, dil):
    s = _slug(ad)
    html, js, ayar = _not_arayuzu(ad, api=True)
    return {
        "package.json": json.dumps({"name": s, "version": "0.1.0", "private": True, "type": "commonjs",
                                    "scripts": {"start": "node server.js", "dev": "node --watch server.js", "test": "node --test"},
                                    "dependencies": {"express": "^4.19.2"}}, indent=2, ensure_ascii=False) + "\n",
        "server.js": _d(f'''
            // {ad}: Express sunucusu + JSON API + statik arayüz
            const express = require("express");
            const path = require("path");

            function uygulama() {{
              const app = express();
              app.use(express.json());
              app.use(express.static(path.join(__dirname, "public")));
              const notlar = new Map();
              let sayac = 1;
              app.get("/api/notlar", (req, res) => res.json([...notlar.values()]));
              app.post("/api/notlar", (req, res) => {{
                const metin = String(req.body?.metin ?? "").trim();
                if (!metin) return res.status(400).json({{hata: "metin boş olamaz"}});
                const n = {{id: sayac++, metin: metin.slice(0, 500), bitti: false}};
                notlar.set(n.id, n);
                res.status(201).json(n);
              }});
              app.delete("/api/notlar/:id", (req, res) => {{ notlar.delete(Number(req.params.id)); res.status(204).end(); }});
              app.get("/saglik", (req, res) => res.json({{durum: "ok"}}));
              return app;
            }}

            if (require.main === module) {{
              const port = process.env.PORT || 3000;
              uygulama().listen(port, () => console.log(`☾ http://localhost:${{port}}`));
            }}
            module.exports = {{uygulama}};
            '''),
        "test/api.test.js": _d('''
            const test = require("node:test");
            const assert = require("node:assert");
            const {uygulama} = require("../server");

            test("not ekle ve listele", async () => {
              const srv = uygulama().listen(0);
              const url = `http://127.0.0.1:${srv.address().port}`;
              try {
                const r = await fetch(`${url}/api/notlar`, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({metin: "ay"})});
                assert.strictEqual(r.status, 201);
                const liste = await (await fetch(`${url}/api/notlar`)).json();
                assert.strictEqual(liste.length, 1);
              } finally { srv.close(); }
            });
            '''),
        "public/index.html": html,
        "public/style.css": AY_CSS,
        "public/ayar.js": ayar,
        "public/app.js": js,
        ".gitignore": GITIGNORE_NODE,
        "README.md": _readme(ad, "Node.js + Express sunucusu, JSON API ve ay temalı arayüz." if dil == "tr" else
                             "Node.js + Express server with JSON API and a moon-themed UI.",
                             "npm install", "npm run dev\n# http://localhost:3000", "npm test", dil),
    }


def react_vite(ad, dil):
    s = _slug(ad)
    return {
        "package.json": json.dumps({"name": s, "private": True, "version": "0.1.0", "type": "module",
                                    "scripts": {"dev": "vite", "build": "vite build", "preview": "vite preview"},
                                    "dependencies": {"react": "^18.3.1", "react-dom": "^18.3.1"},
                                    "devDependencies": {"@vitejs/plugin-react": "^4.3.1", "vite": "^5.4.0"}},
                                   indent=2, ensure_ascii=False) + "\n",
        "vite.config.js": 'import { defineConfig } from "vite";\nimport react from "@vitejs/plugin-react";\n\n// base "./": derlenen dosyalar alt klasörde veya Electron içinde de çalışır\nexport default defineConfig({ base: "./", plugins: [react()] });\n',
        "index.html": _d(f'''
            <!doctype html>
            <html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
            <title>{ad}</title></head><body><div id="root"></div><script type="module" src="/src/main.jsx"></script></body></html>
            '''),
        "src/main.jsx": _d('''
            import React from "react";
            import { createRoot } from "react-dom/client";
            import App from "./App.jsx";
            import "./App.css";

            createRoot(document.getElementById("root")).render(<React.StrictMode><App /></React.StrictMode>);
            '''),
        "src/App.jsx": _d(f'''
            import {{ useEffect, useMemo, useState }} from "react";

            const ANAHTAR = "{s}-gorevler";

            export default function App() {{
              const [gorevler, setGorevler] = useState(() => JSON.parse(localStorage.getItem(ANAHTAR) || "[]"));
              const [metin, setMetin] = useState("");
              const [filtre, setFiltre] = useState("hepsi");

              useEffect(() => localStorage.setItem(ANAHTAR, JSON.stringify(gorevler)), [gorevler]);

              const gorunen = useMemo(() => gorevler.filter(g =>
                filtre === "hepsi" || (filtre === "bitti" ? g.bitti : !g.bitti)), [gorevler, filtre]);

              function ekle(e) {{
                e.preventDefault();
                if (!metin.trim()) return;
                setGorevler([...gorevler, {{ id: crypto.randomUUID(), metin: metin.trim(), bitti: false }}]);
                setMetin("");
              }}
              const degistir = id => setGorevler(gorevler.map(g => g.id === id ? {{ ...g, bitti: !g.bitti }} : g));
              const sil = id => setGorevler(gorevler.filter(g => g.id !== id));

              return (
                <main className="kap">
                  <h1><span className="ay" />{ad}</h1>
                  <p className="alt">{{gorevler.filter(g => !g.bitti).length}} açık görev</p>
                  <form onSubmit={{ekle}}>
                    <input value={{metin}} onChange={{e => setMetin(e.target.value)}} placeholder="Yeni görev..." />
                    <button>Ekle</button>
                  </form>
                  <div className="filtre">
                    {{["hepsi", "acik", "bitti"].map(f =>
                      <button key={{f}} className={{f === filtre ? "on" : "sil"}} onClick={{() => setFiltre(f)}}>{{f}}</button>)}}
                  </div>
                  <ul>
                    {{gorunen.length === 0 && <p className="bos">Görev yok.</p>}}
                    {{gorunen.map(g => (
                      <li key={{g.id}} className={{g.bitti ? "bitti" : ""}}>
                        <span onClick={{() => degistir(g.id)}}>{{g.metin}}</span>
                        <button className="sil" onClick={{() => sil(g.id)}}>✕</button>
                      </li>
                    ))}}
                  </ul>
                  <footer>☾ IOBOR AI ile oluşturuldu</footer>
                </main>
              );
            }}
            '''),
        "src/App.css": AY_CSS + ".filtre{display:flex;gap:8px;margin-bottom:14px}.filtre .on{background:var(--mavi)}\nli span{cursor:pointer}\n",
        ".gitignore": GITIGNORE_NODE,
        "README.md": _readme(ad, "React + Vite tek sayfa uygulaması (görev listesi, filtre, localStorage)." if dil == "tr" else
                             "React + Vite single-page app (task list, filters, localStorage).",
                             "npm install", "npm run dev\n# üretim: npm run build", "", dil),
    }


def html_oyun(ad, dil):
    return {
        "index.html": _d('''
            <!doctype html>
            <html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,user-scalable=no">
            <title>%%AD%%</title>
            <style>
            html,body{margin:0;height:100%;background:#03060d;overflow:hidden;font-family:system-ui,sans-serif;color:#eaf2ff;touch-action:none}
            canvas{display:block;margin:auto}
            #ust{position:fixed;top:10px;left:0;right:0;display:flex;justify-content:space-between;padding:0 18px;font-weight:700;pointer-events:none;text-shadow:0 0 8px #2f7af0}
            #perde{position:fixed;inset:0;display:grid;place-items:center;text-align:center;background:rgba(3,6,13,.72)}
            #perde h1{font-size:clamp(2rem,6vw,3.6rem);margin:0 0 10px}#perde p{color:#9fb2d4;margin:6px 0}
            button{margin-top:16px;padding:14px 28px;border:0;border-radius:999px;background:#2f7af0;color:#fff;font-size:1.1rem;font-weight:700;cursor:pointer}
            </style></head><body>
            <div id="ust"><span id="skor">Skor 0</span><span id="seviye">Seviye 1</span><span id="can">❤❤❤</span></div>
            <canvas id="c"></canvas>
            <div id="perde"><div><h1>☾ %%AD%%</h1><p>Ay'ı meteorlardan koru!</p><p>← → / A D: hareket · Boşluk: ateş · P: duraklat · Dokunmatik: sürükle</p>
            <p id="rekor"></p><button id="basla">Başla</button></div></div>
            <script>
            "use strict";
            const c = document.getElementById("c"), x = c.getContext("2d");
            const $ = id => document.getElementById(id);
            let W, H, yildiz = [], oyun = null, tus = {}, son = 0, sesB = null;
            const REKOR = "ay-savunmasi-rekor";
            function boyut() { W = c.width = innerWidth; H = c.height = innerHeight;
              yildiz = Array.from({length: 140}, () => ({x: Math.random() * W, y: Math.random() * H, r: Math.random() * 1.6 + .2, h: Math.random() * .6 + .2})); }
            addEventListener("resize", boyut); boyut();
            function ses(f, s = .08) { try { sesB = sesB || new AudioContext(); const o = sesB.createOscillator(), g = sesB.createGain();
              o.frequency.value = f; o.type = "square"; g.gain.value = .04; o.connect(g).connect(sesB.destination); o.start();
              g.gain.exponentialRampToValueAtTime(.0001, sesB.currentTime + s); o.stop(sesB.currentTime + s); } catch (e) {} }
            function yeni() { return {skor: 0, can: 3, seviye: 1, gemi: {x: W / 2, y: H - 70, hiz: 7}, mermi: [], meteor: [], parca: [], sayac: 0, bekleme: 0, durdu: false, bitti: false}; }
            function basla() { oyun = yeni(); $("perde").style.display = "none"; ses(660, .15); }
            $("basla").onclick = basla;
            $("rekor").textContent = "Rekor: " + (localStorage.getItem(REKOR) || 0);
            addEventListener("keydown", e => { tus[e.code] = true; if (e.code === "KeyP" && oyun && !oyun.bitti) oyun.durdu = !oyun.durdu;
              if (e.code === "Enter" && (!oyun || oyun.bitti)) basla(); if (e.code === "Space") e.preventDefault(); });
            addEventListener("keyup", e => tus[e.code] = false);
            c.addEventListener("pointermove", e => { if (oyun && e.buttons) oyun.gemi.x = e.clientX; });
            c.addEventListener("pointerdown", e => { if (oyun) { oyun.gemi.x = e.clientX; ates(); } });
            function ates() { if (!oyun || oyun.bekleme > 0) return; oyun.mermi.push({x: oyun.gemi.x, y: oyun.gemi.y - 24}); oyun.bekleme = 12; ses(880, .05); }
            function patla(px, py, n, renk) { for (let i = 0; i < n; i++) oyun.parca.push({x: px, y: py, vx: (Math.random() - .5) * 6, vy: (Math.random() - .5) * 6, o: 1, renk}); }
            function guncelle() {
              const o = oyun; if (!o || o.durdu || o.bitti) return;
              const g = o.gemi;
              if (tus.ArrowLeft || tus.KeyA) g.x -= g.hiz; if (tus.ArrowRight || tus.KeyD) g.x += g.hiz;
              if (tus.Space) ates(); g.x = Math.max(24, Math.min(W - 24, g.x)); o.bekleme--;
              if (++o.sayac % Math.max(14, 50 - o.seviye * 5) === 0) {
                const r = 14 + Math.random() * 22; o.meteor.push({x: r + Math.random() * (W - 2 * r), y: -r, r, vy: 1.4 + Math.random() * (1 + o.seviye * .45), a: 0, va: (Math.random() - .5) * .08}); }
              o.mermi.forEach(m => m.y -= 10); o.mermi = o.mermi.filter(m => m.y > -10);
              for (const m of o.meteor) { m.y += m.vy; m.a += m.va; }
              for (const m of o.meteor) for (const b of o.mermi) if (!m.vurul && Math.hypot(m.x - b.x, m.y - b.y) < m.r) {
                m.vurul = b.vurul = true; o.skor += Math.round(40 - m.r); patla(m.x, m.y, 18, "#9cc9ff"); ses(220, .1); }
              for (const m of o.meteor) if (!m.vurul && (m.y - m.r > H - 20 || Math.hypot(m.x - g.x, m.y - g.y) < m.r + 16)) {
                m.vurul = true; o.can--; patla(m.x, Math.min(m.y, H - 30), 26, "#ff6b6b"); ses(110, .3);
                if (o.can <= 0) { o.bitti = true; const r = Math.max(o.skor, +(localStorage.getItem(REKOR) || 0)); localStorage.setItem(REKOR, r);
                  $("perde").style.display = "grid"; $("perde").querySelector("h1").textContent = "Oyun bitti · " + o.skor;
                  $("rekor").textContent = "Rekor: " + r; $("basla").textContent = "Tekrar oyna"; } }
              o.meteor = o.meteor.filter(m => !m.vurul && m.y - m.r < H); o.mermi = o.mermi.filter(b => !b.vurul);
              o.parca.forEach(p => { p.x += p.vx; p.y += p.vy; p.o -= .025; }); o.parca = o.parca.filter(p => p.o > 0);
              o.seviye = 1 + Math.floor(o.skor / 400);
              $("skor").textContent = "Skor " + o.skor; $("seviye").textContent = "Seviye " + o.seviye; $("can").textContent = "❤".repeat(Math.max(0, o.can));
            }
            function ciz(t) {
              x.fillStyle = "#03060d"; x.fillRect(0, 0, W, H);
              const grd = x.createRadialGradient(W * .8, 0, 10, W * .8, 0, H); grd.addColorStop(0, "rgba(47,122,240,.25)"); grd.addColorStop(1, "transparent");
              x.fillStyle = grd; x.fillRect(0, 0, W, H);
              for (const s of yildiz) { x.globalAlpha = s.h + Math.sin(t / 700 + s.x) * .2; x.fillStyle = "#fff"; x.fillRect(s.x, s.y, s.r, s.r); } x.globalAlpha = 1;
              const hale = x.createRadialGradient(W * .82, 110, 40, W * .82, 110, 120); hale.addColorStop(0, "rgba(156,201,255,.22)"); hale.addColorStop(1, "transparent");
              x.fillStyle = hale; x.fillRect(W * .82 - 120, -10, 240, 240);
              x.save(); x.beginPath(); x.rect(0, 0, W, H); x.arc(W * .82 + 22, 98, 48, 0, 7); x.clip("evenodd");
              x.fillStyle = "#eef4ff"; x.beginPath(); x.arc(W * .82, 110, 52, 0, 7); x.fill(); x.restore();
              const o = oyun; if (!o) return;
              for (const m of o.meteor) { x.save(); x.translate(m.x, m.y); x.rotate(m.a); x.fillStyle = "#5b6b86"; x.strokeStyle = "#9fb2d4"; x.beginPath();
                for (let i = 0; i < 9; i++) { const a = i / 9 * 6.283, r = m.r * (.8 + (i % 3) * .1); x.lineTo(Math.cos(a) * r, Math.sin(a) * r); } x.closePath(); x.fill(); x.stroke(); x.restore(); }
              x.fillStyle = "#9cc9ff"; for (const b of o.mermi) x.fillRect(b.x - 2, b.y - 10, 4, 14);
              for (const p of o.parca) { x.globalAlpha = p.o; x.fillStyle = p.renk; x.fillRect(p.x, p.y, 3, 3); } x.globalAlpha = 1;
              const g = o.gemi; x.save(); x.translate(g.x, g.y); x.fillStyle = "#2f7af0"; x.shadowColor = "#2f7af0"; x.shadowBlur = 18;
              x.beginPath(); x.moveTo(0, -24); x.lineTo(18, 16); x.lineTo(0, 8); x.lineTo(-18, 16); x.closePath(); x.fill(); x.restore();
              if (o.durdu) { x.fillStyle = "#eaf2ff"; x.font = "bold 40px system-ui"; x.textAlign = "center"; x.fillText("Duraklatıldı", W / 2, H / 2); }
            }
            function dongu(t) { if (t - son > 1000 / 60 - 2) { guncelle(); son = t; } ciz(t); requestAnimationFrame(dongu); }
            requestAnimationFrame(dongu);
            window.__oyun = () => oyun;
            </script></body></html>
            ''').replace("%%AD%%", ad),
        "README.md": _readme(ad, "Tarayıcıda çalışan, kurulum gerektirmeyen ay temalı uzay oyunu (canvas, ses, rekor, dokunmatik)." if dil == "tr"
                             else "Zero-install moon-themed space game in the browser (canvas, sound, high score, touch).",
                             "# kurulum gerekmez", "index.html dosyasını tarayıcıda aç", "", dil),
    }


def pygame_oyun(ad, dil):
    return {
        "main.py": _d(f'''
            """{ad}: pygame ile ay temalı kaçış oyunu. Çalıştır: python main.py   (otomatik test: python main.py --test)"""
            import math
            import random
            import sys

            import pygame

            W, H, FPS = 900, 600, 60
            GECE, MAVI, ACIK, BEYAZ, GRI = (3, 6, 13), (47, 122, 240), (156, 201, 255), (238, 244, 255), (91, 107, 134)


            class Oyun:
                def __init__(self):
                    self.yildiz = [(random.randrange(W), random.randrange(H), random.random()) for _ in range(120)]
                    self.sifirla()

                def sifirla(self):
                    self.x, self.skor, self.can, self.meteor, self.zaman, self.bitti = W / 2, 0, 3, [], 0, False

                def guncelle(self, tuslar):
                    if self.bitti:
                        return
                    self.zaman += 1
                    hiz = 7
                    if tuslar[pygame.K_LEFT] or tuslar[pygame.K_a]:
                        self.x -= hiz
                    if tuslar[pygame.K_RIGHT] or tuslar[pygame.K_d]:
                        self.x += hiz
                    self.x = max(20, min(W - 20, self.x))
                    if self.zaman % max(10, 40 - self.skor // 300) == 0:
                        r = random.randint(12, 32)
                        self.meteor.append([random.randint(r, W - r), -r, r, random.uniform(2, 4 + self.skor / 800)])
                    for m in self.meteor:
                        m[1] += m[3]
                    for m in self.meteor[:]:
                        if math.hypot(m[0] - self.x, m[1] - (H - 50)) < m[2] + 16:
                            self.meteor.remove(m)
                            self.can -= 1
                            if self.can <= 0:
                                self.bitti = True
                        elif m[1] - m[2] > H:
                            self.meteor.remove(m)
                            self.skor += 10

                def ciz(self, ekran, font):
                    ekran.fill(GECE)
                    for x, y, p in self.yildiz:
                        ekran.fill((int(180 + 75 * p),) * 3, (x, y, 2 if p > .7 else 1, 2 if p > .7 else 1))
                    pygame.draw.circle(ekran, BEYAZ, (W - 140, 110), 52)
                    pygame.draw.circle(ekran, GECE, (W - 118, 98), 48)
                    for x, y, r, _ in self.meteor:
                        pygame.draw.circle(ekran, GRI, (int(x), int(y)), r)
                        pygame.draw.circle(ekran, ACIK, (int(x), int(y)), r, 1)
                    gx, gy = self.x, H - 50
                    pygame.draw.polygon(ekran, MAVI, [(gx, gy - 22), (gx + 18, gy + 16), (gx, gy + 8), (gx - 18, gy + 16)])
                    ekran.blit(font.render(f"Skor {{self.skor}}   {{'❤' * self.can}}", True, BEYAZ), (16, 12))
                    if self.bitti:
                        t = font.render(f"Oyun bitti! Skor {{self.skor}}  ·  Yeniden: R", True, BEYAZ)
                        ekran.blit(t, t.get_rect(center=(W / 2, H / 2)))


            def main(test_kare=0):
                pygame.init()
                ekran = pygame.display.set_mode((W, H))
                pygame.display.set_caption("☾ {ad}")
                saat = pygame.time.Clock()
                font = pygame.font.SysFont("segoeui,dejavusans,arial", 26, bold=True)
                oyun = Oyun()
                kare = 0
                while True:
                    for e in pygame.event.get():
                        if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                            pygame.quit()
                            return 0
                        if e.type == pygame.KEYDOWN and e.key == pygame.K_r and oyun.bitti:
                            oyun.sifirla()
                    oyun.guncelle(pygame.key.get_pressed())
                    oyun.ciz(ekran, font)
                    pygame.display.flip()
                    saat.tick(FPS if not test_kare else 0)
                    kare += 1
                    if test_kare and kare >= test_kare:
                        pygame.quit()
                        print(f"test tamam: {{kare}} kare, skor {{oyun.skor}}")
                        return 0


            if __name__ == "__main__":
                sys.exit(main(300 if "--test" in sys.argv else 0))
            '''),
        "requirements.txt": "pygame>=2.5\n",
        ".gitignore": GITIGNORE_PY,
        "README.md": _readme(ad, "pygame ile ay temalı 2D oyun." if dil == "tr" else "Moon-themed 2D game with pygame.",
                             "pip install -r requirements.txt", "python main.py", "python main.py --test", dil),
    }


def electron(ad, dil):
    s = _slug(ad)
    html, js, _ = _not_arayuzu(ad, api=False)
    html = html.replace('<script src="ayar.js"></script>', "")
    return {
        "package.json": json.dumps({"name": s, "version": "0.1.0", "main": "main.js", "private": True,
                                    "scripts": {"start": "electron ."}, "devDependencies": {"electron": "^31.0.0"}},
                                   indent=2, ensure_ascii=False) + "\n",
        "main.js": _d(f'''
            // {ad}: Electron ana süreç
            const {{ app, BrowserWindow, ipcMain }} = require("electron");
            const path = require("path");

            function pencere() {{
              const w = new BrowserWindow({{
                width: 900, height: 680, backgroundColor: "#03060d", title: "☾ {ad}",
                webPreferences: {{ preload: path.join(__dirname, "preload.js"), contextIsolation: true, nodeIntegration: false, sandbox: true }},
              }});
              w.setMenuBarVisibility(false);
              w.loadFile("index.html");
            }}

            ipcMain.handle("surum", () => ({{ electron: process.versions.electron, node: process.versions.node }}));
            app.whenReady().then(() => {{
              pencere();
              app.on("activate", () => {{ if (BrowserWindow.getAllWindows().length === 0) pencere(); }});
            }});
            app.on("window-all-closed", () => {{ if (process.platform !== "darwin") app.quit(); }});
            '''),
        "preload.js": _d('''
            // Güvenli köprü: arayüz yalnızca burada açılan işlevlere erişir
            const { contextBridge, ipcRenderer } = require("electron");
            contextBridge.exposeInMainWorld("iobor", { surum: () => ipcRenderer.invoke("surum") });
            '''),
        "index.html": html,
        "style.css": AY_CSS,
        "app.js": "const API = false;\n" + js + _d('''
            if (window.iobor) window.iobor.surum().then(v => {
              document.getElementById("alt").textContent = `Electron ${v.electron} · Node ${v.node}`;
            });
            '''),
        ".gitignore": GITIGNORE_NODE,
        "README.md": _readme(ad, "Electron masaüstü uygulaması (güvenli preload köprüsü, ay teması)." if dil == "tr" else
                             "Electron desktop app (secure preload bridge, moon theme).",
                             "npm install", "npm start", "", dil),
    }


def chrome_eklenti(ad, dil):
    return {
        "manifest.json": json.dumps({
            "manifest_version": 3, "name": ad, "version": "0.1.0", "description": f"☾ {ad}",
            "action": {"default_popup": "popup.html", "default_title": ad},
            "background": {"service_worker": "background.js"},
            "permissions": ["storage", "contextMenus"],
        }, indent=2, ensure_ascii=False) + "\n",
        "background.js": _d('''
            // Sağ tık menüsü: seçili metni not olarak kaydeder
            chrome.runtime.onInstalled.addListener(() => {
              chrome.contextMenus.create({ id: "notal", title: "☾ Seçimi not olarak kaydet", contexts: ["selection"] });
            });
            chrome.contextMenus.onClicked.addListener(async (bilgi, sekme) => {
              if (bilgi.menuItemId !== "notal" || !bilgi.selectionText) return;
              const { notlar = [] } = await chrome.storage.local.get("notlar");
              notlar.unshift({ id: Date.now(), metin: bilgi.selectionText.slice(0, 1000), url: sekme?.url || "" });
              await chrome.storage.local.set({ notlar });
            });
            '''),
        "popup.html": _d(f'''
            <!doctype html>
            <html lang="tr"><head><meta charset="utf-8"><link rel="stylesheet" href="popup.css"></head>
            <body><h1><span class="ay"></span>{ad}</h1>
            <form id="form"><input id="metin" placeholder="Yeni not..." autocomplete="off"><button>Ekle</button></form>
            <ul id="liste"></ul><script src="popup.js"></script></body></html>
            '''),
        "popup.css": AY_CSS + "body{width:360px;padding:16px;min-height:auto}h1{font-size:1.25rem;margin-bottom:14px}li a{color:var(--acik);font-size:.8rem}\n",
        "popup.js": _d('''
            const liste = document.getElementById("liste"), form = document.getElementById("form"), metin = document.getElementById("metin");
            async function ciz() {
              const { notlar = [] } = await chrome.storage.local.get("notlar");
              liste.innerHTML = notlar.length ? "" : '<p class="bos">Henüz not yok.</p>';
              for (const n of notlar) {
                const li = document.createElement("li");
                li.innerHTML = '<span></span><button class="sil">✕</button>';
                li.querySelector("span").textContent = n.metin;
                li.querySelector("button").onclick = async () => {
                  await chrome.storage.local.set({ notlar: notlar.filter(x => x.id !== n.id) }); ciz(); };
                liste.append(li);
              }
            }
            form.onsubmit = async e => {
              e.preventDefault(); if (!metin.value.trim()) return;
              const { notlar = [] } = await chrome.storage.local.get("notlar");
              notlar.unshift({ id: Date.now(), metin: metin.value.trim() });
              await chrome.storage.local.set({ notlar }); metin.value = ""; ciz();
            };
            ciz();
            '''),
        "README.md": _readme(ad, "Chrome/Edge/Vegora tarayıcı eklentisi (Manifest V3): popup notları + sağ tık ile seçimi kaydetme." if dil == "tr"
                             else "Chrome/Edge browser extension (Manifest V3): popup notes + save selection from context menu.",
                             "# kurulum gerekmez",
                             "chrome://extensions > Geliştirici modu > Paketlenmemiş öğe yükle > bu klasörü seç" if dil == "tr"
                             else "chrome://extensions > Developer mode > Load unpacked > select this folder", "", dil),
    }


def tkinter_uyg(ad, dil):
    return {
        "app.py": _d(f'''
            """{ad}: tkinter masaüstü not uygulaması (ek paket gerektirmez). Notlar notlar.json dosyasında saklanır."""
            import json
            import os
            import tkinter as tk
            from tkinter import messagebox

            DOSYA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "notlar.json")
            GECE, YUZEY, KENAR, MAVI, METIN, SOLUK = "#070b14", "#0f1a2e", "#1e2d4a", "#2f7af0", "#eaf2ff", "#9fb2d4"


            def yukle():
                try:
                    with open(DOSYA, encoding="utf-8") as f:
                        return json.load(f)
                except (OSError, ValueError):
                    return []


            def kaydet(notlar):
                with open(DOSYA, "w", encoding="utf-8") as f:
                    json.dump(notlar, f, ensure_ascii=False, indent=1)


            class Uygulama(tk.Tk):
                def __init__(self):
                    super().__init__()
                    self.title("☾ {ad}")
                    self.geometry("560x520")
                    self.configure(bg=GECE)
                    self.notlar = yukle()
                    tk.Label(self, text="☾ {ad}", bg=GECE, fg=METIN, font=("Segoe UI", 20, "bold")).pack(pady=(18, 4))
                    self.ara = tk.StringVar()
                    self.ara.trace_add("write", lambda *_: self.ciz())
                    ust = tk.Frame(self, bg=GECE)
                    ust.pack(fill="x", padx=18, pady=8)
                    self.giris = tk.Entry(ust, bg=YUZEY, fg=METIN, insertbackground=METIN, relief="flat", font=("Segoe UI", 12))
                    self.giris.pack(side="left", fill="x", expand=True, ipady=8)
                    self.giris.bind("<Return>", lambda e: self.ekle())
                    tk.Button(ust, text="Ekle", command=self.ekle, bg=MAVI, fg="white", relief="flat", padx=16,
                              activebackground=MAVI, font=("Segoe UI", 11, "bold")).pack(side="left", padx=(8, 0), ipady=4)
                    tk.Entry(self, textvariable=self.ara, bg=GECE, fg=SOLUK, insertbackground=METIN, relief="flat",
                             highlightthickness=1, highlightbackground=KENAR, font=("Segoe UI", 10)).pack(fill="x", padx=18, ipady=5)
                    self.liste = tk.Listbox(self, bg=YUZEY, fg=METIN, selectbackground=MAVI, relief="flat", highlightthickness=0,
                                            font=("Segoe UI", 12), activestyle="none")
                    self.liste.pack(fill="both", expand=True, padx=18, pady=10)
                    self.liste.bind("<Delete>", lambda e: self.sil())
                    tk.Button(self, text="Seçileni sil", command=self.sil, bg=GECE, fg=SOLUK, relief="flat").pack(pady=(0, 12))
                    self.giris.focus()
                    self.ciz()

                def gorunen(self):
                    q = self.ara.get().lower().strip()
                    return [n for n in self.notlar if q in n.lower()]

                def ciz(self):
                    self.liste.delete(0, "end")
                    for n in self.gorunen():
                        self.liste.insert("end", "  " + n)

                def ekle(self):
                    m = self.giris.get().strip()
                    if not m:
                        return
                    self.notlar.insert(0, m)
                    kaydet(self.notlar)
                    self.giris.delete(0, "end")
                    self.ciz()

                def sil(self):
                    sec = self.liste.curselection()
                    if not sec or not messagebox.askyesno("Sil", "Seçili not silinsin mi?"):
                        return
                    self.notlar.remove(self.gorunen()[sec[0]])
                    kaydet(self.notlar)
                    self.ciz()


            if __name__ == "__main__":
                Uygulama().mainloop()
            '''),
        ".gitignore": GITIGNORE_PY + "notlar.json\n",
        "README.md": _readme(ad, "tkinter ile ay temalı masaüstü not uygulaması (arama, silme, kalıcı kayıt)." if dil == "tr" else
                             "Moon-themed tkinter desktop notes app (search, delete, persistent storage).",
                             "# ek paket gerekmez (Python ile gelir)", "python app.py", "", dil),
    }


SABLONLAR = {
    "python-cli": ("Python komut satırı aracı", python_cli, "python main.py --help", ["cli", "python", "komut", "terminal"]),
    "fastapi": ("FastAPI REST API (CRUD, doğrulama, testler)", fastapi, "uvicorn app.main:app --reload", ["api", "rest", "backend", "fast-api"]),
    "flask": ("Flask web uygulaması + JSON API", flask, "python app.py", ["web-uygulama", "flask-app", "python-web"]),
    "express": ("Node.js Express sunucusu + arayüz", express, "npm install && npm run dev", ["node", "nodejs", "express-js", "sunucu"]),
    "react": ("React + Vite tek sayfa uygulaması", react_vite, "npm install && npm run dev", ["react-vite", "vite", "spa", "frontend"]),
    "html-oyun": ("Tarayıcı oyunu (canvas, kurulumsuz)", html_oyun, "index.html dosyasını tarayıcıda aç", ["oyun", "canvas", "js-oyun", "web-oyun", "game"]),
    "pygame": ("pygame 2D oyun", pygame_oyun, "python main.py", ["python-oyun", "pygame-oyun"]),
    "electron": ("Electron masaüstü uygulaması", electron, "npm install && npm start", ["masaustu", "desktop", "electron-app"]),
    "chrome-eklenti": ("Tarayıcı eklentisi (Manifest V3)", chrome_eklenti, "chrome://extensions > Paketlenmemiş öğe yükle",
                       ["eklenti", "extension", "chrome", "tarayici-eklentisi", "browser-extension"]),
    "tkinter": ("tkinter masaüstü uygulaması (kurulumsuz)", tkinter_uyg, "python app.py", ["gui", "tk", "masaustu-python", "python-gui"]),
}


def listele():
    return [(k, v[0], v[2]) for k, v in SABLONLAR.items()]


def tur_coz(s):
    t = _slug(s or "")
    if t in SABLONLAR:
        return t
    for k, v in SABLONLAR.items():
        if t in v[3]:
            return k
    for k, v in SABLONLAR.items():
        if t and (k.startswith(t) or any(a.startswith(t) for a in v[3])):
            return k
    return None


def dosyalar(tur, ad, dil="tr"):
    k = tur_coz(tur)
    if not k:
        raise ValueError(f"bilinmeyen proje türü: {tur}. Seçenekler: {', '.join(SABLONLAR)}")
    return k, SABLONLAR[k][1](ad or "Proje", dil)


def olustur(tur, hedef, ad=None, dil="tr", yaz=None):
    """Proje dosyalarını hedef klasöre yazar. Var olan dosyaların üzerine YAZMAZ.
    yaz: (tam_yol, içerik) -> None; verilmezse doğrudan yazılır. -> (kod, yazılan[], atlanan[])"""
    ad = ad or os.path.basename(os.path.normpath(hedef)).replace("-", " ").replace("_", " ").title() or "Proje"
    kod, ds = dosyalar(tur, ad, dil)
    yazilan, atlanan = [], []
    for rel, icerik in ds.items():
        tam = os.path.join(hedef, *rel.split("/"))
        if os.path.exists(tam):
            atlanan.append(tam)
            continue
        if yaz:
            yaz(tam, icerik)
        else:
            os.makedirs(os.path.dirname(tam), exist_ok=True)
            with open(tam, "w", encoding="utf-8", newline="\n") as f:
                f.write(icerik)
        yazilan.append(tam)
    return kod, yazilan, atlanan
