"""Mostra os próximos textos ainda sem tradução: python Ferramentas/lote.py [quantos]"""
import json, sys
from pathlib import Path
from textos import ROOT, originals, translations

sys.stdout.reconfigure(encoding='utf-8')
done = translations()
# tabelas de teclado da tela de nomes (5008-5061) e restos binários: ficam como estão
SKIP = set(range(5008, 5062)) | {1087, 4981, 4982, 5083, 5086, 7084, 7085, 7086, 7087, 7088, 7593}
todo = [(i, t) for i, _, t in originals() if i not in done and i not in SKIP and not (len(t) == 1 and '｡' <= t <= 'ﾟ')]
print('faltam', len(todo))
for i, t in todo[:int(sys.argv[1]) if len(sys.argv) > 1 else 220]:
    print(i, t.replace('\r\n', '/'))
