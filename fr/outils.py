#!/usr/bin/env python3
"""Traduction française de PlayRO (objets, compétences, quêtes, dialogues des PNJ).

  outils.py extraire <ROenglishRE> <racine PlayRO> <dossier lots>   -> écrit les lots *.en (textes anglais uniques)
  outils.py appliquer <ROenglishRE> <racine PlayRO> <dossier trad>  -> remplace l'anglais par le français (UTF-8)
  outils.py patch-client <racine PlayRO>                            -> le client lit l'UTF-8 ligne par ligne

Les traductions sont dans trad/*.py (dictionnaire T, clé = texte anglais du lot). Les nombres sont remplacés par {0}, {1}…
(les codes couleur ^RRGGBB restent tels quels) : « ATK +5 » et « ATK +10 » sont la même ligne « ATK +{0} ».
Le français garde les mêmes {n} (l'ordre peut changer) et les mêmes codes couleur.
"""
import re, sys, os
from pathlib import Path

LOT = 250
CHAINE = re.compile(rb'"((?:[^"\\\n]|\\.)*)"')
COULEUR = re.compile(r'(\^[0-9A-Fa-f]{6})')
NOMBRE = re.compile(r'\d+(?:[.,]\d+)?')
LETTRES = re.compile(r'[A-Za-z]{2}')
CMD_PNJ = re.compile(rb'^\s*(mes|select|prompt|menu|npctalk|dispbottom|announce|mapannounce|message|unittalk|input)\b|select\s*\(|prompt\s*\(')


def gabarit(s):
    """'ATK +5' -> ('ATK +{0}', ['5'])"""
    nums, parts = [], COULEUR.split(s)
    for i in range(0, len(parts), 2):
        def r(m):
            nums.append(m.group(0)); return '{%d}' % (len(nums) - 1)
        parts[i] = NOMBRE.sub(r, parts[i])
    return ''.join(parts), nums


def utile(s):
    t = s.strip()
    return bool(LETTRES.search(t)) and not (t.startswith('[') and t.endswith(']') and len(t) < 40)


def dec(b):
    return b.decode('latin-1')


# ---------------------------------------------------------------- sources
def sources(roe, racine):
    roe, racine = Path(roe), Path(racine)
    T = roe / 'Translation'
    sk = 'data/luafiles514/lua files/skillinfoz'
    return {
        'items': [T / m / 'SystemEN/LuaFiles514/itemInfo.lua' for m in ('Renewal', 'Pre-Renewal')],
        'skdesc': [T / 'Renewal' / sk / 'skilldescript.lub', T / 'Pre-Renewal/data/lua files/skillinfoz/skilldescript.lub'],
        'skinfo': [T / 'Renewal' / sk / 'skillinfolist.lub'],
        'sknames': [T / 'Pre-Renewal/data/skillnametable.txt', T / 'Renewal/data/skillnametable.txt'],
        'quetes': [T / 'Renewal/data/questid2display.txt'],
        'pnj': scripts_pnj(racine),
    }


def scripts_pnj(racine):
    srv, vus, out = racine / 'server', set(), []

    def conf(p):
        if p in vus or not p.exists():
            return
        vus.add(p)
        for l in p.read_text('latin-1').splitlines():
            m = re.match(r'\s*(import|npc):\s*(\S+)', l)
            if m:
                q = srv / m.group(2)
                (conf if m.group(1) == 'import' else lambda x: out.append(x) if x.exists() and x not in out else None)(q)
    conf(srv / 'npc/re/scripts_main.conf')
    extra = racine / 'ios/server-data/npc'
    if extra.exists():
        out += sorted(p for p in extra.rglob('*.txt'))
    return out


# ---------------------------------------------------------------- parcours : chaque texte traduisible
def chaines_items(data):
    cle = None
    for l in data.split(b'\n'):
        m = re.match(rb'\s*(\w+)\s*=', l)
        if m:
            cle = m.group(1)
        if cle in (b'identifiedDisplayName', b'unidentifiedDisplayName', b'identifiedDescriptionName', b'unidentifiedDescriptionName'):
            for c in CHAINE.finditer(l):
                yield ('objets-noms' if cle.endswith(b'DisplayName') else 'objets-desc'), c
        if re.match(rb'\s*\},?\s*\r?$', l) and cle and cle.endswith(b'DescriptionName'):
            cle = None


def chaines_skdesc(data):
    for l in data.split(b'\n'):
        if l.lstrip().startswith(b'"'):
            for c in CHAINE.finditer(l):
                yield 'competences-desc', c


def chaines_skinfo(data):
    for l in data.split(b'\n'):
        if re.match(rb'\s*SkillName\s*=', l):
            for c in CHAINE.finditer(l):
                yield 'competences-noms', c


def chaines_pnj(data):
    for l in data.split(b'\n'):
        s = l.lstrip()
        if s.startswith(b'//') or not CMD_PNJ.search(l):
            continue
        for c in CHAINE.finditer(l):
            yield 'pnj', c


PARCOURS = {'items': chaines_items, 'skdesc': chaines_skdesc, 'skinfo': chaines_skinfo, 'pnj': chaines_pnj}


def segments(cat, s):
    """Les morceaux à traduire d'une chaîne : les options d'un menu « a:b:c » sont traduites une à une."""
    return s.split(':') if cat == 'pnj' and ':' in s and len(s) < 400 else [s]


# ---------------------------------------------------------------- extraire
ORDRE = ['competences-noms', 'competences-desc', 'objets-noms', 'objets-desc', 'quetes', 'pnj']


def collecter(roe, racine):
    vus = {c: {} for c in ORDRE}

    def ajoute(cat, txt):
        for seg in segments(cat, txt):
            if utile(seg):
                k = gabarit(seg)[0]
                vus[cat][k] = vus[cat].get(k, 0) + 1
    src = sources(roe, racine)
    for kind, files in src.items():
        for f in files:
            if not f.exists():
                continue
            data = f.read_bytes()
            if kind == 'sknames':
                for l in data.split(b'\n'):
                    p = l.split(b'#')
                    if len(p) >= 2 and p[1].strip():
                        ajoute('competences-noms', dec(p[1].strip()).replace('_', ' '))
            elif kind == 'quetes':
                for rec, champ, txt in champs_quetes(data):
                    if champ in (1, 4, 5):
                        for ligne in txt.split('\n'):
                            ajoute('quetes', ligne.strip('\r'))
            else:
                for cat, c in PARCOURS[kind](data):
                    ajoute(cat, dec(c.group(1)))
    return vus


def champs_quetes(data):
    t = dec(data)
    champs = t.split('#')
    # enregistrements de 6 champs : id, titre, icône, image, description, résumé
    i = 0
    while i + 5 < len(champs):
        idc = champs[i].strip()
        if not idc.lstrip('/').isdigit() and not idc.isdigit():
            i += 1
            continue
        for k in (1, 4, 5):
            yield i, k, champs[i + k]
        i += 6


def extraire(roe, racine, dossier):
    dossier = Path(dossier)
    dossier.mkdir(parents=True, exist_ok=True)
    vus, n = collecter(roe, racine), 0
    for cat in ORDRE:
        # les plus fréquents d'abord, puis par ordre alphabétique (stable)
        cles = sorted(vus[cat], key=lambda k: (-vus[cat][k], k))
        for i in range(0, len(cles), LOT):
            nom = dossier / f'{ORDRE.index(cat) + 1}-{cat}-{i // LOT + 1:03d}.en'
            nom.write_text('\n'.join(cles[i:i + LOT]) + '\n', 'utf-8')
            n += 1
        print(f'{cat}: {len(cles)} textes, {(len(cles) + LOT - 1) // LOT} lots')
    print(f'{n} lots')


# ---------------------------------------------------------------- appliquer
def memoire(dossier):
    """Les traductions : fr/trad/*.py (dictionnaires T anglais -> français), clés au format des lots (nombres en {n})."""
    tm, err = {}, 0
    for f in sorted(Path(dossier).glob('*.py')):
        ns = {}
        exec(f.read_text('utf-8'), ns)
        for e, fr in ns.get('T', {}).items():
            if sorted(re.findall(r'\{\d+\}', e)) != sorted(re.findall(r'\{\d+\}', fr)) or \
               sorted(COULEUR.findall(e)) != sorted(COULEUR.findall(fr)):
                print(f'!! {f.name}: marqueurs différents : {e!r} -> {fr!r}'); err += 1; continue
            tm.setdefault(f.stem, {})[e] = fr
    for fr in sorted(Path(dossier).glob('lots/*.fr')):
        en, cat = fr.with_suffix('.en'), fr.stem.split('-', 1)[1].rsplit('-', 1)[0]
        if not en.exists():
            continue
        E, F = en.read_text('utf-8').rstrip('\n').split('\n'), fr.read_text('utf-8').rstrip('\n').split('\n')
        if len(E) != len(F):
            print(f'!! {fr.name}: {len(F)} lignes au lieu de {len(E)}, lot ignoré'); err += 1; continue
        for e, f in zip(E, F):
            if sorted(re.findall(r'\{\d+\}', e)) != sorted(re.findall(r'\{\d+\}', f)) or \
               sorted(COULEUR.findall(e)) != sorted(COULEUR.findall(f)):
                print(f'!! {fr.name}: marqueurs différents : {e!r} -> {f!r}'); err += 1; continue
            tm.setdefault(cat, {})[e] = f
    return tm, err


def traduire(tm, cat, s):
    out = []
    for seg in segments(cat, s):
        k, nums = gabarit(seg)
        f = tm.get(cat, {}).get(k)
        out.append(re.sub(r'\{(\d+)\}', lambda m: nums[int(m.group(1))], f) if f is not None else seg)
    return ':'.join(out)


def remplace(data, it, tm):
    """Remplace dans `data` (octets) chaque chaîne trouvée par sa traduction (UTF-8, guillemets échappés)."""
    morceaux, pos, n = [], 0, 0
    for cat, c in it:
        en = dec(c.group(1))
        fr = traduire(tm, cat, en)
        if fr != en:
            morceaux += [data[pos:c.start(1)], fr.replace('\\"', '"').replace('"', '\\"').encode('utf-8')]
            pos, n = c.end(1), n + 1
    return b''.join(morceaux + [data[pos:]]), n


def appliquer(roe, racine, dossier):
    tm, err = memoire(dossier)
    print(f'mémoire : {sum(map(len, tm.values()))} traductions ({err} erreurs)')
    total = 0
    for kind, files in sources(roe, racine).items():
        for f in files:
            if not f.exists():
                continue
            data = f.read_bytes()
            if kind == 'sknames':
                lignes, n = [], 0
                for l in data.split(b'\n'):
                    p = l.split(b'#')
                    if len(p) >= 2 and p[1].strip():
                        en = dec(p[1].strip()).replace('_', ' ')
                        fr = traduire(tm, 'competences-noms', en)
                        if fr != en:
                            p[1] = fr.replace(' ', '_').encode('utf-8'); n += 1
                    lignes.append(b'#'.join(p))
                new = b'\n'.join(lignes)
            elif kind == 'quetes':
                champs, n, faits = dec(data).split('#'), 0, set()
                for i, k, txt in list(champs_quetes(data)):
                    fr = '\n'.join(traduire(tm, 'quetes', l.rstrip('\r')) + ('\r' if l.endswith('\r') else '') for l in txt.split('\n'))
                    if fr != txt:
                        champs[i + k], n = fr, n + 1
                        faits.add(i + k)
                # le fichier mélange l'original (octets d'origine) et le français (UTF-8) : le client lit ligne par ligne
                new = b'#'.join(c.encode('utf-8') if j in faits else c.encode('latin-1') for j, c in enumerate(champs))
            else:
                new, n = remplace(data, PARCOURS[kind](data), tm)
            if n:
                f.write_bytes(new)
                total += n
                print(f'{n:6d}  {f}')
    print(f'{total} textes remplacés')


# ---------------------------------------------------------------- client : l'UTF-8 ligne par ligne
PATCH_OLD = '''pub fn decode_euc_kr(data: &[u8]) -> String {
    let (decoded, _, _) = encoding_rs::EUC_KR.decode(data);
    decoded.into_owned()
}'''
PATCH_NEW = '''pub fn decode_euc_kr(data: &[u8]) -> String {
    // traduction française : une ligne en UTF-8 valide est lue en UTF-8, les autres en EUC-KR comme avant
    let mut out = String::with_capacity(data.len());
    for line in data.split_inclusive(|&b| b == b'\\n') {
        match std::str::from_utf8(line) {
            Ok(s) => out.push_str(s),
            Err(_) => out.push_str(&encoding_rs::EUC_KR.decode(line).0),
        }
    }
    out
}'''


def patch_client(racine):
    f = Path(racine) / 'client/lib/formats/src/lua_table.rs'
    t = f.read_text('utf-8')
    if PATCH_NEW in t:
        print('client déjà patché'); return
    if PATCH_OLD not in t:
        sys.exit('decode_euc_kr a changé : patch à revoir')
    f.write_text(t.replace(PATCH_OLD, PATCH_NEW), 'utf-8')
    print('client patché (UTF-8)')


if __name__ == '__main__':
    a = sys.argv[1:]
    {'extraire': lambda: extraire(*a[1:4]), 'appliquer': lambda: appliquer(*a[1:4]),
     'patch-client': lambda: patch_client(a[1])}[a[0]]()
