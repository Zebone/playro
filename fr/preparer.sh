#!/usr/bin/env bash
# Version française : patch du client (UTF-8), puis traduction de ROenglishRE et des scripts des PNJ avant la compilation.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 fr/outils.py patch-client .
out=build/english
if [ ! -d "$out/ROenglishRE/.git" ]; then
	mkdir -p "$out"
	git clone --depth 1 --filter=blob:none --sparse https://github.com/llchrisll/ROenglishRE.git "$out/ROenglishRE"
	git -C "$out/ROenglishRE" sparse-checkout set Translation/Renewal/data Translation/Renewal/SystemEN \
		Translation/Pre-Renewal/SystemEN "Translation/Pre-Renewal/data/lua files/skillinfoz"
fi
python3 fr/outils.py appliquer "$out/ROenglishRE" . fr/trad
