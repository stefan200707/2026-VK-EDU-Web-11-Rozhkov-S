# конфиг gunicorn, запуск: gunicorn -c gunicorn.conf.py
wsgi_app = 'application.wsgi'   # модуль application/wsgi.py, объект application
bind = '0.0.0.0:8000'   # к этому порту подключается nginx
workers = 2             # два процесса-воркера
accesslog = '-'         # лог запросов в stdout
errorlog = '-'          # ошибки gunicorn в stderr
