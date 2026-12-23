#!/usr/bin/env bash
# fetch.sh URL OUT : download that cannot mistake an error page or a partial file for data.
# - HTTP errors fail (curl -f). 401/403/404/410 fail at once: a refusal is not retried.
# - Some connections run ~100x slower than others. Early attempts drop one that stays under 1.5 MB/s
#   for 5 s and resume from the byte reached on a new connection; later attempts accept a slow server.
# - The final size must equal the size the server announced.
set -u; url=$1; out=$2
UA="natural-experiments-research/0.1"
head=$(curl -sSIL --max-time 25 -A "$UA" "$url" 2>/dev/null | tr -d '\r')
code=$(awk 'toupper($1)~/^HTTP/{c=$2} END{print c+0}' <<<"$head")
want=$(awk 'toupper($1)~/^HTTP/{n=0} tolower($1)=="content-length:"{n=$2} END{print n+0}' <<<"$head")
case "$code" in 401|403|404|410) echo "FAILED http $code: $url" >&2; exit $((code < 404 ? 1 : 2));; esac
[ "$code" -ge 200 ] && [ "$code" -lt 300 ] || want=0      # some servers refuse HEAD; then trust GET
resume="-C -"
for i in 1 2 3 4 5 6 7 8 9 10; do
  if [ $i -le 5 ] && [ "$resume" != "" ]; then lim=1500000; t=5; else lim=5000; t=20; fi
  got=$(curl -fsS -L -A "$UA" --speed-limit $lim --speed-time $t --connect-timeout 15 $resume -o "$out.part" -w '%{http_code}' "$url" 2>/dev/null); rc=$?
  have=$(stat -c %s "$out.part" 2>/dev/null || stat -f %z "$out.part" 2>/dev/null || echo 0)
  if [ "$rc" -eq 22 ]; then case "$got" in 401|403|404|410) rm -f "$out.part"; echo "FAILED http $got: $url" >&2; exit $((got < 404 ? 1 : 2));; esac; fi
  if [ "$rc" -eq 33 ]; then resume=""; rm -f "$out.part"; continue; fi   # server cannot resume: restart, accept slow
  if [ "$want" -gt 0 ] && [ "$have" -eq "$want" ]; then mv "$out.part" "$out"; echo "OK $have bytes, attempt $i"; exit 0; fi
  if [ "$want" -eq 0 ] && [ "$rc" -eq 0 ] && [ "$have" -gt 0 ]; then mv "$out.part" "$out"; echo "OK $have bytes (size not announced), attempt $i"; exit 0; fi
  [ "$want" -gt 0 ] && [ "$have" -gt "$want" ] && rm -f "$out.part"
  sleep 1
done
echo "FAILED: have $have of $want: $url" >&2; exit 1
