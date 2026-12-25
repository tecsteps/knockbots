#!/bin/bash
# Quick numbers for single clips on their own bodies: tools/check.sh "volt sweep tripped" "ronin sig_crimson_arc" ...
cd "$(dirname "$0")"
for x in "$@"; do set -- $x; b=$1; shift; (KB_BODY=$b python3 measure.py $* | cut -c1-300; KB_BODY=$b python3 pops.py $* ) & done; wait
