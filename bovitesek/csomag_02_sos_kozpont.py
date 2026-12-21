import os, io, json, uuid, urllib.request, urllib.parse, base64, locale
from datetime import datetime
import streamlit as st
import kozos_motor as km
import dokumentumok as dok

CEL_HELYEK = ["MINDEN"]

def _kulcs_nev(utvonal):
    return "sos_v2_" + utvonal.replace("/", "_").replace(".json", "") + ".json"

def _sb_get_json(sb, utvonal, alap=None):
    kn = _kulcs_nev(utvonal)
    if sb:
        try:
            adat = km.opcio_fajl_betolt(sb, kn)
            if isinstance(adat, dict) and "__lista__" in adat:
                return adat["__lista__"]
            if adat:
                return adat
        except Exception:
            pass
    helyi = os.path.join("sos_felho_cache", kn)
    if os.path.exists(helyi):
        try:
            adat = json.loads(open(helyi, "r", encoding="utf-8").read())
            if isinstance(adat, dict) and "__lista__" in adat:
                return adat["__lista__"]
            return adat
        except Exception:
            pass
    return [] if alap is None else alap

def _sb_put_json(sb, utvonal, adat):
    kn = _kulcs_nev(utvonal)
    csomagolt = {"__lista__": adat} if isinstance(adat, list) else adat
    os.makedirs("sos_felho_cache", exist_ok=True)
    open(os.path.join("sos_felho_cache", kn), "w", encoding="utf-8").write(json.dumps(csomagolt, ensure_ascii=False, indent=2))
    if sb:
        try:
            km.opcio_fajl_ment(sb, kn, csomagolt)
        except Exception:
            pass

def _sb_get_bytes(sb, utvonal):
    if not utvonal:
        return None
    if utvonal.startswith("b64::"):
        try:
            return base64.b64decode(utvonal[5:])
        except Exception:
            return None
    if sb:
        try:
            b_list = [km.BUCKET_NEV] if hasattr(km, "BUCKET_NEV") else []
            for bname in b_list + ["dokumentumok", "cl_aquapipe_tarolo", "fajlok", "public"]:
                try:
                    return sb.storage.from_(bname).download(utvonal)
                except Exception:
                    pass
        except Exception:
            pass
    helyi = os.path.join("sos_felho_cache", utvonal.replace("/", "_"))
    if os.path.exists(helyi):
        return open(helyi, "rb").read()
    return None

def _regi_sb_get_bytes_unused(sb, utvonal):
    if not utvonal:
        return None
    if utvonal.startswith("b64::"):
        try:
            return base64.b64decode(utvonal[5:])
        except Exception:
            return None
    if sb:
        try:
            for bname in ("dokumentumok", "cl_aquapipe_tarolo", "fajlok", "public"):
                try:
                    return sb.storage.from_(bname).download(utvonal)
                except Exception:
                    pass
        except Exception:
            pass
    helyi = os.path.join("sos_felho_cache", utvonal.replace("/", "_"))
    if os.path.exists(helyi):
        return open(helyi, "rb").read()
    return None

def _sb_put_bytes(sb, utvonal, raw_bytes, mime="application/octet-stream"):
    os.makedirs("sos_felho_cache", exist_ok=True)
    open(os.path.join("sos_felho_cache", utvonal.replace("/", "_")), "wb").write(raw_bytes)
    if sb:
        try:
            km.biztonsagos_upload(sb, utvonal, raw_bytes, mime)
        except Exception:
            pass

def _sb_del_files(sb, utak):
    for u in utak or []:
        if not u or u.startswith("b64::"):
            continue
        helyi = os.path.join("sos_felho_cache", u.replace("/", "_"))
        if os.path.exists(helyi):
            try:
                os.remove(helyi)
            except Exception:
                pass
        if u.endswith(".json"):
            _sb_put_json(sb, u, {})

def _push_kuld(csatorna, cim, uzenet, link=""):
    if not csatorna or not csatorna.strip():
        return False
    try:
        url = "https://" + "ntfy.sh/" + csatorna.strip()
        req = urllib.request.Request(url, data=uzenet.encode("utf-8"), method="POST")
        req.add_header("Title", cim.encode("latin-1", "ignore").decode("latin-1"))
        req.add_header("Priority", "urgent")
        req.add_header("Tags", "rotating_light,wrench")
        if link and link.strip():
            req.add_header("Click", link.strip())
        urllib.request.urlopen(req, timeout=5)
        return True
    except Exception:
        return False

def _kovetkezo_uf_kod(lista):
    max_szam = 0
    for u in lista:
        kod = str(u.get("ugyfelkod") or u.get("ugyfel_kod") or "").strip().upper()
        if kod.startswith("UF-"):
            try:
                sz = int(kod.split("-")[1])
                if sz > max_szam:
                    max_szam = sz
            except Exception:
                pass
    return f"UF-{max_szam + 1:04d}"

def _magyar_abc_kulcs(u):
    nev = str(u.get("nev", "")).strip().lower()
    csere = str.maketrans("áéíóöőúüű", "aeiooouuu")
    return (nev.translate(csere), nev)

def _valodi_torzsbe_ment(sb, u_adat):
    lista = km.ugyfelek_betolt(sb)
    if not isinstance(lista, list):
        lista = []
    tel_tiszta = "".join(c for c in str(u_adat.get("tel", "")) if c.isdigit())
    keresett_kod = str(u_adat.get("ugyfelkod") or u_adat.get("ugyfel_kod") or "").strip().upper()
    talalat = None
    for x in lista:
        x_kod = str(x.get("ugyfelkod") or x.get("ugyfel_kod") or "").strip().upper()
        x_tel = "".join(c for c in str(x.get("telefon") or x.get("tel") or "") if c.isdigit())
        if (keresett_kod and x_kod == keresett_kod) or (len(tel_tiszta) >= 7 and x_tel == tel_tiszta):
            talalat = x
            break
    irsz = str(u_adat.get("irsz", "")).strip()
    varos = str(u_adat.get("varos", "")).strip()
    utca = str(u_adat.get("utca", "")).strip()
    teljes_cim = f"{irsz} {varos}, {utca}".strip(", ")
    if talalat:
        uf_kod = str(talalat.get("ugyfelkod") or talalat.get("ugyfel_kod") or _kovetkezo_uf_kod(lista))
        talalat.update({
            "ugyfelkod": uf_kod,
            "nev": str(u_adat.get("nev", talalat.get("nev", ""))).strip(),
            "irsz": irsz,
            "varos": varos,
            "utca": utca,
            "cim": teljes_cim,
            "telefon": str(u_adat.get("tel", talalat.get("telefon", ""))).strip(),
            "email": str(u_adat.get("email", talalat.get("email", ""))).strip(),
            "adoszam": str(u_adat.get("adoszam", talalat.get("adoszam", ""))).strip(),
        })
    else:
        uf_kod = keresett_kod if keresett_kod.startswith("UF-") else _kovetkezo_uf_kod(lista)
        lista.append({
            "id": datetime.now().strftime("%Y%m%d%H%M%S"),
            "ugyfelkod": uf_kod,
            "nev": str(u_adat.get("nev", "")).strip(),
            "irsz": irsz,
            "varos": varos,
            "utca": utca,
            "cim": teljes_cim,
            "telefon": str(u_adat.get("tel", "")).strip(),
            "email": str(u_adat.get("email", "")).strip(),
            "adoszam": str(u_adat.get("adoszam", "")).strip(),
        })
    lista.sort(key=_magyar_abc_kulcs)
    km.ugyfelek_ment_lista(sb, lista)
    return uf_kod

def _opciok_szinkron_felho(sb):
    helyi_op = {}
    if os.path.exists("sos_opciok.json"):
        try:
            helyi_op = json.loads(open("sos_opciok.json", "r", encoding="utf-8").read())
        except Exception:
            pass
    felho_op = _sb_get_json(sb, "rendszer/sos_opciok_szinkron.json", {})
    if not felho_op and helyi_op:
        _sb_put_json(sb, "rendszer/sos_opciok_szinkron.json", helyi_op)
        return helyi_op
    return felho_op or helyi_op

def render_sos_csempe_felul(sb=None):
    _opciok_szinkron_felho(sb)
    idx = _sb_get_json(sb, "rendszer/sos_bejovo_index.json", [])
    if not isinstance(idx, list):
        idx = []
    uj_db = sum(1 for x in idx if not x.get("olvasva"))
    osszes_db = len(idx)

    try:
        qp = st.query_params
        if qp.get("sos_ert") or qp.get("sos_id"):
            st.session_state["aktiv_oldal"] = "beerkezett_sos_munkalapok"
    except Exception:
        pass

    if uj_db > 0:
        st.error(f"🚨 FIGYELEM! {uj_db} db új, olvasatlan ügyfél SOS kárbejelentés érkezett!")

    csempe_szoveg = f"🚨 Beérkezett SOS munkalapok ({uj_db} új / {osszes_db} összesen)" if uj_db else f"🚨 Beérkezett SOS munkalapok ({osszes_db})"
    if st.button(csempe_szoveg, type="primary" if uj_db else "secondary", use_container_width=True, key="top_csempe_sos_munkalapok"):
        st.session_state["aktiv_oldal"] = "beerkezett_sos_munkalapok"
        st.rerun()


def render_beerkezett_sos_ablak(sb=None):
    st.markdown("## 🚨 Beérkezett SOS munkalapok és Kárbejelentők")
    if st.button("⬅️ Vissza a Főoldalra", use_container_width=True, key="sos_ablak_vissza"):
        try:
            st.query_params.clear()
        except Exception:
            pass
        st.session_state["aktiv_oldal"] = "fooldal"
        st.rerun()

    idx = _sb_get_json(sb, "rendszer/sos_bejovo_index.json", [])
    if not isinstance(idx, list):
        idx = []
    cf = _sb_get_json(sb, "rendszer/sos_ertesites_config.json", {
        "ntfy_csatorna": "cl_aquapipe_sos_kozpont_2026",
        "ugyfel_app_url": "",
        "kozpont_app_url": ""
    })

    valtozott_idx = False
    for it in idx:
        if not it.get("torzs_szinkronizalt"):
            bid_s = it.get("bejovo_id")
            cs_s = _sb_get_json(sb, f"sos_bejovo/{bid_s}/adatcsomag.json", None)
            if cs_s and cs_s.get("ugyfel"):
                uj_kod = _valodi_torzsbe_ment(sb, cs_s["ugyfel"])
                cs_s["ugyfel"]["ugyfelkod"] = uj_kod
                it["ugyfel_kod"] = uj_kod
                it["torzs_szinkronizalt"] = True
                _sb_put_json(sb, f"sos_bejovo/{bid_s}/adatcsomag.json", cs_s)
                valtozott_idx = True
    if valtozott_idx:
        _sb_put_json(sb, "rendszer/sos_bejovo_index.json", idx)

    with st.expander("⚙️ PC + Mobil Értesítések és Alkalmazás Linkek Beállítása", expanded=(not cf.get("kozpont_app_url"))):
        st.info("💡 **PC-s + Mobilos értesítés:** A telefonodon az **ntfy** appban, a PC-den pedig nyisd meg a [ntfy.sh Webes Értesítőt](https://ntfy.sh) és iratkozz fel ugyanerre a csatornanévre — így PC-n is azonnal felugrik a hangos asztali értesítés! Ha a telefonodon telepítve van az alkalmazás (Kezdőképernyőre mentve), ugyanabban a felületben fog megnyílni.")
        c1, c2 = st.columns(2)
        uj_csat = c1.text_input("ntfy értesítési csatorna neve:", value=cf.get("ntfy_csatorna", "cl_aquapipe_sos_kozpont_2026"), key="cf_csat_v2")
        uj_kp = c2.text_input("Központi App linkje (pl. https://...streamlit.app):", value=cf.get("kozpont_app_url", ""), key="cf_kp_v2")
        uj_ugy = st.text_input("Ügyfél SOS App linkje (pl. https://...streamlit.app):", value=cf.get("ugyfel_app_url", ""), key="cf_ugy_v2")
        b_save, b_test = st.columns(2)
        if b_save.button("💾 Beállítások mentése", type="primary", use_container_width=True, key="cf_save_v2"):
            cf = {"ntfy_csatorna": uj_csat.strip(), "kozpont_app_url": uj_kp.strip(), "ugyfel_app_url": uj_ugy.strip()}
            _sb_put_json(sb, "rendszer/sos_ertesites_config.json", cf)
            st.success("✅ Mentve!")
        if b_test.button("🔔 Teszt értesítés küldése (PC + Mobil)", use_container_width=True, key="cf_test_v2"):
            cel_url = uj_kp.strip()
            if cel_url:
                sep = "&" if "?" in cel_url else "?"
                cel_url = f"{cel_url}{sep}sos_ert=1"
            ok = _push_kuld(uj_csat.strip(), "CL-AquaPipe SOS Teszt", "Működik a közvetlen SOS riasztás PC-re és Mobilra is!", cel_url)
            if ok:
                st.success("✅ Teszt értesítés elküldve!")
            else:
                st.error("⚠️ Nem sikerült az értesítés küldése.")

    if not idx:
        st.info("📭 Jelenleg nincs beérkezett ügyfél SOS munkalap.")
        return

    szuro = st.radio("Szűrés:", ["Összes", "Új / Kezeletlen", "Iktatott"], horizontal=True, key="sos_ablak_szuro")
    szurt = []
    for x in idx:
        if szuro == "Új / Kezeletlen" and x.get("iktatva"):
            continue
        if szuro == "Iktatott" and not x.get("iktatva"):
            continue
        szurt.append(x)

    for sor in szurt:
        bid = sor.get("bejovo_id")
        csomag = _sb_get_json(sb, f"sos_bejovo/{bid}/adatcsomag.json", None)
        if not csomag:
            continue
        u = csomag.get("ugyfel", {})
        ukod = u.get("ugyfelkod") or sor.get("ugyfel_kod", "")
        statusz_jel = "🆕 ÚJ" if not sor.get("olvasva") else ("✅ Iktatva" if sor.get("iktatva") else "👁️ Megtekintve")
        cim_sor = f"{statusz_jel} | [{ukod}] {u.get('nev', 'Ismeretlen')} — {u.get('varos', '')}, {u.get('utca', '')} ({csomag.get('bejelentes', '')})"

        with st.expander(cim_sor, expanded=(not sor.get("olvasva"))):
            if not sor.get("olvasva"):
                sor["olvasva"] = True
                _sb_put_json(sb, "rendszer/sos_bejovo_index.json", idx)

            teljes_cim = f"{u.get('irsz', '')} {u.get('varos', '')}, {u.get('utca', '')}".strip(", ")
            maps_url = "https://google.com" + urllib.parse.quote(teljes_cim) + "&travelmode=driving"

            i1, i2 = st.columns([2, 1])
            with i1:
                st.markdown(f"**Ügyfélkód (ABC törzsben):** `{ukod}` | **Név:** {u.get('nev', '')}")
                st.markdown(f"**Cím:** {teljes_cim} | **Ingatlan:** {csomag.get('ingatlan', '')}")
                st.markdown(f"**Telefon:** `{u.get('tel', '')}` | **E-mail:** {u.get('email', '')}")
                if csomag.get("megjegyzes"):
                    st.warning(f"📝 **Hiba leírása:** {csomag.get('megjegyzes')}")
                aktiv_hibak = [k for k, v in csomag.get("hibak", {}).items() if v]
                if aktiv_hibak:
                    st.caption("Bejelölt tételek: " + ", ".join(aktiv_hibak))
            with i2:
                st.link_button("🗺️ Útvonaltervezés (Google Maps)", maps_url, type="primary", use_container_width=True)
                if u.get("tel"):
                    st.link_button(f"📞 Hívás: {u.get('tel')}", f"tel:{u.get('tel')}", use_container_width=True)

            fotok = csomag.get("fotok", [])
            if fotok:
                st.markdown("**📸 Helyszíni fotók:**")
                f_cols = st.columns(min(len(fotok), 4))
                for idx_f, fk in enumerate(fotok):
                    fb = _sb_get_bytes(sb, fk.get("utvonal", ""))
                    if fb:
                        f_cols[idx_f % 4].image(fb, caption=fk.get("nev", f"Fotó {idx_f+1}"), use_container_width=True)

            d1, d2 = st.columns(2)
            if csomag.get("alairas_utvonal"):
                ab = _sb_get_bytes(sb, csomag["alairas_utvonal"])
                if ab:
                    d1.image(ab, caption="✍️ Ügyfél digitális aláírása", width=220)
            pdf_ut_akt = csomag.get("pdf_utvonal") or csomag.get("kp_pdf_utvonal")
            if pdf_ut_akt:
                pb = _sb_get_bytes(sb, pdf_ut_akt)
                if pb:
                    st.download_button("📥 SOS Munkalap PDF letöltése", data=pb, file_name=f"SOS_Munkalap_{bid}.pdf", mime="application/pdf", use_container_width=True, key=f"dl_sos_pdf_{bid}")
                    try:
                        import fitz
                        doc_v = fitz.open(stream=pb, filetype="pdf")
                        for pi in range(len(doc_v)):
                            st.image(doc_v.load_page(pi).get_pixmap(dpi=160).tobytes("png"), caption=f"SOS Munkalap — {pi+1}. oldal", use_container_width=True)
                        doc_v.close()
                    except Exception:
                        pass
            if False:
                pb = _sb_get_bytes(sb, csomag["pdf_utvonal"])
                if pb:
                    d2.download_button("📄 Beküldött SOS Munkalap PDF letöltése", data=pb, file_name=f"SOS_Munkalap_{ukod}_{bid}.pdf", mime="application/pdf", use_container_width=True, key=f"dl_pdf_{bid}")

            if st.button("📥 Azonnali mentés a Mentett dokumentumok → 🚨 SOS Munkák közé", use_container_width=True, key=f"sos_mk_ment_{bid}"):
                import sos_bovites as _sbv, dokumentumok as _dok
                prof_k = km.profil_betolt(sb) if hasattr(km, "profil_betolt") else {}
                alap_k = int(prof_k.get("sos_alapdij", 25000))
                ssz_k = csomag.get("sorszam") or (km.uj_csomag_sorszam(sb, "SOS") if hasattr(km, "uj_csomag_sorszam") else f"SOS-{bid[:8]}")
                ma_k = (csomag.get("bejelentes") or datetime.now().strftime("%Y.%m.%d."))[:11]
                al_b = _sb_get_bytes(sb, csomag.get("alairas_utvonal", ""))
                if al_b: open("ugyfel_alairas_akt.png", "wb").write(al_b)
                su_k = {"bejelentes": csomag.get("bejelentes",""), "kierkezes": csomag.get("bejelentes",""), "ingatlan": csomag.get("ingatlan","Családi ház"), "ugyfel": csomag.get("ugyfel",{}), "hibak": csomag.get("hibak",{}), "fizetes": csomag.get("fizetes","Készpénz"), "megjegyzes": csomag.get("megjegyzes",""), "tetelek": [{"Megnevezés": "SOS sürgősségi kiszállás és hibaelhárítás", "Mennyiség": 1, "Egység": "alkalom", "Egységár": alap_k, "Összesen": alap_k}]}
                cs_ad_k = _sbv.osszeallit_sos_cs_adat(su_k, prof_k, ssz_k, ma_k, km, _dok)
                pdf_k = _dok.general_hivatalos_dokumentum(cs_ad_k).getvalue()
                pdf_nev_k = f"{ssz_k}_SOS_Munkalap.pdf"
                kp_ut_k = f"csomagok/{ssz_k}/{pdf_nev_k}"
                if sb and hasattr(km, "BUCKET_NEV"):
                    try: sb.storage.from_(km.BUCKET_NEV).upload(kp_ut_k, pdf_k, {"content-type": "application/pdf", "x-upsert": "true"})
                    except Exception: pass
                km.csomag_hozzaad_vagy_frissit(sb, {"sorszam": ssz_k, "kategoria": "SOS", "dok_tipus": "SOS Hibaelhárítási Munkalap", "datum": ma_k, "statusz": "AKTÍV", "ugyfel": csomag.get("ugyfel", {}), "vegosszeg": alap_k, "fizetes": csomag.get("fizetes", "Készpénz"), "cs_adat": cs_ad_k, "dokumentumok": [{"cim": "SOS Hibaelhárítási Munkalap", "fajlnev": pdf_nev_k, "utvonal": kp_ut_k, "datum": ma_k}], "elotte_fotok": csomag.get("fotok", []), "utolso_modositas": datetime.now().strftime("%Y.%m.%d. %H:%M")})
                st.success(f"✅ Sikeresen rögzítve a Mentett dokumentumok → 🚨 SOS Munkák fülre! ({ssz_k})")
            if st.button("🪄 Megnyitás a Saját SOS Űrlap Varázslóban (Adatok, Opciók, Fotók, Aláírás Import)", type="primary", use_container_width=True, key=f"imp_var_{bid}"):
                most = datetime.now().strftime("%Y.%m.%d. %H:%M")
                imp_fotok = []
                for idx_f, fk in enumerate(fotok):
                    fb = _sb_get_bytes(sb, fk.get("utvonal", ""))
                    if fb:
                        imp_fotok.append({"nev": fk.get("nev", f"Fotó {idx_f+1}"), "bytes": fb})
                al_b64_str = ""
                if csomag.get("alairas_utvonal"):
                    ab = _sb_get_bytes(sb, csomag["alairas_utvonal"])
                    if ab:
                        open("ugyfel_alairas_akt.png", "wb").write(ab)
                        al_b64_str = "data:image/png;base64," + base64.b64encode(ab).decode("ascii")
                hibak_imp = {"vizszereles": True, "dugulaselharitas": True, "karmentesites": True, "nyomasproba_ok": True, "vegleges_javitas": True}
                for kh, vh in csomag.get("hibak", {}).items():
                    hibak_imp[kh] = bool(vh)
                alapdij = int(st.session_state.get("profil", {}).get("sos_alapdij", 25000))
                st.session_state["sos"] = {
                    "lepes": 0, "rogzitett_oldalak": {0, 1, 2, 3, 4},
                    "bejelentes": csomag.get("bejelentes", most), "kierkezes": most,
                    "ingatlan": csomag.get("ingatlan", "Családi ház"),
                    "ugyfel": {"ugyfelkod": ukod, "nev": u.get("nev", ""), "irsz": u.get("irsz", ""), "varos": u.get("varos", ""), "utca": u.get("utca", ""), "tel": u.get("tel", ""), "email": u.get("email", ""), "adoszam": u.get("adoszam", "")},
                    "hibak": hibak_imp,
                    "tetelek": [{"Megnevezés": "SOS sürgősségi kiszállás és hibaelhárítás", "Mennyiség": 1, "Egység": "alkalom", "Egységár": alapdij, "Összesen": alapdij}],
                    "fizetes": "Készpénz", "megjegyzes": csomag.get("megjegyzes", ""), "fotok": imp_fotok, "alairas_b64": al_b64_str
                }
                csomag["iktatva"] = True
                _sb_put_json(sb, f"sos_bejovo/{bid}/adatcsomag.json", csomag)
                sor["iktatva"] = True
                _sb_put_json(sb, "rendszer/sos_bejovo_index.json", idx)
                st.session_state["aktiv_oldal"] = "sos_munka"
                st.rerun()

            st.markdown("---")
            st.markdown("**💬 Élő kétirányú üzenetváltás az ügyféllel:**")
            chat_lista = _sb_get_json(sb, f"sos_bejovo/{bid}/chat.json", [])
            if not isinstance(chat_lista, list):
                chat_lista = []
            for m in chat_lista:
                if m.get("kuldo") == "szerelo":
                    st.info(f"🔧 **Te ({m.get('ido', '')}):** {m.get('szoveg', '')}")
                else:
                    st.warning(f"👤 **{u.get('nev', 'Ügyfél')} ({m.get('ido', '')}):** {m.get('szoveg', '')}")

            c_inp, c_btn, c_del = st.columns([3, 1, 1])
            uj_msg = c_inp.text_input("Üzenet írása...", key=f"chat_in_{bid}", label_visibility="collapsed")
            if c_btn.button("📤 Küldés", use_container_width=True, key=f"chat_send_{bid}") and uj_msg.strip():
                chat_lista.append({"kuldo": "szerelo", "ido": datetime.now().strftime("%H:%M"), "szoveg": uj_msg.strip()})
                _sb_put_json(sb, f"sos_bejovo/{bid}/chat.json", chat_lista)
                ugy_url = cf.get("ugyfel_app_url", "").strip()
                if ugy_url:
                    sep = "&" if "?" in ugy_url else "?"
                    ugy_url = f"{ugy_url}{sep}bejovo_id={bid}"
                _push_kuld(f"cl_aquapipe_ugyfel_{bid}", "Üzenet a szerelőtől (CL-AquaPipe)", uj_msg.strip(), ugy_url)
                st.rerun()

            if c_del.button("🗑️ Törlés", use_container_width=True, key=f"del_sos_{bid}"):
                torlendo = [f"sos_bejovo/{bid}/adatcsomag.json", f"sos_bejovo/{bid}/chat.json"]
                if csomag.get("alairas_utvonal"):
                    torlendo.append(csomag["alairas_utvonal"])
                if csomag.get("pdf_utvonal"):
                    torlendo.append(csomag["pdf_utvonal"])
                for fk in fotok:
                    if fk.get("utvonal"):
                        torlendo.append(fk["utvonal"])
                _sb_del_files(sb, torlendo)
                idx = [x for x in idx if x.get("bejovo_id") != bid]
                _sb_put_json(sb, "rendszer/sos_bejovo_index.json", idx)
                st.rerun()

def oldal_bovites(hely_id, sb=None):
    pass

def futtatas(sb=None):
    render_beerkezett_sos_ablak(sb)
