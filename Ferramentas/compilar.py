"""Gera a imagem traduzida a partir do disco japonês em ROM/."""
import struct
import re
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import disco
import fonte
import imagens
import formato
import textos

ROOT = textos.ROOT
TARGET = ROOT / 'Edicoes' / 'Charumera-PTBR.bin'
PATCH = ROOT / 'Patches' / 'Charumera-PTBR.ppf'
EVT = '/RAHMEN/EVT_DATA.CVF'
RPS = '/RAHMEN/RMN_OBJE.RPS'
FONT = '/RAHMEN/KITCHEN.CVF'
RPS_LIMIT = 0x50000          # o jogo carrega o arquivo de menus num espaço deste tamanho


def width(japanese, kind):
    """Letras por linha. Os balões das cenas se ajustam ao texto; as caixas dos menus"""
    # são fixas e cortam no meio da palavra: valem as medidas do original.
    if kind == 'ev':
        return 36
    lines = japanese.split('@?')[0].split('\r\n')
    longest = 2 * max(map(len, lines))
    return max(longest, 20)



# mensagens do cartão de memória: caixa de 16 quadrados
MEMCARD = range(5062, 5083)
# painel de ajuda ao lado das telas de receita: 10 quadrados
PANEL = range(4990, 5004)


def limit(number, size):
    if number in PANEL:
        return 20
    return min(size, 32) if number in MEMCARD else size


def keep_chars(originals, translated, executable):
    """Kanji que ainda aparecem na tela e, por isso, não podem ser redesenhados."""
    keep = set()
    for number, _, japanese in originals:
        # 5011 a 5060 são as páginas de kanji do teclado de nomes
        if number not in translated and not 5011 <= number <= 5060:
            keep.update(japanese)
    for chunk in re.findall(rb'(?:[\x81-\x9f\xe0-\xea][\x40-\xfc]|[ -~\r\n])+\x00', executable):
        try:
            text = chunk[:-1].decode('cp932')
        except UnicodeDecodeError:
            continue
        keep.update(text)
    return keep


def encode(writer, text, size):
    """Texto traduzido -> bytes do jogo, com quebra de linha e opções de escolha."""
    out = []
    for segment in text.split('@?'):
        lines = []
        for part in segment.split('|'):
            lines += textwrap.wrap(part, size, break_on_hyphens=False) or ['']
        out.append(b'\r\n'.join(writer.line(line) for line in lines))
    return b'@?'.join(out)


def patch_executable(writer, data):
    """Nomes e descrições dos ingredientes: tabela de tamanho fixo dentro do programa."""
    for row in (ROOT / 'Textos' / 'exe.txt').read_text('utf-8').splitlines():
        offset, _, text = row.partition(' ')
        start = int(offset, 16)
        size = data.index(0, start) - start
        if size == 60:       # descrição: três linhas de 10 quadrados, sem marca de quebra
            lines = textwrap.wrap(text, 20, break_on_hyphens=False)
            assert len(lines) <= 3, f'{offset}: passa de 3 linhas: {lines}'
            value = b''.join(writer.line(line.ljust(20)) for line in lines)
        else:
            value = writer.line(text)
        assert len(value) <= size, f'{offset}: {len(value)} bytes para {size}: {text}'
        data[start:start + size] = value.ljust(size, b'\0')


def write_patch(original, patched):
    """Gera o PPF3 e confere que ele reconstrói a ROM traduzida."""
    assert len(original) == len(patched), 'a ROM mudou de tamanho'
    ppf = bytearray(b'PPF30' + bytes([2]) + b'Charumera PT-BR SLPS-02415'.ljust(50) + bytes(4))
    for start in range(0, len(original), 2352):
        old, new = original[start:start + 2352], patched[start:start + 2352]
        i = 0
        while old != new and i < len(old):
            if old[i] == new[i]:
                i += 1
                continue
            end = i + 1
            while end < len(old) and end - i < 255 and old[end] != new[end]:
                end += 1
            ppf += struct.pack('<QB', start + i, end - i) + new[i:end]
            i = end
    test, i = bytearray(original), 60
    while i < len(ppf):
        position, size = struct.unpack_from('<QB', ppf, i)
        test[position:position + size] = ppf[i + 9:i + 9 + size]
        i += 9 + size
    assert test == patched, 'o patch não reconstrói a ROM traduzida'
    PATCH.parent.mkdir(exist_ok=True)
    PATCH.write_bytes(ppf)
    print(f'patch: {len(ppf)} bytes -> {PATCH}')


def main():
    disc = disco.Disc(next((ROOT / 'ROM').glob('*.bin')))
    originals = textos.originals()
    translated = textos.translations()
    wanted = {japanese: (translated[n], limit(n, width(japanese, kind))) for n, kind, japanese in originals if n in translated}
    program = next(name for name in disc.files() if 'SLPS' in name)
    executable = bytearray(disc.file(program))
    font = bytearray(disc.file(FONT))
    writer = fonte.Writer(font, keep_chars(originals, translated, executable))
    count = 0

    def block(pl, share):
        nonlocal count
        new = {}
        for pos, raw in formato.strings(pl).items():
            found = wanted.get(raw.decode('cp932'))
            if found:
                new[pos] = encode(writer, *found)
        count += len(new)
        return formato.rebuild_pl(pl, new, share) if new else pl

    def archive(rp, share=False):
        return formato.join_rp(rp, [block(pl, share) for pl in formato.split_rp(rp)[1]])

    events = disc.file(EVT)
    events = formato.join_cvf(events, [archive(e) for e in formato.split_cvf(events)])
    menus = archive(disc.file(RPS), share=True)
    assert len(menus) <= RPS_LIMIT, f'menus: {len(menus)} bytes, limite {RPS_LIMIT}'
    patch_executable(writer, executable)
    writer.install(font)
    imagens.patch(font)

    disc.write(program, bytes(executable))

    disc.write(RPS, menus)
    disc.write(EVT, events)
    disc.write(FONT, bytes(font))
    TARGET.parent.mkdir(exist_ok=True)
    disc.save(TARGET)
    write_patch(next((ROOT / 'ROM').glob('*.bin')).read_bytes(), TARGET.read_bytes())
    print(f'{count} textos, {len(writer.pairs)} quadrados, menus {len(menus)}/{RPS_LIMIT}, '
          f'eventos {len(events)}, {len(disc.changed)} setores -> {TARGET}')


if __name__ == '__main__':
    main()
