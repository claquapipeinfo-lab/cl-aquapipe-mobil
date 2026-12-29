import os, json, copy, streamlit as st
FAJL = os.path.join('Helyi_Adatbazis', 'sos_alapsablon.json')
ALAP = [
    {'Megnevezés': 'SOS sürgősségi kiszállási és hibafeltárási díj', 'Mennyiség': 1, 'Egység': 'alkalom', 'Egységár': 18000, 'Összesen': 18000},
    {'Megnevezés': 'Azonnali elzárás, kármentés és csőszakasz-javítás', 'Mennyiség': 1, 'Egység': 'db', 'Egységár': 32000, 'Összesen': 32000},
]
def alapsablon_tetelek() -> list:
    try:
        if os.path.exists(FAJL):
            d = json.loads(open(FAJL, encoding='utf-8').read())
            if isinstance(d, list): return copy.deepcopy(d)
    except Exception: pass
    return copy.deepcopy(ALAP)
def alapsablon_ment(tetelek: list):
    os.makedirs('Helyi_Adatbazis', exist_ok=True)
    open(FAJL, 'w', encoding='utf-8').write(json.dumps(tetelek, ensure_ascii=False, indent=2))
def render_sos_sablon_szerkeszto():
    st.divider()
    with st.expander('🚨 SOS Varázsló Alapsablon tételek (3. lapfül induló tételei)', expanded=False):
        st.caption('Itt módosíthatod, milyen tételekkel és árakkal induljon el az SOS Hiba- és Kármentés Varázsló. Ha törlöd az összes sort és elmented, üres listával fog indulni.')
        if 'sos_sablon_szerk' not in st.session_state:
            st.session_state['sos_sablon_szerk'] = alapsablon_tetelek()
        lista = st.session_state['sos_sablon_szerk']
        for i, t in enumerate(lista):
            c1, c2, c3, c4, c5 = st.columns([3.2, 0.8, 0.8, 1.2, 0.5])
            t['Megnevezés'] = c1.text_input('Megnevezés', value=t.get('Megnevezés',''), key=f'ssab_n_{i}')
            m = c2.number_input('Menny.', value=float(t.get('Mennyiség',1) or 1), min_value=0.1, step=0.5, key=f'ssab_m_{i}')
            t['Egység'] = c3.text_input('Egység', value=t.get('Egység','db'), key=f'ssab_e_{i}')
            a = c4.number_input('Egységár (Ft)', value=float(t.get('Egységár',0) or 0), min_value=0.0, step=500.0, key=f'ssab_a_{i}')
            t['Mennyiség'] = int(m) if m == int(m) else m
            t['Egységár'] = int(a)
            t['Összesen'] = int(round(m * a))
            if c5.button('🗑️', key=f'ssab_del_{i}'):
                lista.pop(i); st.rerun()
        b1, b2, b3 = st.columns(3)
        if b1.button('➕ Új sablon tétel', key='ssab_add', use_container_width=True):
            lista.append({'Megnevezés': 'Új SOS tétel', 'Mennyiség': 1, 'Egység': 'db', 'Egységár': 10000, 'Összesen': 10000}); st.rerun()
        if b2.button('↩️ Gyári alap visszaállítása', key='ssab_rst', use_container_width=True):
            st.session_state['sos_sablon_szerk'] = copy.deepcopy(ALAP); alapsablon_ment(ALAP); st.rerun()
        if b3.button('💾 SOS Sablon mentése', type='primary', key='ssab_save', use_container_width=True):
            alapsablon_ment(lista); st.success('✅ SOS Varázsló alapsablon tételek elmentve!')
