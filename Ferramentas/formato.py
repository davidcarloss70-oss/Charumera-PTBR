"""Leitura e reconstrução dos arquivos de texto do Charumera.

EVT_DATA.CVF  = tabela de setores + vários blocos RP
RP            = 'RP\\x1a\\x04', quantidade, tabela de posições (em meias-palavras) + blocos PL
PL            = roteiro: cabeçalho de ponteiros, código, tabela de falas, falas,
                lista de realocação e nomes. Todo ponteiro vale posição/2.
"""
import re
import struct

JAPANESE = re.compile('[\u3000-\u30ff\u4e00-\u9fff\uff00-\uffef]')


def u32(b, o):
    return struct.unpack_from('<I', b, o)[0]


def u16(b, o):
    return struct.unpack_from('<H', b, o)[0]


def pointers(p):
    """Posições (em bytes) de todos os ponteiros de um bloco PL."""
    found = {o for o in range(4, 44, 4) if u32(p, o)}
    reloc = u32(p, 32) * 2
    end = u32(p, 4) * 2
    for o in range(reloc, end, 2):
        if not u16(p, o):
            break
        found.add(u16(p, o) * 2)
    # tabelas de nomes depois da lista de realocação
    start = min(u32(p, 12), u32(p, 20)) * 2
    o, names = (start + 3) & ~3, len(p)
    while o < min(names, len(p) - 3):
        t = u32(p, o) * 2
        if 0 < t <= len(p):
            found.add(o)
            # as tabelas terminam onde começa o primeiro nome apontado
            if o < t and p[t:t + 1].isalpha():
                names = min(names, t)
        o += 4
    return found, reloc


def strings(p):
    """{posição: bytes} das falas em japonês apontadas por um bloco PL."""
    slots, _ = pointers(p)
    out = {}
    for o in slots:
        t = u32(p, o) * 2
        # ponteiro para o meio de uma fala (há dois no original) não conta
        if not 0 < t < len(p) or t in out or p[t - 1]:
            continue
        end = p.find(0, t)
        if end <= t:
            continue
        try:
            text = bytes(p[t:end]).decode('cp932')
        except UnicodeDecodeError:
            continue
        if JAPANESE.search(text) and not any(ord(c) < 32 and c not in '\r\n\t' for c in text):
            out[t] = bytes(p[t:end])
    return out


def rebuild_pl(p, new, share=False):
    """Troca as falas ({posição: bytes novos}) e corrige todos os ponteiros.

    Com share, falas iguais no mesmo bloco passam a apontar para uma cópia só.
    """
    slots, reloc = pointers(p)
    old = strings(p)
    out, last, cuts, first, same = bytearray(), 0, [], {}, {}
    for t in sorted(new):
        size = (len(old[t]) + 2) & ~1          # texto + NUL, alinhado em 2
        if share and new[t] in first:
            same[t] = first[new[t]]
            value = b''
        else:
            first[new[t]] = t
            value = new[t] + b'\0'
        while len(value) < size % 4 or (len(value) - size) % 4:
            value += b'\0'
        if not share:
            while len(value) < size:
                value += b'\0'
        out += p[last:t] + value
        last = t + size
        cuts.append((t, last, len(value) - size))
    out += p[last:]

    def moved(pos):
        pos = same.get(pos, pos)
        for start, end, _ in cuts:
            if start < pos < end:
                pos = start
                break
        return pos + sum(d for _, end, d in cuts if end <= pos)

    for o in slots:
        struct.pack_into('<I', out, moved(o), moved(u32(p, o) * 2) // 2)
    o = reloc
    while o + 1 < len(p) and u16(p, o):
        struct.pack_into('<H', out, moved(o), moved(u16(p, o) * 2) // 2)
        o += 2
    return bytes(out)


def split_rp(rp):
    count = u32(rp, 4)
    offs = [u32(rp, 12 + 4 * i) * 2 for i in range(count + 1)]
    return offs, [rp[offs[i]:offs[i + 1]] for i in range(count)]


def join_rp(rp, parts):
    offs, old = split_rp(rp)
    head = bytearray(rp[:offs[0]])
    pos, body = offs[0], b''
    for i, part in enumerate(parts):
        struct.pack_into('<I', head, 12 + 4 * i, pos // 2)
        body += part
        pos += len(part)
    struct.pack_into('<I', head, 12 + 4 * len(parts), pos // 2)
    return bytes(head) + body + rp[offs[-1]:].rstrip(b'\0')


def split_cvf(data):
    """[bytes de cada entrada] de um arquivo CVF."""
    out = []
    for i in range(512):
        value = u32(data, i * 4)
        count, start = value & 255, value >> 8
        if not count:
            break
        out.append(data[start * 2048:(start + count) * 2048])
    return out


def join_cvf(data, entries):
    head = bytearray(data[:2048])
    sector, body = 1, b''
    for i, entry in enumerate(entries):
        count = (len(entry) + 2047) // 2048
        assert count < 256, 'entrada grande demais'
        struct.pack_into('<I', head, i * 4, sector << 8 | count)
        body += entry.ljust(count * 2048, b'\0')
        sector += count
    return bytes(head) + body
