#!/bin/bash
# A school night at home. bash night_school.sh NAME STEP@HH:MM ...      NAME.json = settings of school.py; every step ends at its own time at the latest
# practice, proof (does the small-model test run?), lesson (Muse learns), small (test 53, only after a good proof), exam (new Muse against old, only if its lessons carried over)
# No step waits for a mark of another one: in the night to 30 December the practice was stopped, never set its mark, and everything after it waited until the morning. What has its mark is not done again.
R="."
P="SCRATCH/home"; H="$R/research_notes/Team of 24 December/training/home"; N="$R/research_notes/Team of 24 December/loop/night.py"; now() { date +%H:%M; }; NAME=$1; shift
night() { L=$1; shift; python -X utf8 -u "$N" "$P/$L.log" "$(now)" "$U" --asked --done "$P/$L.done" "$@" > /dev/null; echo "   ended $(now) with code $?"; tail -n ${SHOW:-3} "$P/$L.log.child" | cut -c1-300; sleep 20; }
for S in "$@"; do W=${S%%@*}; U=${S#*@}; echo "== $W, until $U at the latest, now $(now)"; M=$(( ($(date -d "$U" +%s) - $(date +%s)) / 60 )); [ $M -lt 0 ] && M=$((M + 1440))
case $W in
practice) night practice --room 19.5 -- python -X utf8 -u "$H/practice.py" "$P/tries.jsonl" "$M" 8 4 3000;;
machine) SHOW=6 night machine --room 19.5 -- python -X utf8 -u "$H/machine.py" "$P/machine.jsonl" "$M";;
proof) [ -e "$P/proof.done" ] || SHOW=12 night proof --room 17 --env PROOF=1 --env CAP=300 -- python -X utf8 -u "$H/small.py" "$P/proof" "$U";;
lesson) [ -e "$P/$NAME.done" ] || night "$NAME" --room 13 -- "$HOME/.muse-tools/home-school/env/Scripts/python.exe" -X utf8 -u "$H/school.py" "$P/$NAME.json";;
small) if [ ! -e "$P/proof.done" ]; then echo "   the proof failed, no small-model test"; elif [ ! -e "$P/small53.done" ]; then SHOW=16 night small53 --room 17 -- python -X utf8 -u "$H/small.py" "$P/small53" "$U"; fi;;
exam) if [ -e "$P/$NAME/done.json" ] && python -c "import json, sys; sys.exit(json.load(open('$P/$NAME/done.json'))['t'] < 1.5)"; then night "$NAME-exam" --room 19.5 --env HARD=3.5-7 -- python -X utf8 -u "$H/exam.py" "$P/$NAME-exam" "$P/$NAME/add-on.gguf" "$U"; python -X utf8 "$H/exam.py" judge "$P/$NAME-exam"; else echo "   the lessons did not carry over, no exam"; fi;;
esac; done
