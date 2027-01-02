import os, re, base64, uuid, streamlit as st
from datetime import datetime
import types
motor = types.ModuleType("mernoki_ai_pro_motor")
exec(open("mernoki_ai_pro_motor.py", encoding="utf-8").read(), motor.__dict__)

CEL_HELYEK = ['ai_diagnosztika']

def _szep_valasz(szoveg):
    tiszta = re.sub(r'```(?:json)?.*?```', '', szoveg, flags=re.DOTALL).strip()
    html_txt = tiszta.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('\n', '<br>')
    html_txt = re.sub(r'\*\*(.+?)\*\*', r'<b style="color:#000000 !important;font-weight:800;">\1</b>', html_txt)
    html_txt = re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)', r'<a href="\2" target="_blank" style="color:#0D2B5B !important;font-weight:700;text-decoration:underline;">🔗 \1</a>', html_txt)
    st.markdown(f"<div style='background:#FFFFFF !important;background-color:#FFFFFF !important;color:#000000 !important;padding:24px 28px !important;border-radius:14px !important;border:3px solid #D4AF37 !important;box-shadow:0 8px 24px rgba(0,0,0,0.5) !important;font-size:19px !important;line-height:1.68 !important;font-family:Segoe UI,Arial,sans-serif !important;margin:12px 0 !important;'><div style='color:#0D2B5B !important;font-weight:800 !important;font-size:20px !important;border-bottom:2px solid #D4AF37 !important;padding-bottom:6px !important;margin-bottom:12px !important;'>🧠 MÉRNÖKI SZAKÉRTŐ AI</div><div style='color:#000000 !important;'>{html_txt}</div></div>", unsafe_allow_html=True)
def futtatas(sb=None):
    if 'maip_chat_id' not in st.session_state: st.session_state['maip_chat_id'] = str(uuid.uuid4())[:8]
    cfg = motor.cfg_betolt()
    m_op = ['gemini-2.5-flash', 'gemini-2.5-pro', 'gemini-2.0-flash', 'gemini-3.5-flash-lite']
    akt_m = cfg.get('modell', 'gemini-3.5-flash-lite')
    if akt_m not in m_op: akt_m = 'gemini-3.5-flash-lite'
    t1, t2, t3 = st.columns([2.2, 1.3, 1])
    t1.markdown("<div class='kartya-doboz' style='padding:10px 16px;'><h3 style='color:#D4AF37;margin:0;'>🧠 Mérnöki AI Pro — Mindentudó Szakértő Asszisztens</h3><p style='margin:2px 0 0 0;font-size:12px;'>Hangbevitel • Kép/Videó/PDF elemzés • Tervrajz generálás • Online termék- és piaci árkereső</p></div>", unsafe_allow_html=True)
    archiv = motor.chat_archiv_betolt()
    arch_op = ['🆕 Aktuális / Új beszélgetés'] + [f"{a.get('datum','')} — {a.get('cim','')} [{a.get('id','')}]" for a in archiv]
    val_arch = t2.selectbox('📜 Korábbi beszélgetések:', arch_op, key='maip_arch_sel')
    if val_arch != '🆕 Aktuális / Új beszélgetés':
        m_id = re.search(r'\[([^\]]+)\]$', val_arch)
        if m_id and st.session_state.get('maip_chat_id') != m_id.group(1):
            for a in archiv:
                if a.get('id') == m_id.group(1):
                    st.session_state['maip_chat_id'] = a['id']
                    st.session_state['maip_chat'] = a.get('uzenetek', [])
                    st.session_state['maip_eredmeny'] = a.get('eredmeny', '')
                    st.session_state['maip_forrasok'] = a.get('forrasok', [])
                    st.rerun()
    if t3.button('🗑️ Új beszélgetés', use_container_width=True, key='maip_clr'):
        for k in ['maip_eredmeny', 'maip_forrasok', 'maip_chat']: st.session_state.pop(k, None)
        st.session_state['maip_chat_id'] = str(uuid.uuid4())[:8]; st.rerun()
    with st.expander('🔑 Google Gemini API Kulcs és Modell Beállítása', expanded=not bool(cfg.get('api_key'))):
        c1, c2, c3 = st.columns([2.5, 1.5, 1])
        k_in = c1.text_input('Google AI Studio API kulcs:', value=cfg.get('api_key', ''), type='password', key='maip_key')
        m_in = c2.selectbox('Mérnöki modell:', m_op, index=m_op.index(akt_m), key='maip_mod')
        if c3.button('💾 Mentés', use_container_width=True, key='maip_sav'):
            motor.cfg_ment({'api_key': k_in.strip(), 'modell': m_in}); st.success('✅ Elmentve!'); st.rerun()
    if not cfg.get('api_key'): st.warning('⚠️ Add meg a Google AI Studio API kulcsodat fenn!'); return
    with st.expander('📎 Univerzális Fájl-, Fotó-, Videó-, Dokumentum- és Hangfeltöltés', expanded=True):
        u1, u2 = st.columns([2.4, 1])
        pdfek = u1.file_uploader('📂 Bármilyen fájl feltöltése (Fotó, Videó, PDF, Word, Excel, CSV, TXT, JSON, DXF, Hang...):', accept_multiple_files=True, key='maip_any_files')
        kepek, videok = [], []
        hang_up = u2.audio_input('🎙️ Élő hangüzenet:', key='maip_aud') if hasattr(st, 'audio_input') else None
        if pdfek:
            st.caption(f'✅ Csatolva ({len(pdfek)} fájl): ' + ', '.join(x.name for x in pdfek))
            img_preview = [x for x in pdfek if (x.type or '').startswith('image/') or x.name.lower().endswith(('.jpg','.jpeg','.png','.webp'))]
            if img_preview:
                cols = st.columns(min(len(img_preview), 4))
                for idx, kp in enumerate(img_preview[:4]): cols[idx].image(kp, caption=kp.name, use_container_width=True)
    chat_doboz = st.container(height=540, border=True)
    with chat_doboz:
        if not st.session_state.get('maip_chat'):
            st.markdown("<div style='background:#FFFFFF !important;color:#000000 !important;padding:24px;border-radius:12px;border-left:6px solid #D4AF37;font-size:19px;'>👋 <b>Szia! A CL-AquaPipe Mérnöki AI Asszisztens vagyok.</b><br><br>Írj be bátran bármilyen műszaki kérdést, keress rá konkrét épületgépészeti anyagra vagy piaci árra, diktálj hangüzenetet, tölts fel helyszíni fotót/videót/PDF-et, vagy kattints a <b>🎨 Rajz / Vázlat generálása</b> gombra!</div>", unsafe_allow_html=True)
        else:
            for uz in st.session_state['maip_chat']:
                if uz['role'] == 'user':
                    st.markdown(f"<div style='background:#F1F5F9 !important;color:#000000 !important;padding:15px 22px !important;border-radius:12px !important;border-left:6px solid #0D2B5B !important;font-size:19px !important;font-weight:700 !important;margin:10px 0 !important;'>👷 TE: {uz['text']}</div>", unsafe_allow_html=True)
                elif uz.get('img_b64'):
                    st.image(base64.b64decode(uz['img_b64']), caption=uz.get('text', 'Generált műszaki rajz / vázlat'), use_container_width=True)
                else: _szep_valasz(uz['text'])
            if st.session_state.get('maip_forrasok'):
                with st.expander('🌐 Élő online források és termékhivatkozások'):
                    for cim, link in st.session_state['maip_forrasok']: st.markdown(f'- [{cim}]({link})')
            tet = motor.tetelek_kinyerese(st.session_state.get('maip_eredmeny', ''))
            if tet:
                st.markdown("<div style='background:#FFFFFF !important;color:#000000 !important;padding:12px 18px !important;border-radius:10px !important;border-left:6px solid #D4AF37 !important;font-size:18px !important;font-weight:800 !important;margin-top:12px !important;'>📦 KALKULÁLT TÉTELLISTA (SAJÁT + ÉLŐ PIACKÉPES ÁRAK)</div>", unsafe_allow_html=True)
                st.dataframe(tet, use_container_width=True, hide_index=True)
    b1, b2, b3, b4, b5 = st.columns(5)
    if b1.button('🎨 Rajz / Vázlat generálása', use_container_width=True, key='maip_draw'):
        tema = st.session_state['maip_chat'][-1]['text'] if st.session_state.get('maip_chat') else 'Épületgépészeti csővezetéki kapcsolási rajz'
        with st.spinner('🎨 Műszaki rajz / kapcsolási vázlat generálása...'):
            try:
                img_b = motor.muszaki_rajz_generalas(cfg['api_key'], tema[:400])
                b64_s = base64.b64encode(img_b).decode('ascii')
                st.session_state.setdefault('maip_chat', []).append({'role': 'model', 'text': f'Generált műszaki vázlat: {tema[:80]}', 'img_b64': b64_s})
                motor.chat_archiv_ment(st.session_state['maip_chat_id'], tema[:70], st.session_state['maip_chat'], st.session_state.get('maip_eredmeny',''), st.session_state.get('maip_forrasok',[]))
                st.rerun()
            except Exception as e: st.error(f'⚠️ {e}')
    if b2.button('🧠 Mentés Tudástárba', use_container_width=True, key='maip_learn') and st.session_state.get('maip_eredmeny'):
        l = motor.tudas_betolt()
        cim_t = st.session_state['maip_chat'][0]['text'][:80] if st.session_state.get('maip_chat') else 'Mérnöki megoldás'
        l.append({'datum': datetime.now().strftime('%Y-%m-%d %H:%M'), 'rendszer': 'Mérnöki AI Pro', 'cim': cim_t, 'megoldas': st.session_state['maip_eredmeny'][:2500]})
        motor.tudas_ment(l); st.success('✅ Mentve!')
    tet_akt = motor.tetelek_kinyerese(st.session_state.get('maip_eredmeny', ''))
    if b3.button(f'📋 Új Projektbe ({len(tet_akt)})', use_container_width=True, key='maip_p') and tet_akt:
        st.session_state['elotoltott_tetelek'] = tet_akt; st.session_state.pop('proj_uj', None); st.session_state['aktiv_oldal'] = 'uj_projekt'; st.rerun()
    if b4.button(f'🚨 SOS Munkalapba ({len(tet_akt)})', use_container_width=True, key='maip_s') and tet_akt:
        st.session_state['elotoltott_tetelek'] = tet_akt; st.session_state.pop('sos_uj', None); st.session_state['aktiv_oldal'] = 'sos_munka'; st.rerun()
    if b5.button('🛡️ Rendszer-Audit', use_container_width=True, key='maip_audit_btn'):
        st.session_state['maip_gyors_kerdes'] = 'Futtass teljes körű, atomi szintű műszaki, pénzügyi és hatályos magyar jogi / fogyasztóvédelmi auditot a teljes CL-AquaPipe programról, a varázslók folyamatairól, a díjszabásról és a dokumentumsablonokról!'

    with st.expander('🗺️ Azonnali Google Maps Útvonaltervező (Székhelyről indulva)', expanded=True):
        import urllib.parse, json as _js
        _prof = _js.loads(open('vallalkozoi_profil.json', encoding='utf-8').read()) if os.path.exists('vallalkozoi_profil.json') else {}
        _orig = _prof.get('cim', '2545 Dunaalmás, Hunyadi út 29.')
        _ugyf = _js.loads(open('ugyfelek_helyi.json', encoding='utf-8').read()) if os.path.exists('ugyfelek_helyi.json') else []
        _u_op = ['(Egyedi cím megadása lent)'] + [f"{x.get('nev','')} — {x.get('irsz','')} {x.get('varos','')}, {x.get('utca','')}" for x in _ugyf if isinstance(x, dict)]
        gm0, gm1, gm2 = st.columns([1.6, 1.8, 1])
        gm_sel = gm0.selectbox('Rögzített ügyfél címe:', _u_op, key='maip_gm_v4_sel')
        alap_cel = gm_sel.split(' — ', 1)[1] if ' — ' in gm_sel else ''
        gm_cel = gm1.text_input('Célállomás cím:', value=alap_cel, placeholder='Pl.: 2800 Tatabánya, Fő tér 1.', key=f'maip_gm_v5_{hash(alap_cel)}')
        cel_vegso = gm_cel.strip() or alap_cel.strip()
        if cel_vegso:
            gm_url = f"https://google.com/maps/dir/?api=1{chr(38)}origin={urllib.parse.quote(_orig)}{chr(38)}destination={urllib.parse.quote(cel_vegso)}"
            gm2.link_button('🧭 Útvonal megnyitása', gm_url, use_container_width=True)
        else:
            gm2.link_button('🗺️ Google Maps', 'https://google.com/maps', use_container_width=True)
    uq = st.chat_input('Írj ide bármit (műszaki kérdés, anyagkeresés, piaci ár, vagy küldd el a feltöltött fotót/hangot)...', key='maip_chat_in')

    uq = st.session_state.pop('maip_gyors_kerdes', None) or uq
    if uq:
        hang_b = hang_up.getvalue() if hang_up is not None else None
        with st.spinner('🧠 Mérnöki elemzés, piaci ár- és szabványellenőrzés...'):
            try:
                uv, uf = motor.mernoki_elemzes_futtat(cfg['api_key'], m_in, uq, kepek, videok, pdfek, hang_b, elozmenyek=st.session_state.get('maip_chat', []))
                st.session_state.setdefault('maip_chat', []).extend([{'role': 'user', 'text': uq}, {'role': 'model', 'text': uv}])
                st.session_state['maip_eredmeny'] = uv
                if uf: st.session_state['maip_forrasok'] = uf
                cim_ment = st.session_state['maip_chat'][0]['text'][:70]
                motor.chat_archiv_ment(st.session_state['maip_chat_id'], cim_ment, st.session_state['maip_chat'], uv, st.session_state.get('maip_forrasok', []))
                st.rerun()
            except Exception as e: st.error(f'❌ Hiba: {e}')

def oldal_bovites(hely_id, sb=None):
    if hely_id == 'ai_diagnosztika': futtatas(sb)
