# WSGI-приложение для замера «статика через gunicorn»: отдаёт bench.html с диска
FILE = '/app/static/bench.html'   # тот же файл, который nginx отдаёт как /bench.html


def application(environ, start_response):
    with open(FILE, 'rb') as f:
        data = f.read()
    start_response('200 OK', [('Content-Type', 'text/html; charset=utf-8'), ('Content-Length', str(len(data)))])
    return [data]
