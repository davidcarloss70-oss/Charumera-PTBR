"""Gera Textos/original.json com cada fala japonesa, sem repetição, na ordem do jogo."""
import json
from pathlib import Path
import disco, formato

ROOT = Path(__file__).resolve().parents[1]
image = disco.Disc(next((ROOT / 'ROM').glob('*.bin')))
seen = {}
for entry in formato.split_cvf(image.file('/RAHMEN/EVT_DATA.CVF')):
    for block in formato.split_rp(entry)[1]:
        for _, value in sorted(formato.strings(block).items()):
            seen.setdefault(value.decode('cp932'), 'ev')
for block in formato.split_rp(image.file('/RAHMEN/RMN_OBJE.RPS'))[1]:
    for _, value in sorted(formato.strings(block).items()):
        seen.setdefault(value.decode('cp932'), 'menu')
out = [[i, kind, text] for i, (text, kind) in enumerate(seen.items())]
(ROOT / 'Textos' / 'original.json').write_text(json.dumps(out, ensure_ascii=False, indent=0), 'utf-8')
print(len(out), 'textos')
