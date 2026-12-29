import copy, datetime, streamlit as st
import kozos_motor as km

def _hibak_szovegge(su: dict) -> str:
    hb = su.get('hibak', {})
    aktiv = [k.replace('_', ' ').capitalize() for k, v in hb.items() if v]
    leiras = str(su.get('megjegyzes', '')).strip()
    reszek = []
    if aktiv: reszek.append('Feltárt SOS hibák: ' + ', '.join(aktiv))
    if leiras: reszek.append('Helyszíni felmérés / műszaki leírás: ' + leiras)
    return '\n'.join(reszek) or 'SOS helyszíni felmérés alapján indított hivatalos projekt.'

def render_sos_gyors_atadas(su: dict, u: dict, ssz_elo: str, mentes_cb=None):
    st.divider()
    with st.expander('🔄 SOS → Hivatalos Projekt / Árajánlat egykattintásos átadás', expanded=False):
        st.caption('Ha a helyszíni SOS kármentés után teljes helyreállításra vagy nagyobb kivitelezésre van szükség, egy kattintással átviheted az ügyfél adatait, a felmérést és a tételeket a Hivatalos Projekt Varázslóba dupla gépelés nélkül.')
        c1, c2 = st.columns(2)
        if c1.button('📋 Átvitel az Új Projekt / Árajánlat Varázslóba', type='primary', key='sos_to_prj_wiz', use_container_width=True):
            if callable(mentes_cb):
                try: mentes_cb()
                except Exception: pass
            prof = st.session_state.get('profil', {})
            sz = prof.get('szakmak', [])
            zlist = list(sz.keys()) if isinstance(sz, dict) else list(sz)
            st.session_state['proj_uj'] = {
                'lepes': 0,
                'dok_tipus': 'Tételes Árajánlat',
                'javito_forras': f'(Forrás SOS: {ssz_elo})',
                'ugyfel': copy.deepcopy(u or {'nev':'','irsz':'','varos':'','utca':'','tel':'','email':'','adoszam':''}),
                'tetelek': copy.deepcopy(su.get('tetelek', [])),
                'fizetes': 'Átutalás (8 nap)',
                'zaradekok': zlist,
                'pipak': {'garancia': True, 'helyszin_tiszta': True, 'anyag_eloleg': False, 'utemterv': True},
                'megjegyzes': f'Forrás SOS munkalap: {ssz_elo}\n' + _hibak_szovegge(su),
                'fotok_elotte': []
            }
            st.session_state['aktiv_oldal'] = 'uj_projekt'
            st.rerun()
        if c2.button('📁 Azonnali mentés Projektek közé (PRJ)', key='sos_to_prj_direct', use_container_width=True):
            if callable(mentes_cb):
                try: mentes_cb()
                except Exception: pass
            ma = datetime.date.today().strftime('%Y.%m.%d.')
            prj_ssz = str(ssz_elo).replace('SOS', 'PRJ') if 'SOS' in str(ssz_elo) else f'PRJ-{ssz_elo}'
            veg = sum(int(km.szam_tisztit(x.get('Összesen', 0))) for x in su.get('tetelek', []))
            prj_cs = {
                'sorszam': prj_ssz,
                'kategoria': 'PROJEKT',
                'dok_tipus': 'Hivatalos Projekt (SOS átadás)',
                'datum': ma,
                'statusz': 'AKTÍV',
                'forras_sos': ssz_elo,
                'ugyfel': copy.deepcopy(u or {}),
                'tetelek': copy.deepcopy(su.get('tetelek', [])),
                'megjegyzes': _hibak_szovegge(su),
                'vegosszeg': veg,
                'dokumentumok': [], 'fotok_elotte': [], 'fotok_kozben': [], 'fotok_utana': []
            }
            sb_kliens = st.session_state.get('sb') or getattr(km, 'sb', None)
            km.csomag_hozzaad_vagy_frissit(sb_kliens, prj_cs)
            st.success(f'✅ A(z) {prj_ssz} projekt létrejött a Projektek fülön (Forrás: {ssz_elo})!')
