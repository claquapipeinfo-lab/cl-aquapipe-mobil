import kiszallas_kozponti as kk
import os
import re
import base64
from datetime import datetime
import fitz
import pandas as pd
import streamlit as st
from adatbazis import _kapcs

KEP_MAPPA = "arlista_kepek"

def _db_oszlopok_biztosit():
    conn = _kapcs()
    meglevo = [r[1] for r in conn.execute("PRAGMA table_info(anyagok)").fetchall()]
    if "leiras" not in meglevo:
        conn.execute("ALTER TABLE anyagok ADD COLUMN leiras TEXT DEFAULT ''")
    if "kep_utvonal" not in meglevo:
        conn.execute("ALTER TABLE anyagok ADD COLUMN kep_utvonal TEXT DEFAULT ''")
    conn.commit()
    conn.close()

def _kep_to_data_uri(utvonal: str) -> str:
    if not utvonal:
        return ""
    if str(utvonal).startswith("data:image"):
        return str(utvonal)
    if os.path.exists(str(utvonal)):
        try:
            ext = os.path.splitext(str(utvonal))[1].lstrip(".").lower() or "png"
            if ext == "jpg":
                ext = "jpeg"
            b64 = base64.b64encode(open(utvonal, "rb").read()).decode("ascii")
            return f"data:image/{ext};base64,{b64}"
        except Exception:
            return ""
    return ""

def _ar_tisztit(ertek) -> float:
    if ertek is None:
        return 0.0
    s = str(ertek).replace("\xa0", "").replace(" ", "").strip()
    s = re.sub(r"[^\d,\.]", "", s).replace(",", ".")
    if s.count(".") > 1:
        reszek = s.split(".")
        s = "".join(reszek[:-1]) + "." + reszek[-1]
    try:
        return float(s)
    except ValueError:
        return 0.0

def _cella_tisztit(ertek) -> str:
    return re.sub(r"\s+", " ", str(ertek or "")).strip()

def _oldal_kepek_kimentese(doc, oldal, oldal_szam: int, fajl_prefix: str) -> list:
    os.makedirs(KEP_MAPPA, exist_ok=True)
    mentett_kepek = []
    for idx, img_info in enumerate(oldal.get_images(full=True)):
        xref = img_info[0]
        rects = oldal.get_image_rects(xref)
        if not rects:
            continue
        r = rects[0]
        if r.y0 < 145 or r.width < 25 or r.height < 25:
            continue
        try:
            pix = fitz.Pixmap(doc, xref)
            if pix.n - pix.alpha > 3:
                pix = fitz.Pixmap(fitz.csRGB, pix)
            kep_nev = f"{fajl_prefix}_p{oldal_szam}_img{idx}_{xref}.png"
            kep_ut = os.path.join(KEP_MAPPA, kep_nev)
            pix.save(kep_ut)
            mentett_kepek.append({"y_koz": (r.y0 + r.y1) / 2.0, "utvonal": kep_ut, "data_uri": _kep_to_data_uri(kep_ut)})
        except Exception:
            continue
    return mentett_kepek

def _oldal_jellemzesek_kinyer(oldal) -> list:
    blokkok = []
    tiltott = ("faxon:", "megrendelés:", "partner neve", "árlista sorszáma", "feltüntetett árak", "bővebb műszaki", "további méretek", "cikkszám", "listaár", "ft/méter", "ft/db")
    for b in oldal.get_text("blocks"):
        x0, y0, x1, y1, txt = b[0], b[1], b[2], b[3], _cella_tisztit(b[4])
        if y0 < 155 or len(txt) < 6 or any(k in txt.lower() for k in tiltott):
            continue
        # Szigorúan csak a táblázattól balra lévő jellemzés oszlop (x0 < 185) vagy a szekció szalagcím
        if x0 < 185 or (y1 - y0 < 24 and not re.search(r"\b\d{6,9}\b", txt)):
            blokkok.append({"y_koz": (y0 + y1) / 2.0, "szoveg": txt})
    return blokkok

def _koordinatas_sorok_oldalrol(oldal) -> list:
    szavak = oldal.get_text("words")
    if not szavak:
        return []
    szavak.sort(key=lambda w: (round(w[1] / 5.0), w[0]))
    sorok, akt_y, akt_sor = [], None, []
    for w in szavak:
        x0, y0, txt = w[0], w[1], w[4]
        if y0 < 155:
            continue
        if akt_y is None or abs(y0 - akt_y) <= 6.5:
            akt_sor.append((x0, y0, txt))
            if akt_y is None:
                akt_y = y0
        else:
            sorok.append(akt_sor)
            akt_sor = [(x0, y0, txt)]
            akt_y = y0
    if akt_sor:
        sorok.append(akt_sor)
    return sorok

def pdf_arlista_beolvas(fajl_bajtok: bytes, fajl_nev: str = "arlista") -> pd.DataFrame:
    doc = fitz.open(stream=fajl_bajtok, filetype="pdf")
    eredmeny = []
    prefix = re.sub(r"[^A-Za-z0-9]", "_", fajl_nev.rsplit(".", 1)[0])[:20]
    tiltott = ("cikk", "cikkszám", "listaár", "tartalmaz", "faxon", "megrendelés", "feltüntetett", "partner", "konzultáció", "bővebb", "további méretek")

    for oldal_szam, oldal in enumerate(doc, start=1):
        kepek = _oldal_kepek_kimentese(doc, oldal, oldal_szam, prefix)
        jellemzesek = _oldal_jellemzesek_kinyer(oldal)
        for sor in _koordinatas_sorok_oldalrol(oldal):
            sor.sort(key=lambda item: item[0])
            sor_y = sum(y for _, y, _ in sor) / len(sor)
            teljes = " ".join(t for _, _, t in sor)
            if any(k in teljes.lower() for k in tiltott):
                continue
            bal = [t for x, _, t in sor if 185 <= x < 332] or [t for x, _, t in sor if x < 332]
            kozep = [t for x, _, t in sor if 332 <= x < 418]
            jobb = [t for x, _, t in sor if x >= 418]
            nev = _cella_tisztit(" ".join(bal))
            cikk = _cella_tisztit(" ".join(kozep))
            if not cikk:
                m_cikk = re.search(r"\b([0-9]{6,9}|SF[0-9A-Za-z]+)\b", teljes)
                if m_cikk:
                    cikk = m_cikk.group(1)
            szamok = re.findall(r"\d+(?:\s+\d{3})*", " ".join(jobb))
            ar_val = _ar_tisztit(szamok[-1]) if szamok else 0.0
            if ar_val > 0 and len(nev) >= 2 and cikk:
                legjobb_kep = ""
                if kepek:
                    legkoz = min(kepek, key=lambda kp: abs(kp["y_koz"] - sor_y))
                    if abs(legkoz["y_koz"] - sor_y) < 250:
                        legjobb_kep = legkoz["data_uri"]
                kapcs_leir = [j["szoveg"] for j in jellemzesek if abs(j["y_koz"] - sor_y) < 160 and j["szoveg"] not in nev]
                eredmeny.append({
                    "kep_utvonal": legjobb_kep,
                    "cikkszam": cikk,
                    "nev": nev,
                    "leiras": " | ".join(dict.fromkeys(kapcs_leir))[:350],
                    "egyseg": "db",
                    "beszerzesi_netto_ar": round(ar_val),
                    "kategoria": f"PDF {oldal_szam}. oldal"
                })
    doc.close()
    return pd.DataFrame(eredmeny)

def tablazat_beolvas(feltoltott_fajl) -> pd.DataFrame:
    nev = feltoltott_fajl.name.lower()
    if nev.endswith(".pdf"):
        return pdf_arlista_beolvas(feltoltott_fajl.read(), feltoltott_fajl.name)
    if nev.endswith(".csv"):
        try:
            return pd.read_csv(feltoltott_fajl, sep=None, engine="python", encoding="utf-8-sig")
        except Exception:
            feltoltott_fajl.seek(0)
            return pd.read_csv(feltoltott_fajl, sep=";", encoding="latin2")
    xls = pd.ExcelFile(feltoltott_fajl)
    lapok = [xls.parse(lap) for lap in xls.sheet_names]
    return pd.concat(lapok, ignore_index=True) if lapok else pd.DataFrame()

def _arlista_mentes_teljes(lista_nev: str, arres_szazalek: float, fajl_nev: str, tetelek_df: pd.DataFrame) -> int:
    _db_oszlopok_biztosit()
    conn = _kapcs()
    cur = conn.cursor()
    most = datetime.now().strftime("%Y-%m-%d %H:%M")
    cur.execute("SELECT id FROM arlistak WHERE nev=?", (lista_nev,))
    meglevo = cur.fetchone()
    if meglevo:
        arlista_id = meglevo[0]
        cur.execute("UPDATE arlistak SET arres_szazalek=?, forras_fajl=?, frissitve=? WHERE id=?", (arres_szazalek, fajl_nev, most, arlista_id))
        cur.execute("DELETE FROM anyagok WHERE arlista_id=?", (arlista_id,))
    else:
        cur.execute("INSERT INTO arlistak (nev, arres_szazalek, forras_fajl, frissitve) VALUES (?, ?, ?, ?)", (lista_nev, arres_szazalek, fajl_nev, most))
        arlista_id = cur.lastrowid

    db_szam = 0
    for _, sor in tetelek_df.iterrows():
        nev = str(sor.get("nev", "")).strip()
        ar = float(sor.get("beszerzesi_netto_ar", 0) or 0)
        if not nev or ar <= 0:
            continue
        cur.execute(
            "INSERT INTO anyagok (arlista_id, cikkszam, nev, egyseg, beszerzesi_netto_ar, kategoria, leiras, kep_utvonal) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (arlista_id, str(sor.get("cikkszam", "")), nev, str(sor.get("egyseg", "db")), ar, str(sor.get("kategoria", "")), str(sor.get("leiras", "")), str(sor.get("kep_utvonal", "")))
        )
        db_szam += 1
    conn.commit()
    conn.close()
    return db_szam
def arlista_import_oldal():
    _db_oszlopok_biztosit()
    st.markdown("<h2 style='color:#D4AF37;'>📦 Nagykereskedelmi Árlista Importáló & Katalógus Kereső</h2>", unsafe_allow_html=True)
    st.info("🔒 A nettó nagykereskedelmi árakat a rendszer titkosítva tárolja. A varázslók kizárólag a beállított árréssel növelt árat kapják meg.")

    f1, f2, f3 = st.tabs(["📥 Új Excel / PDF Betöltése", "🔍 Kereső & Katalógus (Fotóval)", "📋 Mentett Árlisták / Törlés"])

    with f1:
        feltoltott = st.file_uploader("Tallózz egy nagykereskedelmi árlistát (.xlsx, .csv, .pdf):", type=["xlsx", "xls", "csv", "pdf"])
        if feltoltott:
            nyers_df = tablazat_beolvas(feltoltott)
            if nyers_df.empty:
                st.warning("⚠️ Nem sikerült automatikusan tételsorokat felismerni a fájlban.")
            else:
                st.success(f"✅ Beolvasva: **{len(nyers_df)} tétel** ({feltoltott.name})")
                c1, c2 = st.columns([2, 1])
                lista_nev = c1.text_input("Árlista elnevezése:", value=feltoltott.name.rsplit(".", 1)[0])
                arres_szazalek = c2.number_input("Listára alkalmazott árrés (%):", min_value=0.0, max_value=500.0, value=36.0, step=1.0)

                if not feltoltott.name.lower().endswith(".pdf"):
                    oszlopok = ["(Nincs)"] + list(nyers_df.columns)
                    o1, o2, o3, o4, o5 = st.columns(5)
                    cikk_col = o1.selectbox("Cikkszám:", oszlopok, index=1 if len(oszlopok) > 1 else 0)
                    nev_col = o2.selectbox("Megnevezés:", oszlopok, index=2 if len(oszlopok) > 2 else 1)
                    leir_col = o3.selectbox("Jellemzés:", oszlopok, index=0)
                    egys_col = o4.selectbox("Egység:", oszlopok, index=0)
                    ar_col = o5.selectbox("Nettó ár:", oszlopok, index=len(oszlopok)-1)
                    kesz_df = pd.DataFrame({
                        "kep_utvonal": "",
                        "cikkszam": nyers_df[cikk_col].astype(str) if cikk_col != "(Nincs)" else "",
                        "nev": nyers_df[nev_col].astype(str) if nev_col != "(Nincs)" else "",
                        "leiras": nyers_df[leir_col].astype(str) if leir_col != "(Nincs)" else "",
                        "egyseg": nyers_df[egys_col].astype(str) if egys_col != "(Nincs)" else "db",
                        "beszerzesi_netto_ar": nyers_df[ar_col].apply(_ar_tisztit) if ar_col != "(Nincs)" else 0.0,
                        "kategoria": lista_nev
                    })
                else:
                    kesz_df = nyers_df.copy()

                kesz_df = kesz_df[kesz_df["beszerzesi_netto_ar"] > 0].reset_index(drop=True)
                kesz_df["Eladási ár (Ft)"] = (kesz_df["beszerzesi_netto_ar"] * (1 + arres_szazalek / 100.0)).round(0)
                szerk_df = st.data_editor(
                    kesz_df,
                    column_config={
                        "kep_utvonal": st.column_config.ImageColumn("Fotó", width="small"),
                        "cikkszam": "Cikkszám",
                        "nev": "Cikk / Megnevezés",
                        "leiras": "Jellemzés / Leírás",
                        "beszerzesi_netto_ar": "Nettó nagyker ár (Ft)"
                    },
                    num_rows="dynamic",
                    use_container_width=True,
                    height=360
                )
                if st.button("💾 Árlista mentése és bekötése a varázslókba", type="primary", use_container_width=True):
                    db_szam = _arlista_mentes_teljes(lista_nev, arres_szazalek, feltoltott.name, szerk_df)
                    st.success(f"✅ Sikeres mentés! **{db_szam} tétel** (fotókkal és jellemzéssel) bekerült a központi árazásba (+{arres_szazalek}% árréssel).")

    with f2:
        st.subheader("🔍 Kereső az importált árlistákban")
        conn = _kapcs()
        listak_df = pd.read_sql_query("SELECT id, nev FROM arlistak ORDER BY nev", conn)
        if listak_df.empty:
            conn.close()
            st.info("Még nincs mentett árlista.")
        else:
            k1, k2 = st.columns([2, 1])
            ker_szoveg = k1.text_input("Keresés névre, cikkszámra vagy jellemzésre:", placeholder="pl. Smartflexi, 0741205, EPDM, Agaflex...")
            val_szuro = k2.selectbox("Szűrés árlistára:", ["Összes árlista"] + listak_df["nev"].tolist())
            sql = "SELECT a.kep_utvonal, a.cikkszam, a.nev, a.leiras, a.egyseg, a.beszerzesi_netto_ar, ROUND(a.beszerzesi_netto_ar * (1.0 + l.arres_szazalek / 100.0), 0) AS eladasi_ar, l.nev AS arlista_nev FROM anyagok a JOIN arlistak l ON a.arlista_id = l.id WHERE 1=1"
            params = []
            if val_szuro != "Összes árlista":
                sql += " AND l.nev = ?"
                params.append(val_szuro)
            if ker_szoveg.strip():
                sql += " AND (a.nev LIKE ? OR a.cikkszam LIKE ? OR a.leiras LIKE ?)"
                p = f"%{ker_szoveg.strip()}%"
                params.extend([p, p, p])
            sql += " ORDER BY a.id ASC LIMIT 250"
            talalatok = pd.read_sql_query(sql, conn, params=params)
            conn.close()
            st.caption(f"Találatok: **{len(talalatok)} tétel**")
            if not talalatok.empty:
                talalatok["kep_utvonal"] = talalatok["kep_utvonal"].apply(_kep_to_data_uri)
                st.dataframe(talalatok, column_config={"kep_utvonal": st.column_config.ImageColumn("Fotó", width="small"), "cikkszam": "Cikkszám", "nev": "Cikk", "leiras": "Jellemzés", "beszerzesi_netto_ar": "Nettó nagyker (Ft)", "eladasi_ar": "Eladási ár (Ft)", "arlista_nev": "Árlista"}, use_container_width=True, hide_index=True, height=400)

    with f3:
        st.subheader("📋 Mentett árlisták kiválasztása, árrés-módosítása és törlése")
        conn = _kapcs()
        listak = pd.read_sql_query("SELECT l.id, l.nev AS [Árlista neve], l.arres_szazalek AS [Árrés (%)], l.frissitve AS [Frissítve], COUNT(a.id) AS [Tételek száma] FROM arlistak l LEFT JOIN anyagok a ON a.arlista_id = l.id GROUP BY l.id ORDER BY l.nev", conn)
        conn.close()
        if listak.empty:
            st.info("Még nincs feltöltött nagykereskedelmi árlista.")
        else:
            val_nev = st.selectbox("Válassz mentett árlistát a legördülő listából:", listak["Árlista neve"].tolist(), key="del_dropdown_lista")
            akt_sor = listak[listak["Árlista neve"] == val_nev].iloc[0]
            st.info(f"📄 Kiválasztva: **{akt_sor['Árlista neve']}** | Tételek: **{akt_sor['Tételek száma']} db** | Árrés: **{akt_sor['Árrés (%)']}%**")
            m1, m2, m3 = st.columns([1.5, 1, 1])
            uj_arres = m1.number_input("Új árrés (%):", value=float(akt_sor["Árrés (%)"]), step=1.0, key="uj_arres_val")
            if m2.button("🔄 Árrés frissítése", use_container_width=True):
                conn = _kapcs()
                conn.execute("UPDATE arlistak SET arres_szazalek=? WHERE id=?", (uj_arres, int(akt_sor["id"])))
                conn.commit()
                conn.close()
                st.success("✅ Árrés frissítve!")
                st.rerun()
            if m3.button("🗑️ Kiválasztott lista törlése", type="primary", use_container_width=True):
                conn = _kapcs()
                conn.execute("DELETE FROM anyagok WHERE arlista_id=?", (int(akt_sor["id"]),))
                conn.execute("DELETE FROM arlistak WHERE id=?", (int(akt_sor["id"]),))
                conn.commit()
                conn.close()
                st.warning(f"🗑️ '{val_nev}' törölve.")
                st.rerun()
            st.dataframe(listak.drop(columns=["id"]), use_container_width=True, hide_index=True)