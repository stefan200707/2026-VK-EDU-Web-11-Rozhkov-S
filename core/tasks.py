from celery import shared_task

from .sidebar import update_best_members, update_popular_tags


# периодические таски для celery beat; число записей видно в логе воркера

@shared_task(ignore_result=True)
def refresh_popular_tags():
    return len(update_popular_tags())


@shared_task(ignore_result=True)
def refresh_best_members():
    return len(update_best_members())
