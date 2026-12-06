'use strict';
const $ = (id) => document.getElementById(id);
const json = (id) => JSON.parse($(id).textContent);
function notify(message) {
  const box = $('notice'); box.textContent = message; box.hidden = false;
  clearTimeout(notify.timer); notify.timer = setTimeout(() => { box.hidden = true; }, 3500);
}
function showError(box, error) {
  box.replaceChildren(document.createTextNode(error.message || 'Не удалось выполнить действие.'));
  if (error.status === 401) {
    const link = document.createElement('a'); link.href = '/login'; link.textContent = 'Войти снова';
    box.append(' ', link);
  }
  box.hidden = false;
}
async function api(url, method = 'GET', body) {
  const response = await fetch(url, {method, credentials: 'same-origin', headers: body === undefined ? {} : {'Content-Type':'application/json'}, body: body === undefined ? undefined : JSON.stringify(body)});
  if (response.ok) return response.status === 204 ? null : response.json();
  const data = await response.json().catch(() => ({}));
  let message = typeof data.detail === 'string' ? data.detail : Array.isArray(data.detail) ? data.detail.map(x => x.msg).join('; ') : 'Не удалось выполнить действие. Попробуйте снова.';
  if (response.status === 401) message = 'Сессия истекла.';
  if (response.status === 403) message = 'Нет доступа к этому действию.';
  if (response.status === 409) message = 'Слово уже есть в этом наборе';
  throw Object.assign(new Error(message), {status: response.status});
}
function busy(form, state) {
  form.dataset.busy = state ? '1' : '';
  form.querySelectorAll('button[type="submit"], button[data-close]').forEach(button => {button.disabled = state;});
  form.setAttribute('aria-busy', String(state));
}
function openDialog(id) { const dialog = $(id); if (!dialog.open) dialog.showModal(); }
document.addEventListener('click', event => {
  const open = event.target.closest('[data-open]'); if (open) openDialog(open.dataset.open);
  const close = event.target.closest('[data-close]'); if (close) close.closest('dialog').close();
});
document.querySelectorAll('dialog').forEach(dialog => dialog.addEventListener('cancel', event => {if (dialog.querySelector('[data-busy="1"]')) event.preventDefault();}));
document.querySelectorAll('[data-reopen]').forEach(dialog => openDialog(dialog.id));
document.querySelectorAll('form[data-native]').forEach(form => form.addEventListener('submit', event => {
  if (form.dataset.busy) {event.preventDefault(); return;}
  busy(form, true);
}));
window.addEventListener('pageshow', () => document.querySelectorAll('form[data-native]').forEach(form => busy(form, false)));
document.querySelectorAll('form[data-api]').forEach(form => form.addEventListener('submit', async event => {
  event.preventDefault(); if (form.dataset.busy) return;
  const error = form.querySelector('[data-error]'); error.hidden = true;
  const body = Object.fromEntries(new FormData(form));
  if ('title' in body) body.title = body.title.trim();
  if ('description' in body) body.description = body.description.trim() || null;
  if ('title' in body && !body.title) {showError(error, new Error('Введите название набора.')); return;}
  if (body.source_language && body.source_language === body.target_language) {showError(error, new Error('Языки слова и перевода должны отличаться.')); return;}
  busy(form, true);
  try {await api(form.dataset.api, form.dataset.method, form.dataset.method === 'DELETE' ? undefined : body);
    if (form.dataset.after === 'reload') location.reload(); else location.assign(form.dataset.after);
  } catch (e) {showError(error, e); busy(form, false);}
}));
if ($('create-deck')) {
  const query = new URLSearchParams(location.search), form = $('create-deck').querySelector('form');
  for (const key of ['source_language','target_language']) {
    if ([...form.elements[key].options].some(o => o.value === query.get(key))) form.elements[key].value = query.get(key);
  }
  if (query.get('create') === '1') openDialog('create-deck');
}
if ($('study-data')) {
  const cards = json('study-data'); let index = 0, answer = false, done = false;
  function render() {
    $('study-empty').hidden = cards.length > 0; $('study-session').hidden = !cards.length || done; $('study-finish').hidden = !done;
    if (!cards.length) return;
    if (done) {$('study-total').textContent = `Просмотрено карточек: ${cards.length} из ${cards.length}.`; return;}
    const card = cards[index]; $('study-count').textContent = `Карточка ${index+1} из ${cards.length}`;
    $('study-progress').setAttribute('aria-valuemax', cards.length); $('study-progress').setAttribute('aria-valuenow', index+1);
    $('study-progress').firstElementChild.style.width = `${100*(index+1)/cards.length}%`;
    $('study-card').classList.toggle('study-card--back', answer); $('study-side').textContent = answer ? 'Перевод' : 'Слово';
    $('study-word').textContent = answer ? card.translation : card.word_text;
    $('study-detail').textContent = (answer ? card.example : card.transcription) || '';
    $('study-flip').textContent = answer ? 'Показать слово' : 'Показать перевод';
    $('study-prev').disabled = index === 0; $('study-next').textContent = index === cards.length-1 ? 'Завершить' : 'Далее →';
  }
  function start() { index = 0; answer = done = false; $('deck-view').hidden = true; $('study-view').hidden = false; render(); $(cards.length ? 'study-flip' : 'study-add').focus(); }
  function exit() {$('study-view').hidden = true; $('deck-view').hidden = false; $('start-study').focus();}
  function move(delta) {if (done || !cards.length || index+delta < 0) return; if (index+delta >= cards.length) done = true; else index += delta; answer = false; render(); if(done) $('study-restart').focus(); else if (delta < 0 && index === 0) $('study-flip').focus();}
  function flip() {if (!done && cards.length) {answer = !answer; render();}}
  $('start-study').onclick = start; $('study-restart').onclick = start; $('exit-study').onclick = exit; $('study-return').onclick = exit;
  $('study-add').onclick = () => {exit(); openDialog('new-word');}; $('study-flip').onclick = flip; $('study-prev').onclick = () => move(-1); $('study-next').onclick = () => move(1);
  document.addEventListener('keydown', e => {
    if ($('study-view').hidden || done || !cards.length || e.target.closest('input,textarea,select,dialog') || e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {e.preventDefault(); move(e.key === 'ArrowLeft' ? -1 : 1);}
    else if (e.code === 'Space' && !e.target.closest('button,a')) {e.preventDefault(); flip();}
  });
}
if ($('catalog-data')) {
  const form = $('catalog-form'), attach = $('attach-form'), decks = json('catalog-decks');
  const limit = 50; let offset = 0, selected = null, loading = false, current = {search:form.elements.search.value, pair:form.elements.pair.value};
  function node(tag, text, cls) {const el = document.createElement(tag); if (text !== undefined) el.textContent = text; if (cls) el.className = cls; return el;}
  function render(words) {
    const tbody = $('catalog-rows'); tbody.replaceChildren();
    $('catalog-table').hidden = !words.length; $('catalog-empty').hidden = !!words.length;
    $('catalog-summary').textContent = `Показано слов: ${words.length}${words.length ? ` (${offset+1}–${offset+words.length})` : ''}`;
    $('catalog-pagination').hidden = offset === 0 && words.length < limit;
    $('catalog-prev').disabled = offset === 0; $('catalog-next').disabled = words.length < limit; $('catalog-page').textContent = `Страница ${offset/limit+1}`;
    words.forEach(word => {
      const tr = node('tr',undefined,'word-row'), first = node('td'); first.append(node('span',word.word_text,'table-word'));
      if(word.transcription) first.append(node('span',word.transcription,'muted'));
      const translation = node('td',word.translation); if (word.example) translation.append(node('span',word.example,'muted'));
      const langs = node('td'); langs.append(node('span',`${word.source_language.toUpperCase()} → ${word.target_language.toUpperCase()}`,'tag'));
      const action = node('td'), button = node('button','+ В набор','btn btn--outline btn--small'); button.type = 'button'; button.onclick = () => choose(word); action.append(button);
      tr.append(first,translation,langs,action); tbody.append(tr);
    });
  }
  async function search(nextOffset, filters) {
    if (loading) return; loading = true; const error = $('catalog-error'); error.hidden = true;
    const [src,tgt] = filters.pair.split(':'); const params = new URLSearchParams({limit:String(limit),offset:String(nextOffset)});
    if (filters.search.trim()) params.set('search',filters.search.trim()); if(src && tgt) {params.set('source_language',src);params.set('target_language',tgt);}
    form.querySelectorAll('button,input,select').forEach(el => el.disabled = true); $('catalog-prev').disabled = $('catalog-next').disabled = true; $('empty-reset').disabled = true;
    try {const words = await api('/api/v1/words?'+params); offset = nextOffset; current = filters; render(words); params.delete('limit'); params.delete('offset'); history.replaceState(null,'','/words'+(params.size ? '?'+params : ''));}
    catch(e) {showError(error,e); $('catalog-prev').disabled = offset===0; $('catalog-next').disabled = $('catalog-rows').children.length<limit;}
    finally {loading=false; form.querySelectorAll('button,input,select').forEach(el => el.disabled=false); $('empty-reset').disabled=false;}
  }
  function choose(word) {
    selected = word; $('attach-label').textContent = `${word.word_text} · ${word.translation}`;
    const matches = decks.filter(d => d.source_language === word.source_language && d.target_language === word.target_language);
    const select = attach.elements.deck_id; select.replaceChildren(); matches.forEach(d => {const option=node('option',d.title); option.value=d.id;select.append(option);});
    attach.hidden = !matches.length; $('attach-none').hidden = !!matches.length; attach.querySelector('[data-error]').hidden=true;
    $('attach-create').href = '/decks?'+new URLSearchParams({create:'1',source_language:word.source_language,target_language:word.target_language}); openDialog('attach-word');
  }
  attach.addEventListener('submit',async e=>{e.preventDefault();if(attach.dataset.busy || !selected)return;const error=attach.querySelector('[data-error]');error.hidden=true;busy(attach,true);try{await api(`/api/v1/decks/${Number(attach.elements.deck_id.value)}/words`,'POST',{word_id:selected.id});$('attach-word').close();notify('Слово добавлено');}catch(e){showError(error,e);}finally{busy(attach,false);}});
  form.addEventListener('submit', e=>{e.preventDefault();search(0,{search:form.elements.search.value,pair:form.elements.pair.value});});
  form.elements.pair.addEventListener('change',()=>search(0,{search:form.elements.search.value,pair:form.elements.pair.value}));
  function reset(){form.elements.search.value='';form.elements.pair.value='';search(0,{search:'',pair:''});}
  $('catalog-reset').onclick=reset;$('empty-reset').onclick=reset;$('catalog-prev').onclick=()=>search(Math.max(0,offset-limit),current);$('catalog-next').onclick=()=>search(offset+limit,current);
  render(json('catalog-data'));
}
