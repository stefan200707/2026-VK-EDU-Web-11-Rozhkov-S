// новые ответы без перезагрузки: подписка на канал вопроса в Centrifugo

const answersList = document.getElementById('answers');
const handledAnswers = new Set();   // id ответов, которые уже обработали: одно сообщение могло прийти дважды

// токена нет, если на сервере не настроен секрет Centrifugo: тогда страница работает без real-time
if (answersList && answersList.dataset.token && window.Centrifuge) {
    const centrifuge = new Centrifuge(answersList.dataset.centrifugoUrl, {
        token: answersList.dataset.token,   // connection-токен (JWT), его выписал Django
        // когда токен истечёт, клиент сам попросит новый у Django
        getToken: async () => {
            const response = await fetch(answersList.dataset.tokenUrl);
            if (!response.ok) {
                throw new Error(`Не удалось получить токен (${response.status})`);
            }
            return (await response.json()).token;
        },
    });

    // в namespace question подписка разрешена без subscription-токена
    const subscription = centrifuge.newSubscription(answersList.dataset.channel);
    subscription.on('publication', (ctx) => showNewAnswer(ctx.data));
    subscription.subscribe();
    centrifuge.connect();
}

async function showNewAnswer(answer) {
    // id запоминаем до первого await, чтобы дубль сообщения не вставил ответ второй раз
    if (handledAnswers.has(answer.id) || document.getElementById(`answer-${answer.id}`)) {
        return;
    }
    handledAnswers.add(answer.id);

    // новые ответы на первой странице, на остальных только предупреждаем
    if (answersList.dataset.page !== '1') {
        showNewAnswerAlert(answer);
        increaseAnswersCount();
        return;
    }

    // HTML карточки берём у Django: тот же шаблон, что при обычной загрузке страницы
    const response = await fetch(answer.card_url);
    if (!response.ok) {
        return;
    }
    const html = await response.text();
    // первый ответ на вопрос: убираем надпись «Пока нет ни одного ответа»
    const placeholder = document.getElementById('no-answers');
    if (placeholder) {
        placeholder.remove();
    }
    answersList.insertAdjacentHTML('afterbegin', html);
    initVotes(document.getElementById(`answer-${answer.id}`));   // лайки и «Correct!» в новой карточке (votes.js)
    increaseAnswersCount();
}

function increaseAnswersCount() {
    const counter = document.getElementById('answers-count');
    counter.textContent = Number(counter.textContent) + 1;
}

function showNewAnswerAlert(answer) {
    const alertBox = document.createElement('div');
    alertBox.className = 'alert alert-info alert-dismissible new-answer-alert';
    alertBox.setAttribute('role', 'alert');

    const text = document.createElement('span');
    text.textContent = `Новый ответ от ${answer.author}. `;   // textContent, а не innerHTML: имя не выполнится как HTML
    const link = document.createElement('a');
    link.href = `?page=1#answer-${answer.id}`;
    link.className = 'alert-link';
    link.textContent = 'Показать';
    const close = document.createElement('button');
    close.type = 'button';
    close.className = 'btn-close';
    close.setAttribute('data-bs-dismiss', 'alert');
    close.setAttribute('aria-label', 'Close');

    alertBox.append(text, link, close);
    answersList.before(alertBox);
}
