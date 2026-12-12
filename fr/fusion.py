#!/usr/bin/env python3
"""fusion.py LOT.en PARTIEL.txt -> écrit LOT.fr : les lignes qui sont exactement un nom de compétence sont traduites
automatiquement (dictionnaire des noms), les autres viennent dans l'ordre de PARTIEL.txt."""
import sys, glob
from pathlib import Path
R = Path('/home/claude/playro/fr/trad')
ns = {}; exec((R / 'competences-noms.py').read_text(), ns); N = ns['T']
noms = set(l for f in glob.glob(str(R / 'lots/1-competences-noms-*.en')) for l in open(f).read().split('\n') if l)
en = Path(sys.argv[1]).read_text().rstrip('\n').split('\n')
part = Path(sys.argv[2]).read_text().rstrip('\n').split('\n')
out, i = [], 0
for e in en:
    if e in noms:
        out.append(N.get(e, e))
    else:
        out.append(part[i]); i += 1
assert i == len(part), f'{len(part)} lignes fournies, {i} utilisées'
Path(sys.argv[1]).with_suffix('.fr').write_text('\n'.join(out) + '\n')
print(f'{len(en)} lignes, {len(en)-i} noms automatiques')
