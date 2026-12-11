#!/usr/bin/env python3
# Extrait d'une GRF (0x200) les fichiers dont le nom contient un des motifs donnés.
# usage: grfx.py FICHIER.grf DOSSIER_SORTIE motif1 motif2 ...
import os, struct, sys, zlib
grf, out, pats = sys.argv[1], sys.argv[2], [p.lower() for p in sys.argv[3:]]
with open(grf, 'rb') as f:
    head = f.read(46)
    if head[:15] != b'Master of Magic':
        sys.exit(f'{grf}: pas une GRF')
    off, seed, cnt, ver = struct.unpack('<IIII', head[30:46])
    cnt -= seed + 7
    print(f'{grf}: version {ver:#x}, {cnt} fichiers')
    if ver != 0x200:
        sys.exit('version non gérée')
    f.seek(off + 46)
    csz, usz = struct.unpack('<II', f.read(8))
    table = zlib.decompress(f.read(csz))
    p, n, ok, enc = 0, 0, 0, 0
    names = []
    while p < len(table) and n < cnt:
        e = table.index(b'\0', p)
        raw = table[p:e]; p = e + 1
        c, ca, u, flags, o = struct.unpack('<IIIBI', table[p:p + 17]); p += 17; n += 1
        name = raw.decode('cp949', 'replace').replace('\\', '/')
        names.append(f'{flags}\t{u}\t{name}')
        if not (flags & 1) or not any(x in name.lower() for x in pats):
            continue
        if flags & 6:
            enc += 1; continue
        f.seek(o + 46)
        data = f.read(ca)
        try:
            data = zlib.decompress(data[:c]) if c != u else data[:u]
        except zlib.error:
            enc += 1; continue
        dst = os.path.join(out, os.path.basename(grf), *name.split('/'))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        open(dst, 'wb').write(data); ok += 1
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, os.path.basename(grf) + '.liste.txt'), 'w', encoding='utf-8').write('\n'.join(names))
    print(f'extraits: {ok}, chiffrés/illisibles: {enc}')
