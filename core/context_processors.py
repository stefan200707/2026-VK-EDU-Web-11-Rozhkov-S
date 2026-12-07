from .sidebar import get_best_members, get_popular_tags


def sidebar(request):
    """Контекстный процессор добавляет эти данные в каждый шаблон: сайдбар есть на всех страницах,
    и не нужно передавать теги и пользователей из каждой view.
    Данные берутся из кеша, а если его нет — из БД с записью в кеш (core/sidebar.py)."""
    return {'popular_tags': get_popular_tags(), 'best_members': get_best_members()}
