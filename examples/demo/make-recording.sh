#!/bin/sh
# Makes a stand-in recording (an invented story, only to try the tools) with the Mac's own Arabic voice, including one spoiled line that is said again.
set -e
cd "$(dirname "$0")"; mkdir -p work
i=0; : > work/list.txt
while IFS= read -r line; do
  i=$((i+1)); say -v Majed -r 175 -o "work/s$i.aiff" "$line"
  ffmpeg -v error -y -i "work/s$i.aiff" -af "apad=pad_dur=0.7" -ar 48000 -ac 1 "work/s$i.wav"; echo "file 's$i.wav'" >> work/list.txt
done <<'LINES'
هل تعرف كم مرة تفتح جوالك في اليوم؟
أنا عديتها أمس
أنا عديتها أمس وطلعت تسعين مرة
يعني كل عشر دقائق تقريبا
الحل؟ حطيت الجوال في غرفة ثانية
وخلصت شغلي في نصف الوقت
جربها اليوم وتابعني للتجربة الجاية
LINES
ffmpeg -v error -y -f concat -i work/list.txt -c copy recording.wav; rm -f work/s*.aiff work/s*.wav work/list.txt
ffprobe -v error -show_entries format=duration -of csv=p=0 recording.wav
