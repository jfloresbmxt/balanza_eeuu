"""Genera una nota institucional Bancomext-Nafin en Word a partir de un archivo de contenido.

Uso:
  python construir_nota.py --contenido contenido.txt --salida nota.docx \
      [--notas notas.txt] [--imagenes carpeta_png] [--plantilla ../assets/plantilla_nota.docx]

Formato del archivo de contenido y de notas: ver SKILL.md.
"""
import argparse, os, re, shutil, sys, tempfile, zipfile

aqui = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('--contenido', required=True)
ap.add_argument('--salida', required=True)
ap.add_argument('--notas')
ap.add_argument('--imagenes', default='.')
ap.add_argument('--plantilla', default=os.path.join(aqui, '..', 'assets', 'plantilla_nota.docx'))
args = ap.parse_args()
IMG_DIR = args.imagenes

tmp = tempfile.mkdtemp()
zipfile.ZipFile(args.plantilla).extractall(tmp)
src = out = os.path.join(tmp, 'word', 'document.xml')
d = open(src, encoding='utf8').read()

def esc(s): return s.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
FONT = '<w:rFonts w:ascii="Noto Sans" w:hAnsi="Noto Sans" w:cs="Noto Sans"/>'

def rpr(b=False, i=False, sz=20, hl=False):
    return ('<w:rPr>' + FONT + ('<w:b/><w:bCs/>' if b else '') + ('<w:i/><w:iCs/>' if i else '')
            + f'<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>' + ('<w:highlight w:val="yellow"/>' if hl else '')
            + '<w:lang w:val="es-ES"/></w:rPr>')

def runs(text, sz=20, allbold=False, allital=False):
    out = []
    for tok in re.split(r'(\*\*.*?\*\*|__.*?__|\[[^\]]*\])', text):
        if not tok: continue
        b, i = allbold, allital
        if tok.startswith('**'): b, tok = True, tok[2:-2]
        elif tok.startswith('__') and tok.endswith('__') and len(tok) > 4 and not tok.startswith('[') : i, tok = True, tok[2:-2]
        # split bracket placeholders inside bold segments too
        for sub in re.split(r'(\[[^\]]*\]|\^\d+)', tok):
            if not sub: continue
            if re.fullmatch(r'\^\d+', sub):
                out.append(f'<w:r><w:rPr><w:rStyle w:val="Refdenotaalpie"/>{FONT}<w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/></w:rPr><w:footnoteReference w:id="{int(sub[1:])+1}"/></w:r>')
                continue
            hl = sub.startswith('[') and sub.endswith(']')
            out.append(f'<w:r>{rpr(b or hl, i, sz, hl)}<w:t xml:space="preserve">{esc(sub)}</w:t></w:r>')
    return ''.join(out)

def ppr(kind):
    num = {'H':'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="5"/></w:numPr>',
           'B0':'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="6"/></w:numPr>',
           'B1':'<w:numPr><w:ilvl w:val="1"/><w:numId w:val="6"/></w:numPr>'}.get(kind,'')
    style = '' if kind in ('P','SRC','CAP','HN') else '<w:pStyle w:val="Prrafodelista"/>'
    sz = 16 if kind in ('SRC','CAP') else 20
    kn = '<w:keepNext/>' if kind in ('H','HN') else ''
    jc = 'left' if kind == 'HN' else 'both'
    return f'<w:pPr>{style}{kn}{num}<w:spacing w:after="120"/><w:jc w:val="{jc}"/>{rpr(kind in ("H","HN"),kind=="CAP",sz)}</w:pPr>'

IMGS = []
def img(fname):
    from PIL import Image
    w, h = Image.open(os.path.join(IMG_DIR, fname)).size
    cx = 3060000; cy = int(cx * h / w); n = len(IMGS) + 1; rid = f'rIdImg{n}'
    IMGS.append((rid, fname))
    a = 'http://schemas.openxmlformats.org/drawingml/2006/main'
    return (f'<w:p><w:pPr><w:keepNext/><w:spacing w:after="40"/><w:jc w:val="center"/></w:pPr><w:r><w:drawing>'
            f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{500+n}" name="Grafica {n}"/>'
            f'<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="{a}" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            f'<a:graphic xmlns:a="{a}"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="{500+n}" name="{fname}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic>'
            f'</a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')

CHARTS = []
def chart(nombre):
    # Gráfica nativa de Word: graficaN.chart.xml + graficaN.xlsx (ver graficas_word.py)
    cx = 3060000; cy = 2011680
    png = os.path.join(IMG_DIR, nombre + '.png')
    if os.path.exists(png):
        from PIL import Image
        w, h = Image.open(png).size
        cy = int(cx * h / w)
    n = len(CHARTS) + 1; rid = f'rIdChart{n}'
    CHARTS.append((rid, nombre, n))
    a = 'http://schemas.openxmlformats.org/drawingml/2006/main'
    c = 'http://schemas.openxmlformats.org/drawingml/2006/chart'
    return (f'<w:p><w:pPr><w:keepNext/><w:spacing w:after="40"/><w:jc w:val="center"/></w:pPr><w:r><w:drawing>'
            f'<wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{700+n}" name="Grafica {n}"/>'
            f'<wp:cNvGraphicFramePr/><a:graphic xmlns:a="{a}"><a:graphicData uri="{c}">'
            f'<c:chart xmlns:c="{c}" r:id="{rid}"/></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')

def para(kind, text=''):
    if kind == 'CAPT':
        return (f'<w:p><w:pPr><w:keepNext/><w:spacing w:before="100" w:after="0"/><w:jc w:val="center"/>{rpr(True,False,18)}</w:pPr>'
                f'{runs(text, 18, allbold=True)}</w:p>')
    if kind == 'CAPU':
        return (f'<w:p><w:pPr><w:keepNext/><w:spacing w:after="60"/><w:jc w:val="center"/>{rpr(False,False,16)}</w:pPr>'
                f'{runs(text, 16)}</w:p>')
    if kind == 'CAP':
        return (f'<w:p><w:pPr><w:spacing w:before="20" w:after="80"/><w:jc w:val="left"/>{rpr(False,False,14)}</w:pPr>'
                f'{runs(text, 14)}</w:p>')
    sz = 16 if kind in ('SRC','CAP') else 20
    return f'<w:p>{ppr(kind)}{runs(text, sz, allbold=(kind in ("H","HN")), allital=(kind=="CAP"))}</w:p>'

PG = '<w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1843" w:right="1021" w:bottom="1701" w:left="1021" w:header="709" w:footer="232" w:gutter="0"/>'
def brk(cols):
    c = '<w:cols w:num="2" w:space="518"/>' if cols == 2 else '<w:cols w:space="708"/>'
    return f'<w:p><w:pPr><w:spacing w:after="0"/><w:sectPr><w:type w:val="continuous"/>{PG}{c}<w:docGrid w:linePitch="360"/></w:sectPr></w:pPr></w:p>'

WIDTHS_DEF = [1900, 2000, 1000, 1600, 1300, 1200, 1198]
WIDTHS = list(WIDTHS_DEF); LEFT = {0, 1, 3}
TSIZE = [16]    # tamaño de letra del cuadro (medios puntos); TS|14 lo cambia para el siguiente cuadro
def cell(text, w, header, ci=0, negrita=False):
    shd = '<w:tcBorders><w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/></w:tcBorders>' if header else ''
    jc = 'left' if (ci in LEFT and not (header and ci > 0)) else 'center'
    return (f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>{shd}<w:vAlign w:val="center"/></w:tcPr>'
            f'<w:p><w:pPr><w:keepNext/><w:spacing w:before="20" w:after="20"/><w:jc w:val="{jc}"/>{rpr(header,False,TSIZE[0])}</w:pPr>'
            f'{runs(text,TSIZE[0],allbold=header or negrita)}</w:p></w:tc>')

def table(rows):
    b = ('<w:top w:val="single" w:sz="6" w:space="0" w:color="000000"/><w:left w:val="nil"/>'
         '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/><w:right w:val="nil"/><w:insideH w:val="nil"/><w:insideV w:val="nil"/>')
    x = (f'<w:tbl><w:tblPr><w:tblW w:w="{sum(WIDTHS)}" w:type="dxa"/><w:tblBorders>{b}</w:tblBorders>'
         '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="80" w:type="dxa"/><w:right w:w="80" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>'
         + ''.join(f'<w:gridCol w:w="{w}"/>' for w in WIDTHS) + '</w:tblGrid>')
    for k, r in enumerate(rows):
        cells = r.split('||')
        assert len(cells) == len(WIDTHS), r
        hdr = '<w:trPr><w:cantSplit/><w:tblHeader/></w:trPr>' if k == 0 else '<w:trPr><w:cantSplit/></w:trPr>'
        x += '<w:tr>' + hdr + ''.join(cell(c, w, k == 0, ci, cells[0].strip() == 'Total') for ci, (c, w) in enumerate(zip(cells, WIDTHS))) + '</w:tr>'
    return x + '</w:tbl>'

title = None; body = []; rows = []
for line in open(args.contenido, encoding='utf8').read().splitlines():
    if not line.strip(): continue
    kind, _, text = line.partition('|')
    if kind not in ('TR', 'TW') and rows:
        body.append(table(rows)); rows = []
        WIDTHS[:] = WIDTHS_DEF; LEFT.clear(); LEFT.update({0, 1, 3}); TSIZE[0] = 16
    if kind == 'TS':
        TSIZE[0] = int(text); continue
    if kind == 'TW':
        WIDTHS[:] = [int(x) for x in text.split(',')]; LEFT.clear(); LEFT.add(0); continue
    if kind == 'T': title = text
    elif kind == 'TR': rows.append(text)
    elif kind == 'BRK2': body.append(brk(2))
    elif kind == 'BRK1': body.append(brk(1))
    elif kind == 'SP': body.append(para('SP'))
    elif kind == 'IMG': body.append(img(text))
    elif kind == 'CHART': body.append(chart(text))
    else: body.append(para(kind, text))
if rows: body.append(table(rows))

bstart = d.find('<w:body>') + len('<w:body>')
bend = d.rfind('<w:sectPr')
paras = re.findall(r'<w:p[ >].*?</w:p>', d[bstart:bend], re.S)
p0 = paras[0]
p0_ppr = re.search(r'<w:pPr>.*?</w:pPr>', p0, re.S).group(0)
p0_open = re.match(r'<w:p[^>]*>', p0).group(0)
trpr = '<w:rPr>' + FONT + '<w:b/><w:bCs/><w:color w:val="000000" w:themeColor="text1"/><w:lang w:val="es-ES_tradnl"/></w:rPr>'
new_p0 = f'{p0_open}{p0_ppr}<w:r>{trpr}<w:t xml:space="preserve">{esc(title)}</w:t></w:r></w:p>'
nd = d[:bstart] + new_p0 + ''.join(body) + d[bend:]
nd = re.sub(r'<w:bookmark(Start|End)[^>]*/>', '', nd)
open(out, 'w', encoding='utf8').write(nd)
if IMGS:
    import os, shutil
    wdir = os.path.dirname(out)
    relp = os.path.join(wdir, '_rels', 'document.xml.rels')
    rel = open(relp, encoding='utf8').read()
    for rid, f in IMGS:
        shutil.copy(os.path.join(IMG_DIR, f), os.path.join(wdir, 'media', f))
        if rid not in rel:
            rel = rel.replace('</Relationships>', f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{f}"/></Relationships>')
    open(relp, 'w', encoding='utf8').write(rel)
if CHARTS:
    wdir = os.path.dirname(out)
    relp = os.path.join(wdir, '_rels', 'document.xml.rels')
    rel = open(relp, encoding='utf8').read()
    os.makedirs(os.path.join(wdir, 'charts', '_rels'), exist_ok=True)
    os.makedirs(os.path.join(wdir, 'embeddings'), exist_ok=True)
    ctp = os.path.join(tmp, '[Content_Types].xml')
    ct = open(ctp, encoding='utf8').read()
    if 'Extension="xlsx"' not in ct:
        ct = ct.replace('<Default ', '<Default Extension="xlsx" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"/><Default ', 1)
    for rid, nombre, n in CHARTS:
        shutil.copy(os.path.join(IMG_DIR, nombre + '.chart.xml'), os.path.join(wdir, 'charts', f'chart{n}.xml'))
        shutil.copy(os.path.join(IMG_DIR, nombre + '.xlsx'), os.path.join(wdir, 'embeddings', f'Microsoft_Excel_Worksheet{n}.xlsx'))
        open(os.path.join(wdir, 'charts', '_rels', f'chart{n}.xml.rels'), 'w', encoding='utf8').write(
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/package" Target="../embeddings/Microsoft_Excel_Worksheet{n}.xlsx"/></Relationships>')
        rel = rel.replace('</Relationships>', f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/chart" Target="charts/chart{n}.xml"/></Relationships>')
        ct = ct.replace('</Types>', f'<Override PartName="/word/charts/chart{n}.xml" ContentType="application/vnd.openxmlformats-officedocument.drawingml.chart+xml"/></Types>')
    open(relp, 'w', encoding='utf8').write(rel)
    open(ctp, 'w', encoding='utf8').write(ct)
if args.notas:
    fsrc = fout = os.path.join(tmp, 'word', 'footnotes.xml')
    fx = open(fsrc, encoding='utf8').read()
    notes = ''; rels = []; rid = 0
    for line in open(args.notas, encoding='utf8').read().splitlines():
        if not line.strip(): continue
        n, _, t = line.partition('|')
        fr = f'<w:rPr><w:rStyle w:val="Refdenotaalpie"/>{FONT}<w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr>'
        body = f'<w:r>{rpr(False,False,16)}<w:t xml:space="preserve"> Obtenido de: </w:t></w:r>'
        urls = t.split()
        for k, u in enumerate(urls):
            rid += 1; rels.append((f'rIdFn{rid}', u))
            lr = f'<w:rPr><w:rStyle w:val="Hipervnculo"/>{FONT}<w:sz w:val="16"/><w:szCs w:val="16"/></w:rPr>'
            body += f'<w:hyperlink r:id="rIdFn{rid}" w:history="1"><w:r>{lr}<w:t>{esc(u)}</w:t></w:r></w:hyperlink>'
            if k < len(urls) - 1:
                body += f'<w:r>{rpr(False,False,16)}<w:t xml:space="preserve">; </w:t></w:r>'
        notes += (f'<w:footnote w:id="{int(n)+1}"><w:p><w:pPr><w:pStyle w:val="Textonotapie"/></w:pPr>'
                  f'<w:r>{fr}<w:footnoteRef/></w:r>{body}</w:p></w:footnote>')
    rx = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    rx += ''.join(f'<Relationship Id="{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink" Target="{esc(u)}" TargetMode="External"/>' for i, u in rels)
    rx += '</Relationships>'
    import os
    open(os.path.join(os.path.dirname(fout), '_rels', 'footnotes.xml.rels'), 'w', encoding='utf8').write(rx)
    fx = fx.replace('</w:footnotes>', notes + '</w:footnotes>')
    open(fout, 'w', encoding='utf8').write(fx)

# empacar
if os.path.exists(args.salida): os.remove(args.salida)
with zipfile.ZipFile(args.salida, 'w', zipfile.ZIP_DEFLATED) as z:
    for raiz, _, archivos in os.walk(tmp):
        for a in archivos:
            ruta = os.path.join(raiz, a)
            z.write(ruta, os.path.relpath(ruta, tmp))
shutil.rmtree(tmp)
print('Nota generada:', args.salida)
