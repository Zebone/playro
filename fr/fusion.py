#!/usr/bin/env python3
"""fusion.py LOT.en PARTIEL.txt -> écrit LOT.fr : les lignes qui sont exactement un nom de compétence sont traduites
automatiquement (dictionnaire des noms), les autres viennent dans l'ordre de PARTIEL.txt."""
import sys, glob, re
from pathlib import Path
R = Path('/home/claude/playro/fr/trad')
ns = {}; exec((R / 'competences-noms.py').read_text(), ns); N = ns['T']
noms = set(l for f in glob.glob(str(R / 'lots/1-competences-noms-*.en')) for l in open(f).read().split('\n') if l)
en = Path(sys.argv[1]).read_text().rstrip('\n').split('\n')
part = Path(sys.argv[2]).read_text().rstrip('\n').split('\n')
NL = {k.lower(): v for k, v in N.items()}
def auto(e):
    m = re.fullmatch(r'(\{\d+\})?\^CC3399Requirement: (.*?)( ?)\^000000', e)
    if not m: return None
    parts = re.split(r'(,\\n|, )', m.group(2)); res = []
    for x in parts:
        if x in (', ', ',\\n'): res.append(x); continue
        mm = re.fullmatch(r'(.*?)( \{\d+\})?', x); nom = mm.group(1)
        t = N.get(nom) or NL.get(nom.lower())
        if t is None:
            if nom in noms: t = nom
            else: return None
        res.append(t + (mm.group(2) or ''))
    return (m.group(1) or '') + '^CC3399Prérequis : ' + ''.join(res) + m.group(3) + '^000000'
out, i = [], 0
for e in en:
    a = auto(e)
    if e in noms:
        out.append(N.get(e, e))
    elif a:
        out.append(a)
    else:
        out.append(part[i]); i += 1
assert i == len(part), f'{len(part)} lignes fournies, {i} utilisées'
Path(sys.argv[1]).with_suffix('.fr').write_text('\n'.join(out) + '\n')
print(f'{len(en)} lignes, {len(en)-i} automatiques')

if len(sys.argv) > 3:
    print('\n'.join(e for e in en if e not in noms and not auto(e)))
