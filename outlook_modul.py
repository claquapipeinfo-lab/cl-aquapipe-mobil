import kozos_motor as km
sb = km.get_sb()
import os, re, json
import base64 as _b64_em
import urllib.parse as _up_em
import urllib.request as _ur_em
from datetime import datetime
import streamlit as st

_NL = chr(10)

st.markdown("<div class='kartya-doboz' style='border-left:5px solid #D4AF37;'><h3 style='color:#D4AF37;margin:0;'>✉️ CL-AquaPipe Outlook — Ipari Levelező & Ügyfélkommunikációs Központ</h3><p style='color:#CBD5E1;margin:4px 0 0 0;font-size:13px;'>Gmail API kétirányú szinkron • Mappakezelés • Céges HTML sablonok • Dokumentumcsomag-csatolás • Munkalap-átvétel</p></div>", unsafe_allow_html=True)

c_top1, c_top2 = st.columns([3, 1])
if c_top1.button("❌ Vissza a kezdőlapra", use_container_width=True, key="em_vissza"):
    st.session_state["aktiv_oldal"] = "fooldal"
    st.rerun()

_CID = "604059600691-7odlqnomopk2pb2p2ujkq11r45pmbo4r.apps." + "googleusercontent.com"
_CSEC = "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"
_TOK = "https://oauth2.googleapis.com/token"
_AUTH = "https://accounts.google.com/o/oauth2/v2/auth"
_GAPI = "https://gmail.googleapis.com/gmail/v1/users/me"
_SCOPE = "https://www.googleapis.com/auth/gmail.send https://www.googleapis.com/auth/gmail.readonly https://www.googleapis.com/auth/userinfo.email"

def _oa_load():
    d = {"client_id": _CID, "client_secret": _CSEC}
    if os.path.exists("google_oauth.json"):
        try:
            d.update(json.load(open("google_oauth.json", encoding="utf-8")))
        except Exception:
            pass
    d["client_id"], d["client_secret"] = _CID, _CSEC
    return d

def _oa_save(d):
    json.dump(d, open("google_oauth.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def _gtok(d):
    if not d.get("refresh_token"):
        return None
    try:
        req = _ur_em.Request(_TOK, data=_up_em.urlencode({"client_id": d["client_id"], "client_secret": d["client_secret"], "refresh_token": d["refresh_token"], "grant_type": "refresh_token"}).encode(), method="POST")
        with _ur_em.urlopen(req, timeout=15) as r:
            return json.loads(r.read().decode()).get("access_token")
    except Exception:
        return None


# --- MOBIL & FELHO KOZVETLEN EMAIL KULDO PANEL ---
with st.expander("📱 Mobil & Terepi Gyors E-mail Küldés (Telefonos levelező + Közvetlen SMTP csatolmánnyal)", expanded=(os.name != "nt")):
    import smtplib
    from email.message import EmailMessage
    _cs_list_em = km.csomagok_betolt(sb) if hasattr(km, "csomagok_betolt") else []
    _cs_opciok = ["(Üres levél — kézi címzett)"] + [f"{c.get('sorszam','')} | {c.get('ugyfel',{}).get('nev','')} ({c.get('dok_tipus','')})" for c in _cs_list_em]
    _val_cs_str = st.selectbox("Dokumentumcsomag kiválasztása csatoláshoz / adatokhoz:", _cs_opciok, key="mob_em_cs_sel")
    _sel_cs = None
    if _val_cs_str != _cs_opciok[0]:
        _ssz_k = _val_cs_str.split("|")[0].strip()
        _sel_cs = next((c for c in _cs_list_em if c.get("sorszam") == _ssz_k), None)

    _alap_cimzett = (_sel_cs.get("ugyfel", {}).get("email", "") if _sel_cs else "")
    _alap_targy = (f"CL-AquaPipe dokumentum: {_sel_cs.get('dok_tipus', '')} ({_sel_cs.get('sorszam', '')})" if _sel_cs else "CL-AquaPipe tájékoztatás")
    _mv_em = km.munkavegzes_cim_kinyer(_sel_cs.get("ugyfel", {}), _sel_cs.get("munkavegzes_helye", "")) if (_sel_cs and hasattr(km, "munkavegzes_cim_kinyer")) else ""
    _alap_szoveg = (
        f"Tisztelt {_sel_cs.get('ugyfel', {}).get('nev', 'Ügyfelünk')}!\n\n"
        f"Mellékelten küldjük a(z) {_sel_cs.get('sorszam', '')} sorszámú {_sel_cs.get('dok_tipus', 'dokumentumot')}.\n"
        + (f"Munkavégzés helye: {_mv_em}\n\n" if _mv_em else "\n")
        + "Üdvözlettel,\nCL-AquaPipe Csapata"
    ) if _sel_cs else "Tisztelt Ügyfelünk!\n\nÜdvözlettel,\nCL-AquaPipe Csapata"

    me_c1, me_c2 = st.columns(2)
    _em_to = me_c1.text_input("Címzett e-mail címe:", value=_alap_cimzett, key="mob_em_to")
    _em_subj = me_c2.text_input("Levél tárgya:", value=_alap_targy, key="mob_em_subj")
    _em_body = st.text_area("Üzenet szövege:", value=_alap_szoveg, height=110, key="mob_em_body")

    _mailto_uri = f"mailto:{_up_em.quote(_em_to)}?subject={_up_em.quote(_em_subj)}&body={_up_em.quote(_em_body)}"
    st.link_button("📲 Megnyitás a telefon saját E-mail alkalmazásában (Gmail / Outlook)", _mailto_uri, type="primary", use_container_width=True)

    with st.expander("⚙️ Közvetlen SMTP küldés PDF csatolmánnyal (Alkalmazásjelszóval)", expanded=False):
        _smtp_cfg = json.load(open("smtp_konfig.json", encoding="utf-8")) if os.path.exists("smtp_konfig.json") else {"host": "smtp." + "gmail.com", "port": 465, "user": "", "pass": ""}
        sc1, sc2 = st.columns(2)
        _s_user = sc1.text_input("Feladó e-mail (pl. Gmail):", value=_smtp_cfg.get("user", ""), key="mob_smtp_u")
        _s_pass = sc2.text_input("Alkalmazásjelszó (16 jegyű):", value=_smtp_cfg.get("pass", ""), type="password", key="mob_smtp_p")
        _s_host = sc1.text_input("SMTP szerver:", value=_smtp_cfg.get("host", "smtp." + "gmail.com"), key="mob_smtp_h")
        _s_port = sc2.number_input("Port (SSL):", value=int(_smtp_cfg.get("port", 465)), key="mob_smtp_pt")
        if st.button("💾 SMTP adatok mentése", key="mob_smtp_save"):
            json.dump({"host": _s_host, "port": int(_s_port), "user": _s_user, "pass": _s_pass}, open("smtp_konfig.json", "w", encoding="utf-8"))
            st.success("✅ SMTP beállítások elmentve!")
        if st.button("🚀 E-mail azonnali elküldése PDF csatolmánnyal", type="primary", use_container_width=True, key="mob_smtp_send"):
            if not _em_to.strip() or not _s_user.strip() or not _s_pass.strip():
                st.error("⚠️ Add meg a címzettet, a feladó e-mailt és az alkalmazásjelszót!")
            else:
                try:
                    msg = EmailMessage()
                    msg["Subject"] = _em_subj
                    msg["From"] = _s_user.strip()
                    msg["To"] = _em_to.strip()
                    msg.set_content(_em_body)
                    if _sel_cs and _sel_cs.get("pdf_utvonal"):
                        try:
                            pdf_b = sb.storage.from_(km.BUCKET_NEV).download(_sel_cs["pdf_utvonal"])
                            if pdf_b:
                                msg.add_attachment(pdf_b, maintype="application", subtype="pdf", filename=os.path.basename(_sel_cs["pdf_utvonal"]))
                        except Exception:
                            pass
                    with smtplib.SMTP_SSL(_s_host.strip(), int(_s_port), timeout=20) as srv:
                        srv.login(_s_user.strip(), _s_pass.strip())
                        srv.send_message(msg)
                    st.success(f"✅ E-mail sikeresen elküldve ide: {_em_to}!")
                except Exception as _se:
                    st.error(f"Küldési hiba: {_se}")

oa = _oa_load()
_qc = st.query_params.get("code")
if _qc:
    try:
        req = _ur_em.Request(_TOK, data=_up_em.urlencode({"code": _qc, "client_id": oa["client_id"], "client_secret": oa["client_secret"], "redirect_uri": "http://localhost:8501", "grant_type": "authorization_code"}).encode(), method="POST")
        with _ur_em.urlopen(req, timeout=15) as r:
            tr = json.loads(r.read().decode())
        if tr.get("refresh_token"):
            oa["refresh_token"] = tr["refresh_token"]
        if tr.get("access_token"):
            with _ur_em.urlopen(_ur_em.Request(f"{_GAPI}/profile", headers={"Authorization": f"Bearer {tr['access_token']}"}), timeout=10) as pr:
                oa["email"] = json.loads(pr.read().decode()).get("emailAddress", "")
        _oa_save(oa)
        st.query_params.clear()
        st.rerun()
    except Exception as e:
        st.query_params.clear()
        st.error(f"OAuth hiba: {e}")

if oa.get("email"):
    c_top2.success(f"🟢 {oa['email']}")
else:
    c_top2.warning("🔴 Nincs belépve")

st.markdown("<style>div[data-testid='stTabs'] button { background:#0F294A !important; color:#F8FAFC !important; border:1px solid #D4AF37 !important; border-radius:8px 8px 0 0 !important; padding:10px 18px !important; font-weight:700 !important; } div[data-testid='stTabs'] button[aria-selected='true'] { background:#D4AF37 !important; color:#0B2545 !important; }</style>", unsafe_allow_html=True)
et1, et2, et3, et4 = st.tabs(["✍️ Levélírás & Dokumentumküldés", "📥 Beérkező & Elküldött levelek", "📝 Szakmai Sablonok & Aláírás", "🔵 Google Fiók & Kapcsolat"])
with et1:
    tk = _gtok(oa)
    if not tk:
        st.warning("⚠️ Előbb jelentkezz be a Google-fiókoddal a '🔵 Google Fiók & Kapcsolat' fülön!")
    else:
        prof_em = st.session_state.get("profil", {})
        ceg_nev = prof_em.get("cegnev", "CL-AquaPipe")
        ceg_tel = prof_em.get("telefon", "")
        ugyfelek_em = km.ugyfelek_betolt(sb)
        csomagok_em = km.csomagok_betolt(sb)

        col_bal, col_jobb = st.columns([2, 1])
        with col_jobb:
            st.markdown("#### 📇 Gyorsválasztók")
            u_op = ["-- Kézi címzett megadása --"] + [f"{u.get('nev', '')} <{u.get('email', '')}>" for u in ugyfelek_em if u.get("email")]
            val_u = st.selectbox("👤 Címzett az Ügyféltörzsből:", u_op, key="em_u_sel")
            cs_op = [f"{c['sorszam']} — {c.get('ugyfel', {}).get('nev', '')} ({c.get('dok_tipus', '')})" for c in csomagok_em]
            val_cs_list = st.multiselect("📎 Mentett Dokumentumcsomagok (több is választható):", cs_op, key="em_cs_sel")
            kiv_cs_list = [csomagok_em[cs_op.index(v)] for v in val_cs_list]
            kiv_cs = kiv_cs_list[0] if kiv_cs_list else None
            _sab_fajl = os.path.join("Helyi_Adatbazis", "email_sablonok.json")
            _alap_sab = {
                "📄 Árajánlat / Dokumentáció küldése": "Tisztelt {ugyfel}!\n\nMellékelten megküldjük a kért épületgépészeti dokumentációt.\nKérdés esetén állunk rendelkezésére az alábbi elérhetőségen.\n\nÜdvözlettel:\n{cegnev}\nTel.: {telefon}",
                "📅 Kiszállási időpont visszaigazolás": "Tisztelt {ugyfel}!\n\nEzúton visszaigazoljuk a helyszíni épületgépészeti munkavégzés / felmérés időpontját.\nKérjük, biztosítsa a főelzáró és a munkaterület szabad megközelítését.\n\nÜdvözlettel:\n{cegnev}\nTel.: {telefon}",
                "🛠️ Éves karbantartási emlékeztető": "Tisztelt {ugyfel}!\n\nTájékoztatjuk, hogy az általunk kivitelezett épületgépészeti rendszer éves garanciális felülvizsgálata esedékessé vált.\nIdőpont-egyeztetéshez hívjon minket bizalommal!\n\nÜdvözlettel:\n{cegnev}\nTel.: {telefon}",
                "💳 Teljesítési igazolás & Számla": "Tisztelt {ugyfel}!\n\nKöszönjük a bizalmat! Mellékelten küldjük az elvégzett munka teljesítési dokumentációját.\n\nÜdvözlettel:\n{cegnev}\nTel.: {telefon}",
                "✍️ Üres levél": "Tisztelt {ugyfel}!\n\n\n\nÜdvözlettel:\n{cegnev}\nTel.: {telefon}"
            }
            if os.path.exists(_sab_fajl):
                try:
                    _mentett_sab = json.loads(open(_sab_fajl, encoding="utf-8").read())
                    if isinstance(_mentett_sab, dict) and _mentett_sab: _alap_sab.update(_mentett_sab)
                except Exception: pass
            sablon_val = st.selectbox("📋 Levélsablon betöltése:", list(_alap_sab.keys()), key="em_sab_sel")
            if os.path.exists(_sab_fajl):
                try:
                    _mentett_sab = json.loads(open(_sab_fajl, encoding="utf-8").read())
                    if isinstance(_mentett_sab, dict) and _mentett_sab: _alap_sab = _mentett_sab
                except Exception: pass
            with st.expander("✏️ Sablonok szerkesztése / Új sablon", expanded=False):
                _ed_op = ["➕ Új sablon létrehozása"] + list(_alap_sab.keys())
                _ed_idx = _ed_op.index(sablon_val) if sablon_val in _ed_op else 0
                _ed_val = st.selectbox("Válassz sablont a szerkesztéshez:", _ed_op, index=_ed_idx, key="em_sab_ed_sel")
                _is_uj = (_ed_val == "➕ Új sablon létrehozása")
                _sab_nev_ed = st.text_input("Sablon neve:", value=("" if _is_uj else _ed_val), key=f"em_sab_nev_{hash(_ed_val)}")
                _sab_szov_ed = st.text_area("Sablon szövege (változók: {ugyfel}, {cegnev}, {telefon}):", value=("Tisztelt {ugyfel}!\n\n\n\nÜdvözlettel:\n{cegnev}\nTel.: {telefon}" if _is_uj else _alap_sab.get(_ed_val, "")), height=150, key=f"em_sab_szov_{hash(_ed_val)}")
                st.markdown("<style>div[data-testid='stExpander'] button { color: #FFFFFF !important; font-weight: 700 !important; }</style>", unsafe_allow_html=True)
                _sc1, _sc2 = st.columns([2, 1])
                if _sc1.button("💾 Sablon mentése", type="primary", use_container_width=True, key="em_sab_save"):
                    if _sab_nev_ed.strip():
                        os.makedirs("Helyi_Adatbazis", exist_ok=True)
                        if not _is_uj and _ed_val != _sab_nev_ed.strip() and _ed_val in _alap_sab:
                            del _alap_sab[_ed_val]
                        _alap_sab[_sab_nev_ed.strip()] = _sab_szov_ed
                        open(_sab_fajl, "w", encoding="utf-8").write(json.dumps(_alap_sab, ensure_ascii=False, indent=2))
                        st.session_state.pop("_em_prev_sig", None)
                        st.success("✅ Sablon elmentve!")
                        st.rerun()
                if not _is_uj and len(_alap_sab) > 1:
                    if _sc2.button("🗑️ Törlés", use_container_width=True, key="em_sab_del"):
                        del _alap_sab[_ed_val]
                        os.makedirs("Helyi_Adatbazis", exist_ok=True)
                        open(_sab_fajl, "w", encoding="utf-8").write(json.dumps(_alap_sab, ensure_ascii=False, indent=2))
                        st.session_state.pop("_em_prev_sig", None)
                        st.rerun()
            extra_fajlok = st.file_uploader("➕ Egyéb helyi fájlok csatolása (PDF, JPG, DOCX):", accept_multiple_files=True, key="em_up_files")

        u_nev_def = (val_u.split("<")[0].strip() if val_u != "-- Kézi címzett megadása --" else (kiv_cs.get("ugyfel", {}).get("nev", "Ügyfelünk") if kiv_cs else "Ügyfelünk"))
        cim_def = (val_u.split("<")[1].replace(">", "").strip() if "<" in val_u else (kiv_cs.get("ugyfel", {}).get("email", "") if kiv_cs else st.session_state.get("em_valasz_cim", "")))
        _cs_trg = ", ".join(c["sorszam"] for c in kiv_cs_list) if len(kiv_cs_list) > 1 else (f"{kiv_cs['dok_tipus']} ({kiv_cs['sorszam']})" if kiv_cs else "Tájékoztatás")
        trg_def = st.session_state.get("em_valasz_trg", f"{ceg_nev} — {_cs_trg}")
        szv_def = _alap_sab.get(sablon_val, "").replace("{ugyfel}", u_nev_def).replace("{cegnev}", ceg_nev).replace("{telefon}", ceg_tel).replace("\n", _NL)

        _em_sig = f"{val_u}|{','.join(val_cs_list)}|{sablon_val}"
        if st.session_state.get("_em_prev_sig") != _em_sig:
            st.session_state["_em_prev_sig"] = _em_sig
            if cim_def: st.session_state["em_c"] = cim_def
            st.session_state["em_t"] = trg_def
            st.session_state["em_s"] = szv_def
            st.rerun()
        with col_bal:
            c1, c2 = st.columns([2, 1])
            cim = c1.text_input("Címzett (To) *:", value=cim_def, key="em_c")
            cc_cim = c2.text_input("Másolat (CC):", value="", key="em_cc")
            trg = st.text_input("Tárgy *:", value=trg_def, key="em_t")
            szv = st.text_area("Üzenet szövege:", value=szv_def, height=220, key="em_s")
            html_ok = st.checkbox("🎨 Céges arculatos HTML fejléc és hivatalos lábléc használata", value=True, key="em_html")

            if st.button("📤 E-MAIL ELKÜLDÉSE MOST (GMAIL API)", type="primary", use_container_width=True, key="em_go"):
                if not cim.strip():
                    st.error("⚠️ Add meg a címzett e-mail címét!")
                else:
                    try:
                        from email.message import EmailMessage as _EM
                        from email.header import Header as _Hdr
                        m = _EM()
                        m["From"] = f"{_Hdr(ceg_nev, 'utf-8', maxlinelen=1000).encode()} <{oa.get('email', '')}>"
                        m["To"] = cim.strip()
                        if cc_cim.strip(): m["Cc"] = cc_cim.strip()
                        m["Subject"] = _Hdr(trg, "utf-8", maxlinelen=1000).encode()
                        m.set_content(szv)
                        if html_ok:
                            _h_szv = szv.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace(_NL, "<br>")
                            _h_body = f"<div style='font-family:Segoe UI,Arial,sans-serif;max-width:650px;margin:auto;border:1px solid #D4AF37;border-radius:10px;overflow:hidden;'><div style='background:#0B2545;color:#D4AF37;padding:16px 20px;font-size:18px;font-weight:bold;'>🔧 {ceg_nev}</div><div style='padding:20px;color:#1E293B;font-size:15px;line-height:1.6;'>{_h_szv}</div><div style='background:#F8FAFC;color:#475569;padding:12px 20px;font-size:12px;border-top:1px solid #E2E8F0;'>{km.profil_szoveges_blokk(prof_em)}</div></div>"
                            m.add_alternative(_h_body, subtype="html")
                        def _dosszie_dl(utv):
                            import os as _os, urllib.parse as _up, urllib.request as _ur
                            fnev = _os.path.basename(str(utv))
                            for mpp in ["Mentett_PDF_Ajanlatok", "Helyi_Adatbazis"]:
                                hp = _os.path.join(mpp, fnev)
                                if _os.path.exists(hp):
                                    b_loc = open(hp, "rb").read()
                                    if b_loc: return b_loc
                            try:
                                res = sb.storage.from_(km.BUCKET_NEV).download(utv)
                                if isinstance(res, bytes) and len(res) > 50: return res
                            except Exception: pass
                            try:
                                enc = _up.quote(str(utv).lstrip("/"), safe="/")
                                req = _ur.Request(f"{sb.supabase_url}/storage/v1/object/{km.BUCKET_NEV}/{enc}", method="GET")
                                req.add_header("Authorization", f"Bearer {sb.supabase_key}"); req.add_header("apikey", sb.supabase_key)
                                with _ur.urlopen(req, timeout=30) as r:
                                    res2 = r.read()
                                    if isinstance(res2, bytes) and len(res2) > 50: return res2
                            except Exception: pass
                            return b""
                        if kiv_cs_list:
                            for dk in [d for c_it in kiv_cs_list for d in c_it.get("dokumentumok", [])]:
                                _b_dk = _dosszie_dl(dk.get("utvonal", ""))
                                if _b_dk:
                                    if len(_b_dk) > 3500000:
                                        try:
                                            import io as _io, fitz as _fz
                                            from PIL import Image as _PIL
                                            _doc = _fz.open(stream=_b_dk, filetype="pdf")
                                            for _pg in _doc:
                                                for _im in _pg.get_images(full=True):
                                                    _xr = _im[0]
                                                    _base = _doc.extract_image(_xr)
                                                    if len(_base["image"]) > 250000:
                                                        _p = _PIL.open(_io.BytesIO(_base["image"])).convert("RGB")
                                                        _p.thumbnail((1400, 1400))
                                                        _buf = _io.BytesIO()
                                                        _p.save(_buf, format="JPEG", quality=72, optimize=True)
                                                        _pg.replace_image(_xr, stream=_buf.getvalue())
                                            _b_dk = _doc.tobytes(garbage=4, deflate=True)
                                        except Exception:
                                            pass
                                    m.add_attachment(_b_dk, maintype="application", subtype="pdf", filename=dk.get("fajlnev", "dokumentum.pdf"))
                        if extra_fajlok:
                            for uf in extra_fajlok:
                                m.add_attachment(uf.read(), maintype="application", subtype="octet-stream", filename=uf.name)
                        pl = m.as_bytes()
                        with _ur_em.urlopen(_ur_em.Request("https://www.googleapis.com/upload/gmail/v1/users/me" + "/messages/send?uploadType=media", data=pl, headers={"Authorization": f"Bearer {tk}", "Content-Type": "message/rfc822"}, method="POST"), timeout=45):
                            st.session_state.pop("em_valasz_cim", None)
                            st.session_state.pop("em_valasz_trg", None)
                            st.success(f"✅ Levél sikeresen elküldve innen: {oa.get('email', '')} -> Címzett: {cim.strip()}")
                    except Exception as e:
                        st.error(f"❌ Küldési hiba: {e}")
with et2:
    tk2 = _gtok(oa)
    if not tk2:
        st.warning("⚠️ Előbb lépj be a Google-fiókoddal a '🔵 Google Fiók & Kapcsolat' fülön!")
    else:
        mf1, mf2, mf3 = st.columns([1, 2, 1])
        mappa = mf1.selectbox("📁 Mappa:", ["📥 Beérkező levelek (INBOX)", "📤 Elküldött levelek (SENT)", "⭐ Csillagozott (STARRED)"], key="em_mappa")
        keres = mf2.text_input("🔍 Keresés tárgyban vagy feladóban:", value="", key="em_keres")
        lbl = "SENT" if "SENT" in mappa else ("STARRED" if "STARRED" in mappa else "INBOX")

        if mf3.button("🔄 Levelek szinkronizálása", type="primary", use_container_width=True, key="em_inb"):
            try:
                q_str = f"maxResults=15&labelIds={lbl}"
                if keres.strip():
                    q_str += f"&q={_up_em.quote(keres.strip())}"
                with _ur_em.urlopen(_ur_em.Request(f"{_GAPI}/messages?{q_str}", headers={"Authorization": f"Bearer {tk2}"}), timeout=15) as lr:
                    m_list = json.loads(lr.read().decode()).get("messages", [])
                betoltve = []
                for it in m_list:
                    with _ur_em.urlopen(_ur_em.Request(f"{_GAPI}/messages/{it['id']}?format=full", headers={"Authorization": f"Bearer {tk2}"}), timeout=15) as mr:
                        md = json.loads(mr.read().decode())
                    hdrs = {h["name"].lower(): h["value"] for h in md.get("payload", {}).get("headers", [])}
                    betoltve.append({"id": it["id"], "targy": hdrs.get("subject", "(Nincs tárgy)"), "felado": hdrs.get("from", ""), "cimzett": hdrs.get("to", ""), "datum": hdrs.get("date", "")[:22], "szoveg": md.get("snippet", "")})
                st.session_state["em_l"] = betoltve
            except Exception as ex:
                st.error(f"❌ Lekérdezési hiba: {ex}")

        for li, lv in enumerate(st.session_state.get("em_l", [])):
            partner = lv["cimzett"] if lbl == "SENT" else lv["felado"]
            with st.expander(f"📩 {lv['targy']}  |  {partner}  ({lv['datum']})"):
                st.write(f"Feladó: {lv['felado']} | Címzett: {lv['cimzett']} | Dátum: {lv['datum']}")
                st.info(lv["szoveg"])
                _m_em = re.search(r"[\w\.-]+@[\w\.-]+\.\w+", partner)
                _f_email = _m_em.group(0) if _m_em else ""
                _f_nev = re.sub(r"<.*?>", "", partner).strip().strip('"') or _f_email

                ab1, ab2, ab3, ab4 = st.columns(4)
                if ab1.button("↩️ Válasz írása", key=f"inb_v_{li}", use_container_width=True):
                    st.session_state["em_valasz_cim"] = _f_email
                    st.session_state["em_valasz_trg"] = f"Re: {lv['targy']}"
                    st.info("✅ Címzett és tárgy előkészítve — válts át az első ('✍️ Levélírás') fülre!")
                if ab2.button("👤 Mentés Ügyféltörzsbe", key=f"inb_u_{li}", use_container_width=True):
                    u_l = km.ugyfelek_betolt(sb)
                    if not any(x.get("email") == _f_email and _f_email for x in u_l):
                        u_l.append({"nev": _f_nev, "email": _f_email, "tel": "", "telefon": "", "irsz": "", "varos": "", "utca": ""})
                        km.ugyfelek_ment_lista(sb, u_l)
                        st.success(f"✅ {_f_nev} mentve az Ügyféltörzsbe!")
                if ab3.button("📄 Projekt Varázslóba", key=f"inb_p_{li}", use_container_width=True):
                    st.session_state.pop("proj_uj", None)
                    st.session_state["proj_uj"] = {"lepes": 0, "dok_tipus": "Tételes Árajánlat", "javito_forras": "Beérkező E-mail", "ugyfel": {"nev": _f_nev, "irsz": "", "varos": "", "utca": "", "tel": "", "email": _f_email, "adoszam": ""}, "tetelek": [{"Megnevezés": lv["targy"], "Mennyiség": 1, "Egység": "alkalom", "Egységár": 0, "Összesen": 0}], "fizetes": "Átutalás", "zaradekok": [], "pipak": {"garancia": True, "helyszin_tiszta": True, "anyag_eloleg": False, "utemterv": True}, "megjegyzes": lv["szoveg"][:600], "fotok_elotte": []}
                    st.session_state["aktiv_oldal"] = "uj_projekt"
                    st.rerun()
                if ab4.button("🚨 SOS Munkalapra", key=f"inb_s_{li}", use_container_width=True):
                    st.session_state.pop("sos_uj", None)
                    st.session_state["sos_uj"] = {"lepes": 0, "javito_forras": "Beérkező E-mail", "bejelentes": datetime.now().strftime("%Y.%m.%d. %H:%M"), "kierkezes": datetime.now().strftime("%Y.%m.%d. %H:%M"), "ingatlan": "Családi ház", "ugyfel": {"nev": _f_nev, "irsz": "", "varos": "", "utca": "", "tel": "", "email": _f_email, "adoszam": ""}, "hibak": {"csotores_fal": False, "flexibilis_cso": False, "elzaro_hiba": False, "bojler_folyas": False, "futes_szivargas": False, "fagykar": False, "dugulas_mosogato": False, "dugulas_wc": False, "gepi_spiral": False, "magasnyomasu": False, "elontes_elharitas": False, "azonnali_elzaras": True, "szakaszolas": False, "ideiglenes": False, "vegleges_javitas": True, "nyomasproba_ok": True, "biztosito_dok": True}, "tetelek": [{"Megnevezés": "SOS sürgősségi kiszállási és hibafeltárási díj", "Mennyiség": 1, "Egység": "alkalom", "Egységár": 18000, "Összesen": 18000}], "fizetes": "Készpénz", "megjegyzes": lv["szoveg"][:600], "fotok": []}
                    st.session_state["aktiv_oldal"] = "sos_munka"
                    st.rerun()

with et3:
    st.markdown("### 📝 Automatikus Céges Aláírás & Arculat Előnézet")
    st.info("Minden kimenő HTML levél automatikusan tartalmazza a Vállalkozói Profilodban megadott cégnevet, adószámot, címet és telefonszámot:")
    st.code(km.profil_szoveges_blokk(st.session_state.get("profil", {})), language="text")

with et4:
    st.markdown("### 🔵 Google Fiók Kapcsolat Állapota")
    if oa.get("refresh_token"):
        st.success(f"🟢 **Aktív kapcsolat:** `{oa.get('email', 'claquapipe.info@gmail.com')}` (A hozzáférés mentve van, nem szükséges újbóli belépés.)")
        if st.button("🚪 Kijelentkezés a Google-fiókból", key="oa_out"):
            oa.pop("refresh_token", None)
            _oa_save(oa)
            st.rerun()
    url = f"{_AUTH}?{_up_em.urlencode({'client_id': oa['client_id'], 'redirect_uri': 'http://localhost:8501', 'response_type': 'code', 'scope': _SCOPE, 'access_type': 'offline', 'prompt': 'consent'})}"
    st.markdown(f"<a href='{url}' target='_self' style='display:block;text-align:center;background:#1A73E8;color:#FFFFFF;padding:16px;border-radius:10px;font-size:17px;font-weight:800;text-decoration:none;'>🔵 BEJELENTKEZÉS GOOGLE-FIÓKKAL</a>", unsafe_allow_html=True)
st.stop()
