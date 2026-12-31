#!/bin/sh
# Runs every step on a made-up recording. Doubles as the self-test. Mac only: it uses the Arabic system voice "Majed".
set -e
cd "$(dirname "$0")"; S=../../scripts
sh make-recording.sh
uv run -q $S/listen.py . recording.wav --lang ar | tee work/takes.txt
grep -q "said again" work/takes.txt || { echo "FAILED: the spoiled line was not found"; exit 1; }
uv run -q $S/voice.py .
uv run -q $S/listen.py . --final --lang ar > /dev/null
python3 $S/captions.py .
python3 $S/render.py . --sheet
python3 $S/render.py .
uv run -q $S/finish.py . reel.mp4
python3 $S/render.py . --cover cover.jpg
