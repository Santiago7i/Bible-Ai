const form = document.querySelector('#search-form');
const input = document.querySelector('#query');
const versionSelect = document.querySelector('#version');
const results = document.querySelector('#results');
const status = document.querySelector('#status');
const themeToggle = document.querySelector('#theme-toggle');
let catalog = {
  default_version: 'demo-es',
  versions: [{
    id: 'demo-es', name: 'Muestra en español', file: 'bible_demo.json',
    source_status: 'Pendiente de verificar', license_status: 'Pendiente de verificar',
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
      option.textContent = `${version.name} · por verificar`;
      return option;
    }));
    versionSelect.value = catalog.default_version;
  } catch { /* El selector conserva la versión provisional del HTML. */ }
}

function searchCorpus(corpus, query) {
  const normalizedQuery = normalize(query.trim()).replace(/\s+/g, ' ');
  const reference = query.trim().match(/^(.+?)\s+(\d+)\s*[:.]\s*(\d+)$/);
  if (reference) {
    const [, book, chapter, verse] = reference;
    const aliases = { salmo: 'salmos' };
    const bookKey = value => aliases[normalize(value).trim()] || normalize(value).trim();
    return {
      match_type: 'reference',
      verses: corpus.filter(item => bookKey(item.book) === bookKey(book)
        && item.chapter === Number(chapter) && item.verse === Number(verse)),
    };
  }
  const ignored = new Set(['algo','algunos','alguno','como','con','cual','cuando','de','del','dice','dicen','dijo','dios','el','ella','ellas','ellos','en','era','es','esa','ese','eso','esta','este','esto','fue','hace','hay','la','las','lo','los','me','mi','mis','nada','no','nos','o','para','pero','por','que','se','ser','si','sobre','su','sus','te','tiene','un','una','uno','versiculo','versiculos','y']);
  const terms = [...new Set(normalizedQuery.split(/\W+/).filter(term => term.length > 2 && !ignored.has(term)))];
  const verses = corpus.map(item => {
    const text = normalize(`${item.book} ${item.text}`);
    const topics = (item.topics || []).map(normalize);
    const textTerms = new Set(text.split(/\W+/));
    const topicTerms = new Set(topics.flatMap(topic => topic.split(/\W+/)));
    const textScore = terms.filter(term => textTerms.has(term)).length;
    const topicScore = 2 * terms.filter(term => topicTerms.has(term)).length;
    const phraseScore = 3 * topics.filter(topic => topic.split(' ').length > 1 && normalizedQuery.includes(topic)).length;
    return { item, score: textScore + topicScore + phraseScore };
  }).filter(row => row.score >= 2).sort((a,b) => b.score - a.score).slice(0,5).map(row => row.item);
  return { match_type: 'description', verses };
}

async function searchStatic(query, versionId) {
  const version = catalog.versions.find(item => item.id === versionId);
  if (!version) throw new Error('No encontré esa versión de muestra.');
  const corpusResponse = await fetch(new URL(`data/${encodeURIComponent(version.file)}`, document.baseURI));
  if (!corpusResponse.ok) throw new Error('No pude cargar los pasajes de muestra.');
  const corpus = await corpusResponse.json();
  return {
    query,
    ...searchCorpus(corpus, query),
    version_name: version.name,
    source_status: version.source_status,
    license_status: version.license_status,
  };
}

function renderResults(data, query) {
  const verses = data.verses || [];
  status.textContent = verses.length
    ? `${verses.length} pasaje${verses.length === 1 ? '' : 's'} candidato${verses.length === 1 ? '' : 's'} · muestra de prueba`
    : '';
  if (!verses.length) {
    results.innerHTML = '<div class="empty">No encontré un pasaje coincidente en la muestra. Prueba con “falta de sabiduría”, Juan 3:16 o Salmo 23:1.</div>';
    return;
  }
  const heading = data.match_type === 'reference'
    ? 'Referencia encontrada'
    : '¿Quizá te refieres a uno de estos pasajes?';
  const versionName = data.version_name || versionSelect.selectedOptions[0]?.textContent || 'Muestra de prueba';
  const sourceNote = `${versionName} · fuente y licencia pendientes de verificar`;
  results.innerHTML = `<div class="result-heading">${heading}</div>` + verses.map((verse, index) => `
    <article class="verse">
      <div class="ref">${safeText(verse.book)} ${Number(verse.chapter)}:${Number(verse.verse)}</div>
      <div class="text">${safeText(verse.text)}</div>
      <div class="source">${safeText(sourceNote)}</div>
      <div class="verse-actions">
        <button class="ask-button" type="button" data-ask-index="${index}">Explicar contexto con IA</button>
        <span class="agent-warning">La explicación usa los pasajes candidatos como evidencia.</span>
      </div>
      <div class="agent-answer" id="answer-${index}" aria-live="polite" hidden></div>
    </article>`).join('');
  results.querySelectorAll('[data-ask-index]').forEach(button => {
    button.addEventListener('click', () => askAgent(query, button.dataset.askIndex, button));
  });
}

async function search(value) {
  const query = value.trim();
  if (!query) return;
  input.value = query;
  status.textContent = 'Buscando en la muestra…';
  results.replaceChildren();
  try {
    const params = new URLSearchParams({ q: query, version: versionSelect.value });
    const response = await fetch(new URL(`api/search?${params}`, document.baseURI));
    let data;
    if (response.ok) {
      const apiData = await response.json();
      data = { ...apiData, verses: apiData.verses || apiData.evidence };
    } else if (response.status === 404) {
      data = await searchStatic(query, versionSelect.value);
    } else {
      const error = await response.json();
      throw new Error(error.error || 'No pude completar la búsqueda.');
    }
    renderResults(data, query);
  } catch (error) {
    status.textContent = '';
    results.innerHTML = `<div class="empty">${safeText(error.message)}</div>`;
  }
}

async function askAgent(question, index, button) {
  const answerBox = document.querySelector(`#answer-${index}`);
  button.disabled = true;
  button.textContent = 'Preparando explicación…';
  answerBox.hidden = false;
  answerBox.textContent = 'Revisando los pasajes recuperados…';
  try {
    const response = await fetch(new URL('api/ask', document.baseURI), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, version: versionSelect.value }),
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
    answerBox.textContent = data.answer;
  } catch (error) {
    answerBox.textContent = error.message;
  } finally {
    button.disabled = false;
    button.textContent = 'Explicar contexto con IA';
  }
}

form.addEventListener('submit', event => {
  event.preventDefault();
  search(input.value);
});
document.querySelectorAll('[data-query]').forEach(button => {
  button.addEventListener('click', () => search(button.dataset.query));
});
loadCatalog();
