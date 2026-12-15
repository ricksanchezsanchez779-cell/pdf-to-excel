"""Gera imagem de 'prova de formato' (planilha estilo Excel) com dados 100% ficticios."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

OUT = Path(r"C:\Users\ll408\AppData\Local\Temp\opencode\pdf2xls\proof-format.png")
W, H = 1240, 720
BG = "#ffffff"
GRID = "#d9dee7"
HEAD = "#1f4e79"
TXT = "#1c2536"
SUB = "#5b6b86"

f = lambda s: ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", s)
fb = lambda s: ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", s)

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

cols = [("A", 90), ("B", 300), ("C", 470), ("D", 620)]
xs = [0]
for _, w in cols:
    xs.append(xs[-1] + w)
xs[-1] = 980

# barra de titulo
d.rectangle([0, 0, W, 34], fill="#f3f4f7")
d.text((14, 9), "catalogo-secao-01.xlsx  —  Excel", font=f(13), fill=SUB)

top = 34
# letras das colunas
for i, (letter, w) in enumerate(cols):
    d.rectangle([xs[i], top, xs[i+1], top+26], fill="#eef1f6", outline=GRID)
    d.text((xs[i] + w//2 - 5, top + 6), letter, font=f(12), fill=SUB)

head_y = top + 26
head_h = 40
headers = ["Código", "Produto", "Aplicação", "Página"]
for i, h in enumerate(headers):
    d.rectangle([xs[i], head_y, xs[i+1], head_y+head_h], fill=HEAD, outline="#173a5c")
    d.text((xs[i]+10, head_y+12), h, font=fb(14), fill="#ffffff")

rows = [
    ("1042", "REFLETOR TRASEIRO LED", "CARROCERIA MOD. A — 2019+", "1"),
    ("1043", "REFLETOR TRASEIRO LED", "CARROCERIA MOD. A — 2019+", "1"),
    ("2210", "LANTERNA LATERAL ÂMBAR", "CARROCERIA MOD. B — 2015 a 2022", "1"),
    ("3388", "LANTERNA DE PLACA", "UNIVERSAL", "2"),
    ("3390", "LANTERNA DE PLACA", "UNIVERSAL", "2"),
    ("4102", "FAROL AUXILIAR", "MOD. C — 2020+", "2"),
    ("4103", "FAROL AUXILIAR", "MOD. C — 2020+", "2"),
    ("5577", "PISCA DIANTEIRO", "MOD. D — 2018 a 2021", "3"),
    ("6120", "LUZ DE RÉ", "MOD. E — 2016+", "3"),
    ("6121", "LUZ DE RÉ", "MOD. E — 2016+", "3"),
    ("7388", "SUPORTE DE FAROL", "MOD. F — 2021+", "3"),
    ("8210", "CONJUNTO ÓPTICO", "MOD. G — 2022+", "4"),
]
row_h = 36
y = head_y + head_h
for r in rows:
    for i, val in enumerate(r):
        d.rectangle([xs[i], y, xs[i+1], y+row_h], outline=GRID, fill=BG)
        d.text((xs[i]+10, y+10), val, font=f(13), fill=TXT)
    y += row_h

# aba lateral: Checks
px = 1000
d.rectangle([px, top, W-14, top+150], fill="#f7f9fc", outline=GRID)
d.text((px+14, top+12), "Checks", font=fb(14), fill=HEAD)
checks = [
    ("Itens no PDF", "12"),
    ("Linhas na planilha", "12"),
    ("Códigos duplicados", "0"),
    ("Células em branco", "0"),
    ("Conferência visual", "OK"),
]
cy = top + 40
for k, v in checks:
    d.text((px+14, cy), k, font=f(12), fill=SUB)
    d.text((W-60, cy), v, font=fb(12), fill="#1a7f4b")
    cy += 22

# rodape tipo excel
d.rectangle([0, H-46, W, H], fill="#f3f4f7")
tabs = [("Data", True), ("Checks", False), ("Notes", False)]
tx = 16
for name, active in tabs:
    tw = 90
    d.rectangle([tx, H-44, tx+tw, H], fill="#ffffff" if active else "#e9edf3", outline=GRID)
    d.text((tx+14, H-32), name, font=fb(12) if active else f(12), fill=HEAD if active else SUB)
    tx += tw
d.line([0, H-46, W, H-46], fill=GRID)

img.save(OUT)
print("ok", OUT, OUT.stat().st_size)
