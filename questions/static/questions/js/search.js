// подсказки поиска в шапке с debounce: запрос уходит, когда пользователь перестал печатать

const DEBOUNCE_MS = 300;
const SEARCH_MIN_LENGTH = 3;   // как в questions/views.py

const searchInput = document.querySelector('.header-search input[name="q"]');
const suggestionsList = document.getElementById('search-suggestions');
let searchTimer = null;
let searchController = null;   // чтобы отменить запрос, ответ на который уже не нужен

function hideSuggestions() {
    suggestionsList.classList.remove('show');
}

function showSuggestions(results) {
    suggestionsList.innerHTML = '';
    if (results.length === 0) {
        const empty = document.createElement('li');
        empty.className = 'dropdown-item-text text-muted';
        empty.textContent = 'Ничего не найдено';
        suggestionsList.append(empty);
    }
    for (const result of results) {
        const item = document.createElement('li');
        const link = document.createElement('a');
        link.className = 'dropdown-item text-truncate';
        link.href = result.url;
        link.textContent = result.title;   // textContent: заголовок вопроса не выполнится как HTML
        item.append(link);
        suggestionsList.append(item);
    }
    suggestionsList.classList.add('show');
}

async function loadSuggestions() {
    // предыдущий запрос ещё идёт — он устарел, что бы ни было введено сейчас
    if (searchController) {
        searchController.abort();
        searchController = null;
    }
    const query = searchInput.value.trim();
    if (query.length < SEARCH_MIN_LENGTH) {
        hideSuggestions();   // и старый ответ уже не откроет список: его запрос отменён выше
        return;
    }
    searchController = new AbortController();
    try {
        const url = `${suggestionsList.dataset.url}?q=${encodeURIComponent(query)}`;
        const response = await fetch(url, {signal: searchController.signal});
        if (!response.ok) {
            return;
        }
        const data = await response.json();
        showSuggestions(data.results);
    } catch (e) {
        // запрос отменён (пользователь печатает дальше) или нет связи — подсказки просто не обновятся
    }
}

if (searchInput && suggestionsList) {
    searchInput.addEventListener('input', () => {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(loadSuggestions, DEBOUNCE_MS);
    });
    searchInput.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') {
            hideSuggestions();
        }
    });
    // клик мимо поля и списка — прячем подсказки
    document.addEventListener('click', (event) => {
        if (!event.target.closest('.search-box')) {
            hideSuggestions();
        }
    });
}
