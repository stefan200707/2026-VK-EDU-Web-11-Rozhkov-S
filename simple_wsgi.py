# WSGI-приложение без Django, показывает GET- и POST-параметры (сервис wsgi-demo)
from urllib.parse import parse_qs


def format_params(title, params):
    lines = [f'{title}:']
    for name, values in params.items():
        lines.append(f'  {name} = {", ".join(values)}')
    if not params:
        lines.append('  (нет параметров)')
    return lines


def application(environ, start_response):
    # keep_blank_values оставляет пустые параметры вида '?a='
    get = parse_qs(environ.get('QUERY_STRING', ''), keep_blank_values=True)

    # тело POST читаем из wsgi.input, длина — в Content-Length
    length = int(environ.get('CONTENT_LENGTH') or 0)
    body = environ['wsgi.input'].read(length).decode('utf-8', errors='replace')   # не UTF-8 не роняет скрипт
    # разбираем только формы, JSON и остальное показываем как есть
    is_form = environ.get('CONTENT_TYPE', '').startswith('application/x-www-form-urlencoded')
    post = parse_qs(body, keep_blank_values=True) if is_form else {}

    lines = [f'Метод: {environ["REQUEST_METHOD"]}']
    lines += format_params('GET', get)
    lines += format_params('POST', post)
    if body and not is_form:
        lines += ['Тело запроса (не форма):', body]
    data = '\n'.join(lines).encode('utf-8') + b'\n'

    start_response('200 OK', [
        ('Content-Type', 'text/plain; charset=utf-8'),
        ('Content-Length', str(len(data))),
    ])
    return [data]   # тело ответа — список байтовых строк
