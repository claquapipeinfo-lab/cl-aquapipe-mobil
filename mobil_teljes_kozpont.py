# -*- coding: utf-8 -*-
import streamlit as st
import kozos_motor as km


def _csomag_valaszto(sb, key_prefix: str):
    csomagok = km.csomagok_betolt(sb)
    if not csomagok:
        st.info("Még nincs mentett adatcsomag / projekt a rendszerben.")
        return None
    opciok = {
        f"{c.get('sorszam', '')} — {c.get('ugyfel', {}).get('nev', 'Ismeretlen')} ({c.get('dok_tipus', '')})": c
        for c in csomagok
    }
    val = st.selectbox(
        "Válaszd ki az érintett adatcsomagot (projektet):",
        list(opciok.keys()),
        key=f"{key_prefix}_cs_sel",
    )
    return opciok.get(val)


def render_mobil_teljes_kozpont(sb, profil: dict):
    st.markdown("---")
    st.markdown(
        "<div style='background:rgba(11,37,69,0.95);border:2px solid #D4AF37;border-radius:12px;padding:12px;margin-top:8px;margin-bottom:8px;'>"
        "<h3 style='color:#D4AF37;margin:0;'>🏢 Teljes PC-s Rendszer (Terepi Központ)</h3>"
        "<div style='color:#FFFFFF;font-size:13px;'>Élő kétirányú kapcsolat a PC-s adatbázisokkal és minden szakmai varázslóval</div>"
        "</div>",
        unsafe_allow_html=True,
    )
    mod = st.selectbox(
        "Válassz teljes PC-s modult:",
        [
            "— Válassz modult a listából —",
            "📦 Élő Központi Raktár & Szervizautó (SQLite)",
            "➕ Pótmunka-megrendelő Varázsló (Meglévő projekthez)",
            "🏁 Műszaki Átadás-Átvétel & Jótállási Jegy",
            "📜 Kivitelezői Megfelelőségi Nyilatkozat",
            "✅ Teljesítésigazolás Kiállítása",
            "💰 Pénzügyi Státuszok & Üzleti Követés",
            "🧠 Mérnöki AI Pro & Helyszíni Tudástár",
        ],
        key="mtk_modul_valaszto",
    )

    if mod == "📦 Élő Központi Raktár & Szervizautó (SQLite)":
        import raktar_kozponti as rk
        rk.raktar_es_szervizauto_oldal()

    elif mod == "➕ Pótmunka-megrendelő Varázsló (Meglévő projekthez)":
        cs = _csomag_valaszto(sb, "mtk_pm")
        if cs:
            import potmunka_modul as pmm
            pmm.potmunka_varazslo_urlap(sb, cs)

    elif mod == "🏁 Műszaki Átadás-Átvétel & Jótállási Jegy":
        cs = _csomag_valaszto(sb, "mtk_at")
        if cs:
            import atadas_modul as atm
            atm.atadas_varazslo_urlap(sb, cs)

    elif mod == "📜 Kivitelezői Megfelelőségi Nyilatkozat":
        cs = _csomag_valaszto(sb, "mtk_mn")
        if cs:
            import jogszabalyi_okiratok as jom
            jom.megfelelosegi_nyilatkozat_urlap(sb, cs)

    elif mod == "✅ Teljesítésigazolás Kiállítása":
        cs = _csomag_valaszto(sb, "mtk_ti")
        if cs:
            import jogszabalyi_okiratok as jom
            jom.teljesitesigazolas_urlap(sb, cs)

    elif mod == "💰 Pénzügyi Státuszok & Üzleti Követés":
        import penzugy_statusz_modul as psm
        psm.render_statusz_panel(sb, km, telj_nezet=True)

    elif mod == "🧠 Mérnöki AI Pro & Helyszíni Tudástár":
        import mernoki_ai_pro_motor as mai
        cfg = mai.cfg_betolt()
        api_key = cfg.get("api_key", "") or st.secrets.get("GEMINI_API_KEY", "")
        if not api_key:
            st.warning("⚠️ Nincs beállítva Gemini API kulcs a PC-s Mérnöki AI Pro beállításokban.")
        else:
            kerdes = st.text_area("Helyszíni műszaki kérdés / hiba leírása:", key="mtk_ai_q")
            if st.button("🚀 Mérnöki AI Elemzés Indítása", type="primary", use_container_width=True, key="mtk_ai_go") and kerdes.strip():
                with st.spinner("Mérnöki AI Pro elemzi a saját raktárad és áraid alapján..."):
                    valasz, forrasok = mai.mernoki_elemzes_futtat(api_key, cfg.get("modell", "gemini-2.5-flash"), kerdes.strip())
                    st.markdown(valasz)
