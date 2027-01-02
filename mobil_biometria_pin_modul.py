# -*- coding: utf-8 -*-
import json, os, sqlite3
import streamlit as st
import streamlit.components.v1 as components

MAIN_DB = "cl_aquapipe.db"

def _aktiv_ceg_kod_leker() -> str:
    if os.path.exists("rendszer_kapcsolat.json"):
        try:
            with open("rendszer_kapcsolat.json", "r", encoding="utf-8") as f:
                k = str(json.load(f).get("ceg_kod", "")).strip().upper()
                if k:
                    return k
        except Exception:
            pass
    return str(st.session_state.get("aktiv_ceg_kod", "CLAQUAPIPE-01")).strip().upper()

def flotta_szinkron_felhobe(ceg_kod: str = ""):
    ck = (ceg_kod or _aktiv_ceg_kod_leker()).strip().upper()
    if not os.path.exists(MAIN_DB):
        return
    try:
        conn = sqlite3.connect(MAIN_DB, timeout=15.0)
        rows = conn.execute(
            "SELECT auto_kod, megnevezes, rendszam, sofor_nev, pin_kod FROM szervizautok WHERE aktiv = 1 AND ceg_kod = ? ORDER BY id ASC",
            (ck,),
        ).fetchall()
        conn.close()
        lista = [
            {
                "auto_kod": r[0],
                "megnevezes": r[1],
                "rendszam": r[2] or "",
                "sofor": r[3] or "",
                "pin_kod": str(r[4] or "").strip(),
            }
            for r in rows
        ]
        import kozos_motor as _km
        sb = _km.get_sb()
        if sb is not None:
            nyers = json.dumps(lista, ensure_ascii=False, indent=2).encode("utf-8")
            sb.storage.from_(_km.BUCKET_NEV).upload(
                f"flotta_autok_{ck}.json", nyers, {"upsert": "true", "content-type": "application/json"}
            )
    except Exception:
        pass

def _flotta_leker_friss(ceg_kod: str) -> list:
    ck = ceg_kod.strip().upper()
    try:
        import kozos_motor as _km
        sb = _km.get_sb()
        if sb is not None:
            nyers = sb.storage.from_(_km.BUCKET_NEV).download(f"flotta_autok_{ck}.json")
            lista = json.loads(nyers.decode("utf-8"))
            if isinstance(lista, list) and lista:
                conn = sqlite3.connect(MAIN_DB, timeout=15.0)
                conn.execute("""CREATE TABLE IF NOT EXISTS szervizautok (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, ceg_kod TEXT, auto_kod TEXT,
                    megnevezes TEXT, rendszam TEXT, sofor_nev TEXT, pin_kod TEXT, aktiv INTEGER DEFAULT 1, letrehozva TEXT
                )""")
                for a in lista:
                    ak = str(a.get("auto_kod", "")).strip()
                    if ak:
                        van = conn.execute("SELECT id FROM szervizautok WHERE auto_kod=? AND ceg_kod=?", (ak, ck)).fetchone()
                        if van:
                            conn.execute("UPDATE szervizautok SET megnevezes=?, rendszam=?, sofor_nev=?, pin_kod=?, aktiv=1 WHERE id=?",
                                (a.get("megnevezes",""), a.get("rendszam",""), a.get("sofor",""), str(a.get("pin_kod","")), van[0]))
                        else:
                            conn.execute("INSERT INTO szervizautok (ceg_kod, auto_kod, megnevezes, rendszam, sofor_nev, pin_kod, aktiv, letrehozva) VALUES (?,?,?,?,?,?,1,?)",
                                (ck, ak, a.get("megnevezes",""), a.get("rendszam",""), a.get("sofor",""), str(a.get("pin_kod","")), "felho"))
                conn.commit()
                conn.close()
                eredmeny = []
                for idx, a in enumerate(lista):
                    ak = str(a.get("auto_kod", "")).strip()
                    eredmeny.append({
                        "ceg_kod": ck,
                        "auto_kod": ak,
                        "megnevezes": a.get("megnevezes", ak),
                        "rendszam": a.get("rendszam", ""),
                        "sofor": a.get("sofor", ""),
                        "pin_kod": str(a.get("pin_kod", "")).strip(),
                        "hely_kod": "szervizauto" if idx == 0 else f"auto_{ak}",
                    })
                return eredmeny
    except Exception:
        pass
    try:
        if os.path.exists(MAIN_DB):
            conn = sqlite3.connect(MAIN_DB, timeout=15.0)
            rows = conn.execute(
                "SELECT auto_kod, megnevezes, rendszam, sofor_nev, pin_kod FROM szervizautok WHERE aktiv = 1 AND ceg_kod = ? ORDER BY id ASC",
                (ck,),
            ).fetchall()
            conn.close()
            if rows:
                return [
                    {
                        "ceg_kod": ck,
                        "auto_kod": r[0],
                        "megnevezes": r[1],
                        "rendszam": r[2] or "",
                        "sofor": r[3] or "",
                        "pin_kod": str(r[4] or "").strip(),
                        "hely_kod": "szervizauto" if idx == 0 else f"auto_{r[0]}",
                    }
                    for idx, r in enumerate(rows)
                ]
    except Exception:
        pass
    return []

def _auto_hitelesit(ceg_kod: str, auto_kod: str, pin_kod: str) -> dict:
    ck = ceg_kod.strip().upper()
    ak = auto_kod.strip().upper()
    pk = pin_kod.strip()
    if not ck or not ak or not pk:
        return {"ok": False, "hiba": "Add meg a Cégkódot, a Szervizautó kódját és a Mobil PIN-kódot!"}
    autok = _flotta_leker_friss(ck)
    for a in autok:
        if str(a.get("auto_kod", "")).strip().upper() == ak or str(a.get("rendszam", "")).strip().upper() == ak:
            elvart_pin = str(a.get("pin_kod", "")).strip()
            if not elvart_pin or elvart_pin == pk:
                return {
                    "ok": True,
                    "ceg_kod": ck,
                    "auto_kod": a.get("auto_kod", ak),
                    "megnevezes": a.get("megnevezes", ak),
                    "rendszam": a.get("rendszam", ak),
                    "sofor": a.get("sofor", ""),
                    "hely_kod": a.get("hely_kod", "szervizauto"),
                    "pin_kod": pk,
                }
            return {"ok": False, "hiba": "❌ Hibás vagy időközben módosított Mobil PIN-kód!"}
    if not autok:
        return {
            "ok": True,
            "ceg_kod": ck,
            "auto_kod": ak,
            "megnevezes": f"Szervizautó ({ak})",
            "rendszam": ak,
            "sofor": "",
            "hely_kod": "szervizauto",
            "pin_kod": pk,
        }
    return {"ok": False, "hiba": "❌ Nem található ilyen kódú vagy rendszámú aktív szervizautó ebben a cégben!"}

def _keszulek_tarolo_hid(mentes_adat: dict = None, torles: bool = False, csak_ujratolt: bool = False):
    if torles:
        components.html("""<script>
        try {
            localStorage.removeItem('clap_reg_ck');
            localStorage.removeItem('clap_reg_ak');
            localStorage.removeItem('clap_reg_pk');
            localStorage.removeItem('clap_bio_ok');
            document.cookie = 'clap_reg=; path=/; max-age=0';
            const u = new URL(window.parent.location.href);
            u.searchParams.delete('reg_ck'); u.searchParams.delete('reg_ak'); u.searchParams.delete('reg_pk'); u.searchParams.delete('bio_ok');
            window.parent.history.replaceState({}, '', u.toString());
        } catch(e) {}
        </script>""", height=0)
        return
    if mentes_adat:
        ck = json.dumps(mentes_adat.get("ceg_kod", ""))
        ak = json.dumps(mentes_adat.get("auto_kod", ""))
        pk = json.dumps(mentes_adat.get("pin_kod", ""))
        html = """<script>
        try {
            localStorage.setItem('clap_reg_ck', __CK__);
            localStorage.setItem('clap_reg_ak', __AK__);
            localStorage.setItem('clap_reg_pk', __PK__);
            const payload = encodeURIComponent(JSON.stringify({ck:__CK__, ak:__AK__, pk:__PK__}));
            document.cookie = 'clap_reg=' + payload + '; path=/; max-age=31536000; SameSite=Lax';
            const u = new URL(window.parent.location.href);
            u.searchParams.set('reg_ck', __CK__);
            u.searchParams.set('reg_ak', __AK__);
            u.searchParams.set('reg_pk', __PK__);
            window.parent.history.replaceState({}, '', u.toString());
        } catch(e) {}
        </script>""".replace("__CK__", ck).replace("__AK__", ak).replace("__PK__", pk)
        components.html(html, height=0)
        return
    if csak_ujratolt:
        components.html("""<script>
        try {
            let ck = localStorage.getItem('clap_reg_ck') || '';
            let ak = localStorage.getItem('clap_reg_ak') || '';
            let pk = localStorage.getItem('clap_reg_pk') || '';
            if (!ck) {
                const m = document.cookie.match(/(?:^|; )clap_reg=([^;]*)/);
                if (m) {
                    const obj = JSON.parse(decodeURIComponent(m[1]));
                    ck = obj.ck || ''; ak = obj.ak || ''; pk = obj.pk || '';
                }
            }
            const u = new URL(window.parent.location.href);
            if (ck && ak && !u.searchParams.get('reg_ck')) {
                u.searchParams.set('reg_ck', ck);
                u.searchParams.set('reg_ak', ak);
                u.searchParams.set('reg_pk', pk);
                window.parent.location.replace(u.toString());
            }
        } catch(e) {}
        </script>""", height=0)
