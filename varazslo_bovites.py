import os, base64, httpx, streamlit as st
import streamlit.components.v1 as components

def _get_config(sb):
    url = getattr(sb, 'options', None)
    supa_url = str(getattr(sb, 'supabase_url', '')).rstrip('/')
    supa_key = str(getattr(sb, 'supabase_key', ''))
    bucket = 'cl-aquapipe-dokumentumok'
    try:
        if 'supabase' in st.secrets:
            bucket = st.secrets['supabase'].get('bucket', bucket)
            if not supa_url: supa_url = str(st.secrets['supabase'].get('url', '')).rstrip('/')
            if not supa_key: supa_key = str(st.secrets['supabase'].get('key', ''))
    except Exception:
        pass
    return supa_url, supa_key, bucket

def render_vallalkozo_alairas_kezelo(sb):
    st.markdown('---')
    st.subheader('✍ Saját Vállalkozoi Alaírás Kezelése (minden PDF-re rákerül)')
    supa_url, supa_key, bucket = _get_config(sb)

    def _szinkron(b_adat):
        for cel in ['vallalkozo_alairas.png', os.path.join('Mobil_Felho_Csomag', 'vallalkozo_alairas.png')]:
            if os.path.isdir(os.path.dirname(cel) or '.'):
                open(cel, 'wb').write(b_adat)
        if supa_url and supa_key:
            try:
                _s = httpx.Client(http2=False, timeout=20.0)
                _u = f'{supa_url}/storage/v1/object/{bucket}/beallitasok/vallalkozo_alairas.png'
                _h = {'Authorization': f'Bearer {supa_key}', 'apikey': supa_key, 'Content-Type': 'image/png', 'x-upsert': 'true'}
                with _s as _c:
                    _c.post(_u, content=b_adat, headers=_h)
            except Exception:
                pass

    if supa_url and supa_key:
        try:
            _u = f'{supa_url}/storage/v1/object/{bucket}/beallitasok/vallalkozo_alairas.png'
            _h = {'Authorization': f'Bearer {supa_key}', 'apikey': supa_key}
            with httpx.Client(http2=False, timeout=15.0) as _c:
                r = _c.get(_u, headers=_h)
                if r.status_code == 200 and r.content:
                    open('vallalkozo_alairas.png', 'wb').write(r.content)
        except Exception:
            pass

    if os.path.exists('vallalkozo_alairas.png'):
        c1, c2 = st.columns([2, 1])
        c1.image('vallalkozo_alairas.png', caption='Jelenleg aktív vállalkozoi alairás', width=260)
        if c2.button('🗑️ Aláírás törlése', key='va_del_btn'):
            for cel in ['vallalkozo_alairas.png', os.path.join('Mobil_Felho_Csomag', 'vallalkozo_alairas.png')]:
                if os.path.exists(cel): os.remove(cel)
            if supa_url and supa_key:
                try:
                    _u = f'{supa_url}/storage/v1/object/{bucket}/beallitasok/vallalkozo_alairas.png'
                    _h = {'Authorization': f'Bearer {supa_key}', 'apikey': supa_key}
                    with httpx.Client(http2=False, timeout=15.0) as _c: _c.delete(_u, headers=_h)
                except Exception:
                    pass
            st.rerun()

    st.markdown( '**Új vállalkozói alairás rajrzolása (egérrel vagy ujjal):**')
    components.html("<div style='border:2px solid #D4AF37;border-radius:10px;background:#FFF;padding:8px;'><canvas id='v_pad' width='500' height='150' style='width:100%;height:150px;touch-action:none;'></canvas><button type='button' onclick=\"var d=document.getElementById('v_pad').toDataURL('image/png');var t=window.parent.document.querySelectorAll('textarea');for(var i=0;i<t.length;i++)if(t[i].getAttribute('aria-label')==='V_AL'){t[i].focus();Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set.call(t[i],d);t[i].dispatchEvent(new Event('input',{bubbles:true}));t[i].dispatchEvent(new Event('change',{bubbles:true}));t[i].blur();break;}setTimeout(function(){var bs=window.parent.document.querySelectorAll('button');for(var j=0;j<bs.length;j++)if(bs[j].innerText.includes('Vállalkozoi alairás mentése')){bs[j].click();break;}},250);\" style='width:100%;padding:10px;background:#0B2545;color:#D4AF37;font-weight:bold;border:none;border-radius:8px;cursor:pointer;'>✍ Új vállalkozoi alairás rögzítése</button></div><script>var c=document.getElementById('v_pad'),x=c.getContext('2d'),r=false;x.lineWidth=3;c.ontouchstart=c.onmousedown=e=>{e.preventDefault();r=true;var b=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;x.beginPath();x.moveTo((t.clientX-b.left)*(c.width/b.width),(t.clientY-b.top)*(c.height/b.height));};c.ontouchmove=c.onmousemove=e=>{if(!r)return;e.preventDefault();var b=c.getBoundingClientRect(),t=e.touches?e.touches[0]:e;x.lineTo((t.clientX-b.left)*(c.width/b.width),(t.clientY-b.top)*(c.height/b.height));x.stroke();};c.ontouchend=c.onmouseup=()=>r=false;</script>", height=215)
    if st.button('🖾 Vállalkozoi alairás mentése', key='v_al_sync_btn', type='primary'):
        val_b64 = st.session_state.get('V_AL', '')
        if val_b64 and val_b64.startswith('data:image/png;base64,'):
            _s = base64.b64decode(val_b64.split(',')[1])
            _szinkron(_s)
            st.session_state['v_utolso_al'] = val_b64
            st.success('✅ Vállalkozói alairás elmentve és szinkronizálva!')
            st.rerun()
    val_b64 = st.text_area('V_AL', height=1, label_visibility='collapsed', key='V_AL')
    if val_b64 and val_b64.startswith('data:image/png;base64,') and st.session_state.get('v_utolso_al') != val_b64:
        _szinkron(base64.b64decode(val_b64.split(',')[1]))
        st.session_state['v_utolso_al'] = val_b64
        st.success('✅ Vállalkozói alairás rögzítve és elmentve!')
        st.rerun()
    up_al = st.file_uploader('Új aláírás kép feltöltése (PNG / JPG):', type=['png', 'jpg', 'jpeg'], key='va_up_file')
    if up_al and st.button('🗥 Feltöltött alairás mentése', key='va_up_save'):
        _szinkron(up_al.getvalue())
        st.success('✅ Feltöltött alairás mentve!')
        st.rerun()
