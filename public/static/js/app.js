const form = document.querySelector('#search-form');
const input = document.querySelector('#query');
const versionSelect = document.querySelector('#version');
const results = document.querySelector('#results');
const status = document.querySelector('#status');
const themeToggle = document.querySelector('#theme-toggle');
const chatPanel = document.querySelector('#chat-panel');
const chatScope = document.querySelector('#chat-scope');
const chatMessages = document.querySelector('#chat-messages');
const chatForm = document.querySelector('#chat-form');
const chatInput = document.querySelector('#chat-input');
const chatSend = document.querySelector('#chat-send');
let activeChat = null;
let catalog = {
  default_version: 'rv1865',
  versions: [{
    id: 'rv1865', name: 'Reina-Valera 1865',
    source_status: 'Corpus importado desde aruljohn/Reina-Valera',
    license_status: 'Derechos del texto por verificar',
  }],
};

function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  const dark = theme === 'dark';
  document.querySelector('#theme-icon').textContent = dark ? '☀' : '☾';
  themeToggle.setAttribute('aria-label', dark ? 'Activar modo claro' : 'Activar modo oscuro');
  themeToggle.title = dark ? 'Activar modo claro' : 'Activar modo oscuro';
  themeToggle.querySelector('.toggle-label').textContent = dark ? 'Modo claro' : 'Modo oscuro';
  document.querySelector('meta[name="theme-color"]').content = dark ? '#111a17' : '#f8f6f0';
  try { localStorage.setItem('biblia-theme', theme); } catch { /* El tema funciona aunque no se pueda guardar. */ }
}

themeToggle.addEventListener('click', () => {
  setTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');
});

function safeText(value) {
  const node = document.createElement('span');
  node.textContent = String(value ?? '');
  return node.innerHTML;
}

function normalize(value) {
  return value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
}

async function loadCatalog() {
  try {
    const response = await fetch(new URL('data/catalog.json', document.baseURI));
    if (!response.ok) return;
    catalog = await response.json();
    versionSelect.replaceChildren(...catalog.versions.map(version => {
      const option = document.createElement('option');
      option.value = version.id;
      option.textContent = version.name;
      return option;
    }));
    versionSelect.value = catalog.default_version;
  } catch { /* El selector conserva la versión provisional del HTML. */ }
}

function groupVerses(verses) {
  const ordered = [...verses].sort((a, b) =>
    a.book.localeCompare(b.book, 'es') || a.chapter - b.chapter || a.verse - b.verse
  );
  const groups = [];
  ordered.forEach(verse => {
    const group = groups.at(-1);
    if (group && group.book === verse.book && group.chapter === verse.chapter) {
      group.verses.push(verse);
    } else {
      groups.push({ book: verse.book, chapter: verse.chapter, verses: [verse] });
    }
  });
  return groups.map(group => {
    const numbers = group.verses.map(verse => Number(verse.verse));
    const contiguous = numbers.every((number, index) => index === 0 || number === numbers[index - 1] + 1);
    const range = contiguous
      ? (numbers.length > 1 ? `${numbers[0]}–${numbers.at(-1)}` : String(numbers[0]))
      : numbers.join(', ');
    return { ...group, reference: `${group.book} ${group.chapter}:${range}` };
  });
}

function renderResults(data, query) {
  const verses = data.verses || [];
  const groups = groupVerses(verses);
  activeChat = null;
  chatPanel.hidden = true;
  chatMessages.replaceChildren();
  status.textContent = verses.length
    ? `${verses.length} versículo${verses.length === 1 ? '' : 's'} · búsqueda local en ${data.version_name || 'RV1865'} · sin IA`
    : '';
  if (!verses.length) {
    results.innerHTML = '<div class="empty">No encontré coincidencias en Reina-Valera 1865. Prueba con una referencia, como Juan 3:16, o con palabras del pasaje.</div>';
    return;
  }
  const topicNames = data.matched_topics || [];
  const heading = data.match_type === 'reference'
    ? 'Referencia encontrada en Reina-Valera 1865'
    : data.match_type === 'topic'
      ? `Tema bíblico: ${topicNames.join(' · ')}`
      : 'Pasajes que podrían coincidir';
  const versionName = data.version_name || versionSelect.selectedOptions[0]?.textContent || 'Reina-Valera 1865';
  const sourceNote = `${versionName} · corpus aruljohn/Reina-Valera · derechos del texto por verificar`;
  results.innerHTML = `<div class="result-heading">${heading}</div>` + groups.map(group => `
    <article class="verse">
      <div class="ref">${safeText(group.reference)}</div>
      <div class="group-text">${group.verses.map(verse => `<p><sup>${Number(verse.verse)}</sup>${safeText(verse.text)}</p>`).join('')}</div>
      <div class="source">${safeText(sourceNote)}</div>
    </article>`).join('');
  results.insertAdjacentHTML('beforeend', `<div class="chat-launch"><button class="ask-button" id="chat-start" type="button">Explicar con IA y abrir chat</button><span>Esta acción llama a DeepSeek y consume tokens. La búsqueda de arriba fue local y gratuita.</span></div>`);
  document.querySelector('#chat-start').addEventListener('click', () => startChat(query, groups));
}

async function search(value) {
  const query = value.trim();
  if (!query) return;
  input.value = query;
  status.textContent = 'Buscando en Reina-Valera 1865…';
  results.replaceChildren();
  chatPanel.hidden = true;
  activeChat = null;
  try {
    const params = new URLSearchParams({ q: query, version: versionSelect.value });
    const response = await fetch(new URL(`api/search?${params}`, document.baseURI));
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'No pude completar la búsqueda.');
    data.verses = data.verses || data.evidence;
    renderResults(data, query);
  } catch (error) {
    status.textContent = '';
    results.innerHTML = `<div class="empty">${safeText(error.message)}</div>`;
  }
}

function addChatMessage(role, content, pending = false, sources = []) {
  const message = document.createElement('article');
  message.className = `chat-message chat-message--${role}${pending ? ' chat-message--pending' : ''}`;
  const label = document.createElement('div');
  label.className = 'chat-message-label';
  label.textContent = role === 'assistant' ? 'Biblia IA' : 'Tú';
  const text = document.createElement('p');
  text.textContent = content;
  message.append(label, text);
  if (sources.length) {
    const sourceLine = document.createElement('div');
    sourceLine.className = 'chat-message-sources';
    sourceLine.textContent = `Pasajes consultados: ${sources.join(' · ')}`;
    message.append(sourceLine);
  }
  chatMessages.append(message);
  chatMessages.scrollTop = chatMessages.scrollHeight;
  return message;
}

async function startChat(question, groups) {
  activeChat = {
    contextQuestion: question,
    version: versionSelect.value,
    history: [],
  };
  chatMessages.replaceChildren();
  chatScope.textContent = `Pasajes en contexto: ${groups.map(group => group.reference).join(' · ')}`;
  chatPanel.hidden = false;
  await sendChatMessage(question);
  chatInput.focus();
}

async function sendChatMessage(value, options = {}) {
  const question = value.trim();
  if (!question || !activeChat) return;
  const previousHistory = [...activeChat.history];
  if (!options.skipUserBubble) addChatMessage('user', question);
  const pending = addChatMessage('assistant', 'Revisando los pasajes y el hilo de la conversación…', true);
  chatInput.value = '';
  chatInput.disabled = true;
  chatSend.disabled = true;
  try {
    const response = await fetch(new URL('api/ask', document.baseURI), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        question,
        context_question: activeChat.contextQuestion,
        version: activeChat.version,
        history: previousHistory,
      }),
    });
    const body = await response.text();
    let data;
    try {
      data = body ? JSON.parse(body) : {};
    } catch {
      if (!response.ok) {
        throw new Error(`El servidor de IA respondió con un error (HTTP ${response.status}). Revisa los registros de api/ask en Vercel.`);
      }
      throw new Error('El servidor de IA devolvió una respuesta que no se pudo leer.');
    }
    if (!response.ok) throw new Error(data.error || 'No pude generar la explicación.');
    pending.remove();
    addChatMessage('assistant', data.answer, false, data.used_references || []);
    activeChat.history = [
      ...previousHistory,
      { role: 'user', content: question },
      { role: 'assistant', content: data.answer },
    ].slice(-8);
  } catch (error) {
    pending.remove();
    const errorMessage = addChatMessage('assistant', error.message);
    const retry = document.createElement('button');
    retry.className = 'chat-retry';
    retry.type = 'button';
    retry.textContent = 'Reintentar';
    retry.addEventListener('click', () => {
      errorMessage.remove();
      sendChatMessage(question, { skipUserBubble: true });
    });
    errorMessage.append(retry);
  } finally {
    chatInput.disabled = false;
    chatSend.disabled = false;
    chatInput.focus();
  }
}

form.addEventListener('submit', event => {
  event.preventDefault();
  search(input.value);
});
document.querySelectorAll('[data-query]').forEach(button => {
  button.addEventListener('click', () => search(button.dataset.query));
});
chatForm.addEventListener('submit', event => {
  event.preventDefault();
  sendChatMessage(chatInput.value);
});
loadCatalog();
