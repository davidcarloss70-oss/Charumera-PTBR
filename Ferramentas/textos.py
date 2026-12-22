"""Lê o original e as traduções (Textos/pt/*.txt: 'número texto', | força quebra de linha)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def originals():
    return json.loads((ROOT / 'Textos' / 'original.json').read_text('utf-8'))


def translations():
    out = {}
    for path in sorted((ROOT / 'Textos' / 'pt').glob('*.txt')):
        for line in path.read_text('utf-8').splitlines():
            if line.strip():
                number, _, text = line.partition(' ')
                out[int(number)] = text.strip()
    return out
