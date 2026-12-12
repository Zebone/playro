#!/usr/bin/env bash
# Corrections pour compiler les serveurs Windows avec MinGW (GCC) : rien ne change pour les autres plateformes.
set -euo pipefail
cd "$(dirname "$0")/.."
f=server/src/common/winapi.cpp
grep -q "__try" "$f" && perl -0pi -e 's/__try/do/; s/__leave;/break;/g; s/__finally/while (0);/' "$f"
f=server/src/common/showmsg.cpp
# ra_embedded_log n'est défini que dans la partie non-Windows du fichier
grep -q "RA_EMBEDDED_WIN32" "$f" || perl -0pi -e 's/\n#ifdef _WIN32\n/\n#ifdef _WIN32\n#if defined(RA_EMBEDDED) \/\/ RA_EMBEDDED_WIN32\nFILE* ra_embedded_log = nullptr;\n#endif\n/' "$f"
grep -n "RA_EMBEDDED_WIN32" -A2 "$f"
