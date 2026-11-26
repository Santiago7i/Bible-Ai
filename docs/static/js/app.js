const form = document.querySelector('#search-form');
const input = document.querySelector('#query');
const results = document.querySelector('#results');
const status = document.querySelector('#status');
const themeToggle = document.querySelector('#theme-toggle');

function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  const dark = theme === 'dark';
  document.querySelector('#theme-icon').textContent = dark ? '☀' : '☾';
  themeToggle.setAttribute('aria-label', dark ? 'Activar modo claro' : 'Activar modo oscuro');
  themeToggle.title = dark ? 'Activar modo claro' : 'Activar modo oscuro';
  themeToggle.querySelector('.toggle-label').textContent = dark ? 'Modo claro' : 'Modo oscuro';
  document.querySelector('meta[name="theme-color"]').content = dark ? '#111a17' : '#f8f6f0';
  try { localStorage.setItem('biblia-theme', theme); } catch { /* El tema sigue funcionando sin almacenamiento. */ }
}

themeToggle.addEventListener('click', () => {
  setTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');
});

function safeText(value) {
  const node = document.createElement('span');
  node.textContent = value;
  return node.innerHTML;
}

async function search(value) {
  input.value = value;
  status.textContent = 'Buscando en la muestra bíblica…';
  results.replaceChildren();
  try {
    const query = encodeURIComponent(value);
    const version = encodeURIComponent(document.querySelector('#version').value);
    let data;
    const apiUrl = new URL(`api/search?q=${query}&version=${version}`, document.baseURI);
    const response = await fetch(apiUrl);
    if (response.ok) {
      data = await response.json();
    } else if (response.status === 404) {
      // GitHub Pages no ejecuta app.py: para esa demo buscamos el JSON estático.
      const corpusUrl = new URL('data/bible_demo.json', document.baseURI);
      const corpusResponse = await fetch(corpusUrl);
      if (!corpusResponse.ok) throw new Error('No pude cargar la muestra bíblica.');
      const corpus = await corpusResponse.json();
      data = { verses: searchCorpus(corpus, value) };
    } else {
      const error = await response.json();
      throw new Error(error.error || 'No pude completar la búsqueda.');
    }
    status.textContent = data.verses.length
      ? `${data.verses.length} pasaje${data.verses.length === 1 ? '' : 's'} encontrado${data.verses.length === 1 ? '' : 's'} · corpus de demostración`
      : '';
    if (!data.verses.length) {
      results.innerHTML = '<div class="empty">No encontré ese pasaje en la muestra disponible. Prueba con <b>Juan 3:16</b> o <b>mundo</b>.</div>';
      return;
    }
    results.innerHTML = data.verses.map(verse => `
      <article class="verse">
        <div class="ref">${safeText(verse.book)} ${verse.chapter}:${verse.verse}</div>
        <div class="text">${safeText(verse.text)}</div>
        <div class="source">Reina-Valera · muestra de datos del proyecto</div>
      </article>`).join('');
  } catch (error) {
    status.textContent = '';
    results.innerHTML = `<div class="empty">${safeText(error.message)}</div>`;
  }
}

function normalize(value) {
  return value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
}

function searchCorpus(corpus, query) {
  const reference = query.trim().match(/^(.+?)\s+(\d+)\s*[:.]\s*(\d+)$/);
  if (reference) {
    const [, book, chapter, verse] = reference;
    return corpus.filter(item => normalize(item.book) === normalize(book.trim())
      && item.chapter === Number(chapter) && item.verse === Number(verse));
  }
  const ignored = new Set(['porque','como','para','pero','sobre','dice','dicen','esta','este','eso','que','los','las','una','uno','del','con']);
  const terms = [...new Set(normalize(query).split(/\W+/).filter(term => term.length > 2 && !ignored.has(term)))];
  return corpus.map(item => {
    const text = normalize(`${item.book} ${item.text}`);
    return { item, score: terms.filter(term => text.includes(term)).length };
  }).filter(row => row.score > 0).sort((a,b) => b.score - a.score)
    .slice(0,5).map(row => row.item);
}

form.addEventListener('submit', event => {
  event.preventDefault();
  if (input.value.trim()) search(input.value.trim());
});
document.querySelectorAll('[data-query]').forEach(button => {
  button.addEventListener('click', () => search(button.dataset.query));
});
