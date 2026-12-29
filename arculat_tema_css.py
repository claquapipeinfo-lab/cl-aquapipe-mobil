import streamlit as st
import streamlit.components.v1 as components

def alkalmaz():
    lt, gt = chr(60), chr(62)
    css = (
        lt + 'style' + gt +
        '[data-testid="stTabs"] { --text-color: #FFFFFF !important; color: #FFFFFF !important; } ' +
        '[data-testid="stTabs"] [role="tab"], [data-testid="stTabs"] [role="tab"] *, ' +
        '[data-testid="stTab"], [data-testid="stTab"] * { ' +
        'color: #FFFFFF !important; -webkit-text-fill-color: #FFFFFF !important; opacity: 1 !important; font-weight: 700 !important; } ' +
        '[data-testid="stTabs"] [role="tab"][aria-selected="true"], [data-testid="stTabs"] [role="tab"][aria-selected="true"] *, ' +
        '[data-testid="stTab"][aria-selected="true"], [data-testid="stTab"][aria-selected="true"] * { ' +
        'color: #D4AF37 !important; -webkit-text-fill-color: #D4AF37 !important; font-weight: 900 !important; } ' +
        lt + '/style' + gt
    )
    st.markdown(css, unsafe_allow_html=True)
    js = (
        lt + 'script' + gt +
        'function ap_tab_fix(){try{var d=window.parent.document;' +
        'var tabs=d.querySelectorAll("[role=tab],[data-testid=stTab],[data-baseweb=tab]");' +
        'for(var i=0;i' + lt + 'tabs.length;i++){var b=tabs[i];' +
        'var sel=b.getAttribute("aria-selected")==="true";' +
        'var col=sel?"#D4AF37":"#FFFFFF";' +
        'b.style.setProperty("color",col,"important");' +
        'b.style.setProperty("-webkit-text-fill-color",col,"important");' +
        'b.style.setProperty("background-color",sel?"rgba(11,37,69,0.98)":"rgba(11,37,69,0.88)","important");' +
        'b.style.setProperty("border",sel?"2px solid #D4AF37":"1.5px solid rgba(212,175,55,0.65)","important");' +
        'b.style.setProperty("border-radius","8px 8px 0 0","important");' +
        'b.style.setProperty("padding","8px 14px","important");' +
        'b.style.setProperty("margin-right","4px","important");' +
        'var ch=b.getElementsByTagName("*");' +
        'for(var j=0;j' + lt + 'ch.length;j++){' +
        'ch[j].style.setProperty("color",col,"important");' +
        'ch[j].style.setProperty("-webkit-text-fill-color",col,"important");' +
        'ch[j].style.setProperty("opacity","1","important");' +
        'ch[j].style.setProperty("font-weight",sel?"900":"700","important");}}}catch(e){}}' +
        'ap_tab_fix();setInterval(ap_tab_fix,300);' +
        lt + '/script' + gt
    )
    components.html(js, height=0, width=0)
