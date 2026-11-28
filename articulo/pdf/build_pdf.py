"""articulo.ipynb -> articulo.tex -> articulo.pdf

Uso:  python build_pdf.py        (desde cualquier carpeta)
El notebook es el original: si cambias el texto, vuelve a lanzar este script.
"""
import json, re, os, subprocess, datetime
from pathlib import Path
from PIL import Image, ImageSequence, ImageDraw, ImageFont
import pypandoc

AQUI = Path(__file__).resolve().parent          # articulo/pdf
ART = AQUI.parent                               # articulo
NB = ART / "articulo.ipynb"
GEN = AQUI / "generado"; GEN.mkdir(exist_ok=True)

AUTOR = "Harold Sebastián Rodríguez"
OFICIO = "Físico"
REPO = "github.com/sevas2001/coffeellm"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
hoy = datetime.date.today()
FECHA = f"{hoy.day} de {MESES[hoy.month - 1]} de {hoy.year}"
TITULO = "¿Pero cómo funciona un LLM?"
SUBTITULO = "Construyendo a Coffee: LLM, chatbot y agente,\\\\todo en uno y desde cero"

F_NUM = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 30)


# ------------------------------------------------------------------ imágenes
def pixel_png(src, escala=10):
    """Sprite de Coffee (PNG a 1x) ampliado sin suavizar, para que se vea nítido."""
    im = Image.open(src).convert("RGBA")
    out = GEN / (Path(src).stem + f"_x{escala}.png")
    im.resize((im.width * escala, im.height * escala), Image.NEAREST).save(out)
    return out


def tira_gif(src, n=4):
    """GIF -> tira de n fotogramas repartidos en el tiempo (el último incluido)."""
    out = GEN / (Path(src).stem + "_tira.png")
    frames, durs = [], []
    for f in ImageSequence.Iterator(Image.open(src)):
        frames.append(f.copy().convert("RGB")); durs.append(f.info.get("duration", 100) or 100)
    total = sum(durs); acum = [sum(durs[:i + 1]) for i in range(len(durs))]
    idx = []
    for k in range(n):
        t = total * (0.1 + 0.9 * k / (n - 1))
        idx.append(next(i for i, a in enumerate(acum) if a >= t - 1e-6))
    sel = [frames[i] for i in idx]
    # recortar el margen blanco que comparten todos los fotogramas
    import numpy as np
    arr = np.stack([np.asarray(im) for im in sel])
    fondo = arr[0, 2, 2]
    distinto = (np.abs(arr.astype(int) - fondo.astype(int)).sum(-1) > 30).any(0)
    ys, xs = np.where(distinto)
    if len(xs):
        pad = 12
        caja = (max(0, xs.min() - pad), max(0, ys.min() - pad),
                min(arr.shape[2], xs.max() + pad), min(arr.shape[1], ys.max() + pad))
        sel = [im.crop(caja) for im in sel]
    w, h = sel[0].size
    if w / h > 3:
        cols, rows = 1, n                         # tiras muy anchas (texto): una debajo de otra
    elif w / h > 1.25 and n == 4:
        cols, rows = 2, 2
    else:
        cols, rows = n, 1
    gap, mar = max(10, w // 50), 64               # margen izquierdo para el número
    lienzo = Image.new("RGB", (cols * (w + mar) + (cols - 1) * gap, rows * h + (rows - 1) * gap), "white")
    d = ImageDraw.Draw(lienzo)
    for k, im in enumerate(sel):
        x, y = (k % cols) * (w + mar + gap), (k // cols) * (h + gap)
        lienzo.paste(im, (x + mar, y))
        r = 22
        d.ellipse((x + 6, y + 4, x + 6 + 2 * r, y + 4 + 2 * r), fill="#2563eb")
        d.text((x + 6 + r, y + 4 + r), str(k + 1), font=F_NUM, fill="white", anchor="mm")
    lienzo.save(out)
    return out, (cols, rows)


CHATS = {"07_conversacion", "08_agente"}   # conversaciones: mejor el último fotograma entero


def ultimo_fotograma(src):
    out = GEN / (Path(src).stem + "_final.png")
    fr = None
    for f in ImageSequence.Iterator(Image.open(src)):
        fr = f.copy().convert("RGB")
    import numpy as np
    a = np.asarray(fr).astype(int); fondo = a[2, 2]
    ys, xs = np.where((np.abs(a - fondo).sum(-1) > 30))
    pad = 14
    fr.crop((max(0, xs.min() - pad), max(0, ys.min() - pad), min(fr.width, xs.max() + pad),
             min(fr.height, ys.max() + pad))).save(out)
    return out


# ------------------------------------------------------------------ texto
def a_latex(md):
    return pypandoc.convert_text(md, "latex", format="markdown+raw_tex+tex_math_dollars-auto_identifiers",
                                 extra_args=["--wrap=none", "--syntax-highlighting=idiomatic"])


IMG_RE = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)\s*(?:\n\s*\*(.+)\*\s*)?$", re.S)
HTML_IMG = re.compile(r'<img src="([^"]+)"')
nfig = 0


def figura(ruta, pie):
    global nfig
    nfig += 1
    p = ART / ruta
    extra = ""
    if p.suffix.lower() == ".gif" and p.stem in CHATS:
        p = ultimo_fotograma(p)
        extra = " Último fotograma de la animación: la conversación completa."
    elif p.suffix.lower() == ".gif":
        p, (c, r) = tira_gif(p)
        extra = " Fotogramas de la animación, numerados en orden."
    pie_tex = a_latex((pie or "").strip() + extra).strip()
    rel = os.path.relpath(p, AQUI).replace("\\", "/")
    return ("\\begin{figure}[H]\\centering\n"
            f"\\includegraphics[width=\\linewidth,height=0.42\\textheight,keepaspectratio]{{{rel}}}\n"
            f"\\caption{{{pie_tex}}}\n\\end{{figure}}\n")


def construir_cuerpo():
    cs = json.load(open(NB, encoding="utf-8"))["cells"]
    gatos = {}
    for c in cs:
        if c.get("id", "").startswith("gato_"):
            m = HTML_IMG.search("".join(c["source"]))
            gatos[c["id"]] = ART / m.group(1).replace(".gif", ".png")
    trozos, pendiente_gato = [], None
    for i, c in enumerate(cs):
        if c["cell_type"] != "markdown":
            continue
        cid = c.get("id", "")
        src = "".join(c["source"]).strip()
        if not src or cid.startswith("gato_"):
            continue
        # el título del notebook va en la portada
        if src.startswith("# "):
            src = src.split("\n", 1)[1].strip() if "\n" in src else ""
            if not src:
                continue
        m = IMG_RE.match(src)
        if m:
            trozos.append(figura(m.group(2), m.group(3)))
            continue
        if src.startswith("## ") and "\n" not in src:
            titulo = src[3:].strip()
            sig = cs[i + 1].get("id", "") if i + 1 < len(cs) else ""
            gato = gatos.get(sig)
            if titulo.startswith("Apéndice"):
                trozos.append("\\apendices\n")
            img = ""
            if gato:
                rel = os.path.relpath(pixel_png(gato), AQUI).replace("\\", "/")
                img = f"\\gatoparte{{{rel}}}"
            trozos.append(f"\\parte{{{a_latex(titulo).strip()}}}{{{img}}}\n")
            continue
        if src.startswith("### ") and "\n" not in src:
            trozos.append(f"\\subsection{{{a_latex(src[4:]).strip()}}}\n")
            continue
        trozos.append(a_latex(src) + "\n")
    return "\n".join(trozos)


PREAMBULO = r"""
\documentclass[11pt,a4paper]{article}
\usepackage[a4paper,top=2.6cm,bottom=2.6cm,left=2.7cm,right=2.7cm,headheight=14pt]{geometry}
\usepackage{fontspec}
\setmainfont{Cambria}
\setsansfont{Segoe UI}[BoldFont={Segoe UI Bold}]
\setmonofont{Consolas}[Scale=0.9]
\usepackage[spanish,es-noshorthands,es-tabla,es-nodecimaldot]{babel}
\usepackage{amsmath,amssymb}
\usepackage{xcolor,graphicx,float,booktabs,longtable,array,calc,enumitem,etoolbox}
\usepackage{listings}
\usepackage[font=small,labelfont={bf,sf,color=azul},labelsep=period,margin=0.5cm]{caption}
\usepackage{titlesec,fancyhdr,microtype}
\usepackage[hidelinks]{hyperref}
\definecolor{azul}{HTML}{2563EB}
\definecolor{tinta}{HTML}{1B1B29}
\definecolor{gris}{HTML}{6B7280}
\definecolor{oro}{HTML}{C9A524}
\definecolor{fondocod}{HTML}{F3F4F6}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0.55em}
\linespread{1.08}
\providecommand{\tightlist}{\setlength{\itemsep}{0pt}\setlength{\parskip}{0pt}}
\providecommand{\pandocbounded}[1]{#1}
\newcounter{none}
\newcommand{\passthrough}[1]{#1}
\newcommand{\esp}{\raisebox{-0.2ex}{\rule{0.05em}{0.45ex}\rule{0.45em}{0.05em}\rule{0.05em}{0.45ex}}}
\setlist{itemsep=0.25em,topsep=0.3em}
\lstset{basicstyle=\ttfamily\small,breaklines=true,breakatwhitespace=false,columns=fullflexible,
  backgroundcolor=\color{fondocod},frame=none,xleftmargin=0.6em,xrightmargin=0.6em,aboveskip=0.8em,belowskip=0.8em,
  literate={á}{{\'a}}1 {é}{{\'e}}1 {í}{{\'i}}1 {ó}{{\'o}}1 {ú}{{\'u}}1 {ñ}{{\~n}}1 {¿}{{?`}}1 {¡}{{!`}}1}
% títulos
\setcounter{secnumdepth}{0}
\setcounter{tocdepth}{2}
\titleformat{\section}{\sffamily\bfseries\LARGE\color{tinta}}{}{0pt}{}[\vspace{2pt}{\color{azul}\titlerule[1.2pt]}]
\titlespacing*{\section}{0pt}{0pt}{1.2em}
\titleformat{\subsection}{\sffamily\bfseries\large\color{azul}}{}{0pt}{}
\titlespacing*{\subsection}{0pt}{1.4em}{0.4em}
\newcommand{\gatoparte}[1]{\includegraphics[width=3.4cm]{#1}}
\newcommand{\parte}[2]{\clearpage\begin{center}#2\end{center}\vspace{-0.4em}\section{#1}}
\newcommand{\apendices}{\clearpage\phantomsection}
% cabecera y pie
\pagestyle{fancy}\fancyhf{}
\fancyhead[L]{\sffamily\small\color{gris}Coffee · ¿Pero cómo funciona un LLM?}
\fancyfoot[C]{\sffamily\small\color{gris}\thepage}
\renewcommand{\headrulewidth}{0.4pt}
\renewcommand{\headrule}{{\color{gris!40}\hrule height\headrulewidth}}
% tablas de pandoc
\AtBeginEnvironment{longtable}{\small}
\setlength{\LTpre}{0.6em}\setlength{\LTpost}{0.6em}
"""

PORTADA = r"""
\begin{titlepage}
\centering
\vspace*{1.2cm}
{\sffamily\bfseries\fontsize{34}{40}\selectfont\color{tinta} %(titulo)s\par}
\vspace{0.9cm}
{\sffamily\Large\color{azul} %(subtitulo)s\par}
\vspace{1.6cm}
\includegraphics[width=6.5cm]{%(gato)s}\par
\vspace{0.4cm}
{\small\itshape\color{gris} Coffee, en memoria de mi gatito negro:\\ un poco tontito, pero muy listo en lo suyo.\par}
\vfill
{\sffamily\Large\bfseries %(autor)s\par}
\vspace{0.2cm}
{\sffamily\large\color{gris} %(oficio)s\par}
\vspace{0.6cm}
{\sffamily %(fecha)s\par}
\vspace{0.3cm}
{\sffamily\small\color{azul} %(repo)s\par}
\vspace*{0.8cm}
\end{titlepage}
"""


def main():
    cuerpo = r"\section{Introducción}" + chr(10) + construir_cuerpo()
    gato = os.path.relpath(pixel_png(ART / "mascota" / "listo.png", 12), AQUI).replace("\\", "/")
    portada = PORTADA % dict(titulo=TITULO, subtitulo=SUBTITULO, gato=gato, autor=AUTOR,
                             oficio=OFICIO, fecha=FECHA, repo=REPO)
    tex = (PREAMBULO + "\n\\begin{document}\n" + portada +
           "\n{\\hypersetup{hidelinks}\\tableofcontents}\n\\clearpage\n" + cuerpo + "\n\\end{document}\n")
    tex = tex.replace("␣", r"\esp{}")
    (AQUI / "articulo.tex").write_text(tex, encoding="utf-8")
    print("figuras:", nfig)
    r = subprocess.run(["latexmk", "-xelatex", "-interaction=nonstopmode", "-halt-on-error", "articulo.tex"],
                       cwd=AQUI, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("ERROR, mira articulo.log" if r.returncode else "PDF listo:", AQUI / "articulo.pdf")
    return r.returncode


if __name__ == "__main__":
    raise SystemExit(main())
