#!/bin/sh
# пять замеров ab по три прогона; запуск из корня проекта, подготовка — в benchmarks/README.md
N=2000
C=10
cd benchmarks || exit 1
run() {  # run <имя> <аргументы ab...>
    name=$1; shift
    for i in 1 2 3; do
        ab -n $N -c $C "$@" > "$name.run$i.txt" 2>&1
    done
}
curl -s -o /dev/null http://127.0.0.1/                       # прогреть кеш nginx
{
  echo "замер 4 (cookie sessionid): $(curl -s -o /dev/null -D - -b sessionid=x http://127.0.0.1/ | grep -i x-cache)"
  echo "замер 5 (гость):           $(curl -s -o /dev/null -D - http://127.0.0.1/ | grep -i x-cache)"
} > cache-check.txt
run 1-static-nginx http://127.0.0.1/bench.html
run 2-static-gunicorn http://127.0.0.1:8082/
run 3-dynamic-gunicorn http://127.0.0.1:8000/
run 4-dynamic-nginx-nocache -C sessionid=x http://127.0.0.1/
curl -s -o /dev/null http://127.0.0.1/                       # на случай, если кеш успел истечь
run 5-dynamic-nginx-cache http://127.0.0.1/
{
  echo "после замера 4: $(curl -s -o /dev/null -D - -b sessionid=x http://127.0.0.1/ | grep -i x-cache)"
  echo "после замера 5: $(curl -s -o /dev/null -D - http://127.0.0.1/ | grep -i x-cache)"
} >> cache-check.txt
