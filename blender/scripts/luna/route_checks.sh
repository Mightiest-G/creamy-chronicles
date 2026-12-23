#!/bin/bash
# 403/200/404 checks for the Luna test routes. usage: route_checks.sh [port]
B=http://127.0.0.1:${1:-8091}
T=$(curl -s -X POST -H 'Content-Type: application/json' -d '{"confirm18":true}' $B/adult/unlock | python3 -c "import sys,json;print(json.load(sys.stdin)['token'])")
for n in underwear nude; do
  f=char_luna_${n}_test.glb
  echo "$n no-token $(curl -s -o /dev/null -w %{http_code} $B/adult/$f) token $(curl -s -o /tmp/dl.glb -w %{http_code} -H "X-Adult-Token: $T" $B/adult/$f) md5 $(md5sum </tmp/dl.glb|cut -c1-8) bad-token $(curl -s -o /dev/null -w %{http_code} -H 'X-Adult-Token: x' $B/adult/$f)"
  for p in /$f /assets/char/test/$f /assets/char/$f /Creamy_Chronicles_private/adult/$f /../Creamy_Chronicles_private/adult/$f; do
    echo "  public $p $(curl -s -o /dev/null -w %{http_code} --path-as-is $B$p)"
  done
done
for n in intact damaged; do echo "$n public $(curl -s -o /dev/null -w %{http_code} $B/assets/char/test/char_luna_${n}_test.glb)"; done
rm -f /tmp/dl.glb
