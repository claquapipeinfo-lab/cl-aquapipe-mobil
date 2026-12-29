import os, io, fitz
from PIL import Image

def hozzafuz_foto_melleklet(doc: fitz.Document, fotok_lista: list, sorszam: str, datum: str, fejlec_fn):
    if not fotok_lista: return
    kepek = []
    for idx, elem in enumerate(fotok_lista, 1):
        try:
            if isinstance(elem, str) and os.path.exists(elem):
                raw = open(elem, "rb").read()
                cimke = os.path.basename(elem)
            elif isinstance(elem, dict) and elem.get("bytes"):
                raw = elem["bytes"]
                cimke = elem.get("cimke", f"{idx}. helyszíni felvétel")
            elif isinstance(elem, (bytes, bytearray)):
                raw = bytes(elem)
                cimke = f"{idx}. helyszíni felvétel"
            else:
                continue
            im = Image.open(io.BytesIO(raw)).convert("RGB")
            im.thumbnail((1200, 1200))
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=84)
            kepek.append((buf.getvalue(), cimke))
        except Exception:
            pass
    if not kepek: return
    poziciok = [(36, 130, 290, 420), (305, 130, 559, 420), (36, 455, 290, 745), (305, 455, 559, 745)]
    for i in range(0, len(kepek), 4):
        pg, fn, _ = fejlec_fn(doc, "HELYSZÍNI FOTÓDOKUMENTÁCIÓS MELLÉKLET", sorszam, datum, "", "")
        if fn:
            pg.insert_font(fontname=fn, fontfile=None)
        for j, (k_bytes, k_cimke) in enumerate(kepek[i:i+4]):
            x0, y0, x1, y1 = poziciok[j]
            pg.draw_rect(fitz.Rect(x0, y0, x1, y1), color=(0.75, 0.80, 0.88), width=0.8)
            pg.insert_image(fitz.Rect(x0+4, y0+4, x1-4, y1-22), stream=k_bytes, keep_proportion=True)
            pg.insert_text((x0+6, y1-8), f"{i+j+1}. {k_cimke[:42]}", fontsize=8.0, fontname="helv", color=(0.15, 0.22, 0.35))
