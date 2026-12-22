"""Redesenha em português as imagens com texto japonês de KITCHEN.CVF.

Trabalha direto nos índices de cor de cada imagem TIM: apaga o japonês com o
fundo e escreve o texto novo com cores que o próprio botão já usa. As paletas
ficam na memória de vídeo, por isso os índices abaixo foram medidos no jogo.
"""
import collections
import struct

from PIL import Image, ImageDraw, ImageFont

import fonte

TTF = 'C:/Windows/Fonts/ARIALNB.TTF'


def u32(b, o):
    return struct.unpack_from('<I', b, o)[0]


class Sheet:
    """Uma imagem TIM dentro do arquivo, editável ponto a ponto."""

    def __init__(self, data, offset):
        assert u32(data, offset) == 0x10, f'TIM não encontrado em {offset:#x}'
        flags = u32(data, offset + 4)
        p = offset + 8
        self.clut = []
        if flags & 8:
            colors = struct.unpack_from('<H', data, p + 8)[0]
            self.clut = list(struct.unpack_from(f'<{colors}H', data, p + 12))
            p += u32(data, p)
        x, y, words, h = struct.unpack_from('<4H', data, p + 4)
        self.data, self.start, self.h = data, p + 12, h
        self.bpp = (4, 8, 16)[flags & 7]
        self.w = words * 16 // self.bpp

    def get(self, x, y):
        n = y * self.w + x
        if self.bpp == 4:
            return self.data[self.start + n // 2] >> (4 * (n & 1)) & 15
        if self.bpp == 8:
            return self.data[self.start + n]
        return struct.unpack_from('<H', self.data, self.start + 2 * n)[0]

    def put(self, x, y, value):
        if not (0 <= x < self.w and 0 <= y < self.h):
            return
        n = y * self.w + x
        if self.bpp == 4:
            shift = 4 * (n & 1)
            i = self.start + n // 2
            self.data[i] = self.data[i] & ~(15 << shift) & 255 | value << shift
        elif self.bpp == 8:
            self.data[self.start + n] = value
        else:
            struct.pack_into('<H', self.data, self.start + 2 * n, value)

    def common(self, box):
        x0, y0, x1, y1 = box
        return collections.Counter(self.get(x, y) for y in range(y0, y1) for x in range(x0, x1)).most_common()

    def fill(self, box, value):
        x0, y0, x1, y1 = box
        for y in range(y0, y1):
            for x in range(x0, x1):
                self.put(x, y, value)


def pixel_text(text):
    """Pontos do texto com a fonte estreita das falas (6 pontos por letra)."""
    points = {(i * 6 + x, y) for i, c in enumerate(text) for x, y in fonte.pixels(c)}
    return points, len(text) * 6 - 1, 2, 10


def ttf_text(text, width, size):
    """Pontos do texto em Arial estreita, reduzindo o tamanho até caber."""
    while True:
        font = ImageFont.truetype(TTF, size)
        image = Image.new('1', (400, 60))
        ImageDraw.Draw(image).text((5, 5), text, font=font, fill=1)
        left, top, right, bottom = image.getbbox()
        if right - left <= width or size <= 7:
            break
        size -= 1
    points = {(x - left, y - top) for y in range(top, bottom) for x in range(left, right) if image.getpixel((x, y))}
    return points, right - left, 0, bottom - top


def write(sheet, box, text, ink, outline=None, size=None, align='center'):
    """Escreve dentro da caixa; com size usa Arial, sem size usa a fonte estreita."""
    x0, y0, x1, y1 = box
    margin = 2 if outline is not None else 0
    points, width, top, bottom = ttf_text(text, x1 - x0 - margin, size) if size else pixel_text(text)
    if width > x1 - x0 - margin:
        points, width, top, bottom = ttf_text(text, x1 - x0 - margin, 11)
    ox = x0 + ((x1 - x0 - width) // 2 if align == 'center' else 1)
    oy = y0 + (y1 - y0 - (bottom - top)) // 2 - top
    if outline is not None:
        for x, y in points:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    sheet.put(ox + x + dx, oy + y + dy, outline)
    for x, y in points:
        sheet.put(ox + x, oy + y, ink)


# Placas do mapa (imagem 17): duas colunas de 120x24.
MAP = [('Naruto Leste', 'Naruto Oeste'), ('Vila Akatsuki', 'Sob o Viaduto'), ('Conjunto Doremi', 'Mercado de Peixe'),
       ('Rua dos Fundos', 'Zona Industrial'), ('Ladeira da Vista', 'Termas Naruto'), ('Rua do Colégio', 'Bairro Menma'),
       ('Beira do Rio', 'Armazéns Tijolo'), ('Rua da Escola', 'Templo Manpuku'), ('Zoo Amizade', 'Galeria Estação'),
       ('Bairro Yonaki', 'Rua Prefeitura')]

# Placas das ruas (imagens 20, 22, ... 58), na ordem em que aparecem.
E, O, GD, ES, YO, PM = 'Naruto Leste', 'Naruto Oeste', 'Sob o Viaduto', 'Rua da Escola', 'Bairro Yonaki', 'Rua Prefeitura'
FU, TM, GA, AK, DR, IN = 'Rua dos Fundos', 'Templo Manpuku', 'Galeria Estação', 'Vila Akatsuki', 'Conj. Doremi', 'Zona Industrial'
CO, PX, MM, LV, BR, AR = 'Rua do Colégio', 'Mercado Peixe', 'Bairro Menma', 'Ladeira Vista', 'Beira do Rio', 'Armazéns Tijolo'
TN, ZO = 'Termas Naruto', 'Zoo Amizade'
STREETS = [
    [E, GD, ES, YO, PM, 'Raimeiken', 'Gokuraku Hanten'],
    [O, FU, TM, GA, PM, 'Elétrica Tada', 'Café Guatemala'],
    [AK, TM, 'Sítio'],
    [GD, E, GA, PM],
    [DR, IN, CO],
    [PX, MM, 'Mercearia'],
    [FU, O, LV, BR, YO, 'Imob. Yokotori', 'Cantina Inoue'],
    [IN, DR, AR],
    [LV, FU, TN],
    [TN, LV, TM, 'Ateliê da Serra', 'Pousada Tamaya'],
    [CO, DR, ZO],
    [MM, PX, ES, GA, 'Tofu Yamada', 'Massas Kawada'],
    [BR, FU, ZO, 'Cabana Velha'],
    [AR, IN, ZO, YO],
    [ES, E, MM, YO, 'Casa da Enguia'],
    [TM, O, AK, TN, 'Jidai-do'],
    [ZO, CO, BR, AR, 'Baika-tei'],
    [GA, O, GD, MM, 'Quitanda', 'Açougue Koba', 'Peixes Yamada', 'Kingin-do'],
    [YO, E, FU, AR, ES, PM, 'Tabacaria', 'Casa do Tio'],
    [PM, E, O, GD, YO, 'Koishiya', 'Yakiniku Burat'],
]
# Menus suspensos (imagem 1): caixa de cada linha.
POPUP = [('Salvar', (272, 112, 324, 122)), ('Carregar', (272, 122, 324, 131)), ('Sistema', (272, 131, 328, 140)),
         ('Pronto', (276, 140, 334, 149)), ('Refazer', (276, 149, 334, 158)), ('Trocar', (272, 166, 336, 175)),
         ('Renomear', (272, 175, 336, 184)), ('Apagar lámen', (272, 184, 344, 193))]

# Título de cada faixa: (texto, caixa).
RANKS = [('Lámen', (334, 138, 381, 150)), ('Supremo', (336, 151, 360, 164)),
         ('Novato no', (384, 160, 444, 172)), ('Falado no', (384, 172, 432, 184)), ('', (408, 184, 423, 196)),
         ('Craque do', (360, 196, 396, 208)), ('Astro do', (360, 208, 396, 220)),
         ('Nº 1 do', (360, 220, 408, 232)), ('Lenda do', (360, 232, 396, 244)),
         ('', (408, 196, 434, 244))]


def offsets(data):
    """Posições de todas as imagens TIM do arquivo, na ordem."""
    found, o = [], 0
    while (o := data.find(b'\x10\0\0\0', o)) >= 0:
        end = tim_end(data, o) if not o % 4 else None
        if end:
            found.append(o)
        o = end or o + 1
    return found


def tim_end(b, o):
    if o + 20 > len(b) or u32(b, o + 4) not in (0, 1, 2, 3, 8, 9):
        return None
    p = o + 8
    for is_clut in ((True, False) if u32(b, o + 4) & 8 else (False,)):
        if p + 12 > len(b):
            return None
        n = u32(b, p)
        w, h = struct.unpack_from('<2H', b, p + 8)
        if n != 12 + w * h * 2 or not w or not h or p + n > len(b):
            return None
        p += n
    return p


def banners(sheet):
    """As quatro faixas onduladas de parabéns: o texto acompanha a onda."""
    color = [((c & 31), (c >> 5 & 31), (c >> 10 & 31)) for c in sheet.clut]
    red = lambda i: color[i][0] > 8 and color[i][1] < 8 and color[i][2] < 12
    white = max(range(len(color)), key=lambda i: sum(color[i]) if sheet.clut[i] else -1)
    points, width, top, bottom = ttf_text('Parabéns!!', 62, 13)
    for y0, y1 in ((92, 114), (115, 137), (137, 160), (163, 186)):
        middle = {}
        for x in range(642, 713):
            reds = [y for y in range(y0, y1) if red(sheet.get(x, y))]
            if not reds:
                continue
            middle[x] = (reds[0] + reds[-1]) // 2
            paint = collections.Counter(sheet.get(x, y) for y in reds).most_common(1)[0][0]
            for y in range(reds[0], reds[-1] + 1):
                if not red(sheet.get(x, y)):
                    sheet.put(x, y, paint)
        left = (min(middle) + max(middle) - width) // 2
        for x, y in points:
            if left + x in middle:
                sheet.put(left + x, middle[left + x] - (bottom - top) // 2 + y - top, white)


def patch(data):
    found = offsets(bytes(data))
    sheet_at = found.__getitem__
    menu = Sheet(data, sheet_at(1))

    # Abas: quatro quadros de 16x16 por palavra.
    menu.fill((96, 112, 184, 160), 0)
    for row, cells in enumerate((('A', 'Ç', 'Ã', 'O'), ('L', 'Á', 'ME', 'N'), ('M', 'E', 'N', 'U'))):
        for k, text in enumerate(cells):
            box = (96 + 24 * k, 112 + 16 * row, 112 + 24 * k, 128 + 16 * row)
            write(menu, box, text, 15, size=14)

    for text, box in POPUP:
        for y in range(box[1], box[3]):
            for x in range(box[0], box[2]):
                if menu.get(x, y) not in (0,):
                    menu.put(x, y, 8)
        write(menu, box, text, 31)

    for text, box in RANKS:
        menu.fill(box, 0)
        if text:
            write(menu, box, text, 15, size=11)

    # Abas do teclado de nomes e botões de apagar e inserir.
    for text, box in (('Hiragana', (320, 0, 372, 10)), ('Katakana', (320, 10, 372, 20)), ('A-Z 0-9', (320, 20, 372, 30)),
                      ('Comuns', (320, 30, 372, 40)), ('Kanji', (320, 40, 352, 50))):
        for y in range(box[1], box[3]):
            for x in range(box[0], box[2]):
                if menu.get(x, y) != 0:
                    menu.put(x, y, 8)
        write(menu, box, text, 31)
    for text, box in (('APG', (227, 230, 245, 238)), ('INS', (251, 242, 269, 250))):
        menu.fill(box, 8)
        write(menu, box, text, 31, size=9)

    # Botões de confirmar e de abrir os kanjis.
    for text, box, paper, ink in (('OK', (305, 70, 326, 78), 166, 172), ('Kanji', (307, 103, 327, 112), 191, 203)):
        menu.fill(box, paper)
        write(menu, box, text, ink, size=9)

    # Rótulo vertical do caldo na tela de ingredientes.
    box = (228, 82, 241, 112)
    paper = menu.common(box)[0][0]
    ink = next(v for v, _ in menu.common(box)[1:])
    menu.fill(box, paper)
    # "DASHI" em pé, com letras de 3x5.
    tiny = ('##.#.##.##.###.', '.#.#.#####.##.#', '.###...#...###.', '#.##.#####.##.#', '###.#..#..#.###')
    for n, letter in enumerate(tiny):
        for k, dot in enumerate(letter[:15]):
            if dot == '#':
                menu.put(box[0] + 5 + k % 3, box[1] + 1 + 6 * n + k // 3, ink)
    # Rótulo das coberturas.
    menu.fill((227, 129, 239, 140), 8)
    write(menu, (227, 129, 239, 140), '+', 31, size=13)

    # Quadros grandes: uma faixa escura com o nome em branco.
    for text, x, white, black in (('Dormir', 985, 155, 184), ('Carrinho', 1059, 191, 220),
                                  ('Loja', 1133, 193, 206), ('Nº 1', 1207, 103, 118)):
        menu.fill((x + 4, 196, x + 58, 212), black)
        write(menu, (x + 4, 196, x + 58, 212), text, white)

    # Botões da tela de salvar e carregar.
    save = Sheet(data, sheet_at(7))
    light = lambda i: sum((save.clut[i] >> s) & 31 for s in (0, 5, 10))
    for text, box in (('Salvar', (5, 4, 49, 18)), ('Carregar', (68, 4, 115, 18))):
        used = [v for v, n in save.common(box) if n > 4]
        red = used[0]
        save.fill(box, red)
        write(save, box, text, max(used, key=light), outline=min(used, key=light))

    # Menu de receitas em cinza (imagem 0).
    gray = Sheet(data, sheet_at(0))
    level = lambda i: sum((gray.clut[i] >> s) & 31 for s in (0, 5, 10))
    for text, box in (('Trocar', (57, 16, 128, 25)), ('Renomear', (57, 25, 128, 34)), ('Apagar lámen', (57, 34, 128, 43))):
        used = [v for v, n in gray.common(box) if n > 4]
        paper = used[0]
        gray.fill(box, paper)
        write(gray, box, text, min(used, key=level))

    banners(Sheet(data, sheet_at(13)))

    # Título (16 bits, fundo branco).
    title = Sheet(data, sheet_at(11))
    for text, box in (('Novo jogo', (78, 162, 142, 176)), ('Continuar', (78, 176, 142, 190))):
        white = title.common(box)[0][0]
        title.fill(box, white)
        write(title, box, text, 0x8000 | 0, align='left')

    # Mapa: fundo de cada placa é o ponto mais comum entre as vinte.
    chart = Sheet(data, sheet_at(17))
    plates = [(320 + 120 * c, 24 * r) for r in range(10) for c in range(2)]
    # Só os vermelhos (16 a 31) valem como fundo; o resto é letra.
    background = {}
    for y in range(24):
        paper = 24
        for x in range(120):
            reds = collections.Counter(v for px, py in plates if 16 <= (v := chart.get(px + x, py + y)) < 32)
            paper = reds.most_common(1)[0][0] if reds else paper
            background[x, y] = paper
    for (px, py), name in zip(plates, [n for pair in MAP for n in pair]):
        for y in range(3, 22):
            for x in range(2, 118):
                chart.put(px + x, py + y, background[x, y])
        write(chart, (px + 2, py + 6, px + 118, py + 18), name, 49, outline=9)
    for text, box in (('Mapa Charamela', (583, 133, 681, 145)), ('Ver fama', (577, 207, 646, 220))):
        chart.fill(box, 49)
        write(chart, box, text, 9, size=12)
    box = (566, 181, 676, 199)
    red = chart.get(563, 190)
    chart.fill(box, red)
    write(chart, (box[0], box[1] + 3, box[2], box[3] - 3), 'Casa do Tio', 49, outline=9)

    # Placas das ruas.
    for n, names in enumerate(STREETS):
        sheet = Sheet(data, sheet_at(20 + 2 * n))
        rows, run = [], None
        paper = sheet.common((0, 0, 92, 128))[0][0]
        for y in range(132):
            lit = sum(sheet.get(x, y) >= 8 for x in range(92))
            if lit and run is None:
                run = y
            elif not lit and run is not None:
                rows.append((run, y))
                run = None
        assert len(rows) == len(names), f'placas {20 + 2 * n}: {len(rows)} linhas, {len(names)} nomes'
        for (top, bottom), name in zip(rows, names):
            box = (0, max(0, top - 1), 92, bottom + 1)
            sheet.fill(box, paper)
            write(sheet, box, name, 15)
