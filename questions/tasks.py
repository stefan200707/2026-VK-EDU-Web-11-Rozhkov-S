import cent
from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail

from .centrifugo import publish, question_channel
from .models import Answer

# таски ставит AnswerForm.save; при сбое сети или таймауте до 3 повторов с растущей паузой


@shared_task(ignore_result=True, autoretry_for=(cent.NetworkError, cent.CentTimeoutError),
             retry_backoff=True, max_retries=3)
def publish_new_answer(answer_id):
    """Сообщает всем, кто сейчас на странице вопроса, о новом ответе."""
    answer = Answer.objects.select_related('author__profile').filter(pk=answer_id).first()
    if answer is None:   # ответ успели удалить
        return
    publish(question_channel(answer.question_id), answer.as_json(), idempotency_key=f'answer-{answer.id}')


@shared_task(ignore_result=True, autoretry_for=(OSError,), retry_backoff=True, max_retries=3)
def send_new_answer_email(answer_id):
    """Письмо автору вопроса о новом ответе со ссылкой на вопрос."""
    answer = Answer.objects.select_related('question__author', 'author__profile').filter(pk=answer_id).first()
    if answer is None:
        return
    question = answer.question
    # на свой же вопрос письмо не шлём; без email слать некуда
    if answer.author_id == question.author_id or not question.author.email:
        return

    author = getattr(answer.author, 'profile', None) or answer.author.username
    url = settings.SITE_URL + answer.get_absolute_url()
    send_mail(
        f'Новый ответ на ваш вопрос «{question.title}»',
        f'{author} ответил(а) на ваш вопрос «{question.title}»:\n\n{answer.text}\n\nОткрыть вопрос: {url}',
        None,   # отправитель — DEFAULT_FROM_EMAIL из settings
        [question.author.email],
    )
