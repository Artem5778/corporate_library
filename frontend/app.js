const issuer = `${location.origin}/auth/realms/corp-library`;
const clientId = 'library-web';
let token = sessionStorage.getItem('access_token');
let currentUser = null;
const $ = (id) => document.getElementById(id);

function base64url(bytes) {
  return btoa(String.fromCharCode(...new Uint8Array(bytes)))
    .replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/g, '');
}

async function login() {
  const verifier = base64url(crypto.getRandomValues(new Uint8Array(32)));
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier));
  const state = crypto.randomUUID();
  sessionStorage.setItem('pkce_verifier', verifier);
  sessionStorage.setItem('oidc_state', state);
  const url = new URL(`${issuer}/protocol/openid-connect/auth`);
  Object.entries({
    client_id: clientId,
    redirect_uri: `${location.origin}/`,
    response_type: 'code',
    scope: 'openid profile',
    state,
    code_challenge: base64url(digest),
    code_challenge_method: 'S256'
  }).forEach(([key, value]) => url.searchParams.set(key, value));
  location.assign(url);
}

async function processCallback() {
  const url = new URL(location.href);
  const code = url.searchParams.get('code');
  if (!code) return;
  if (url.searchParams.get('state') !== sessionStorage.getItem('oidc_state')) {
    throw new Error('Проверка OIDC state не пройдена');
  }
  const body = new URLSearchParams({
    grant_type: 'authorization_code',
    client_id: clientId,
    code,
    redirect_uri: `${location.origin}/`,
    code_verifier: sessionStorage.getItem('pkce_verifier') || ''
  });
  const response = await fetch(`${issuer}/protocol/openid-connect/token`, {
    method: 'POST', headers: {'Content-Type': 'application/x-www-form-urlencoded'}, body
  });
  if (!response.ok) throw new Error('Не удалось получить токен доступа');
  token = (await response.json()).access_token;
  sessionStorage.setItem('access_token', token);
  history.replaceState({}, '', location.pathname);
}

async function api(path, options = {}) {
  if (!token) throw new Error('Сначала войдите в систему');
  const headers = new Headers(options.headers || {});
  headers.set('Authorization', `Bearer ${token}`);
  const response = await fetch(`/api${path}`, {...options, headers});
  if (response.status === 401) logout();
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail.slice(0, 250) || `Ошибка ${response.status}`);
  }
  if (response.status === 204) return null;
  return response;
}

async function getJson(path) {
  const response = await api(path);
  return response.json();
}

function setMessage(message, isError = false) {
  $('message').textContent = message;
  $('message').classList.toggle('error', isError);
}

function addButton(parent, text, handler, className = 'secondary') {
  const button = document.createElement('button');
  button.type = 'button'; button.textContent = text; button.className = className;
  button.addEventListener('click', handler); parent.append(button); return button;
}

async function downloadDocument(id, title) {
  const response = await api(`/documents/${encodeURIComponent(id)}/download`);
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url; link.download = title || 'document'; link.click();
  URL.revokeObjectURL(url);
}

async function changeVisibility(document) {
  const value = document.visibility === 'shared' ? 'private' : 'shared';
  await api(`/documents/${encodeURIComponent(document.id)}/visibility?value=${value}`, {method: 'PATCH'});
  await loadDocuments();
}

async function deleteDocument(document) {
  if (!confirm(`Удалить документ «${document.title}»?`)) return;
  await api(`/documents/${encodeURIComponent(document.id)}`, {method: 'DELETE'});
  await loadDocuments();
}

async function loadDocuments() {
  if (!currentUser) return;
  const documents = await getJson(`/documents?q=${encodeURIComponent($('search').value.trim())}`);
  const container = $('documents'); container.replaceChildren();
  if (!documents.length) {
    const empty = document.createElement('p'); empty.textContent = 'Документы не найдены.'; container.append(empty); return;
  }
  const privileged = currentUser.roles.some(role => ['librarian', 'admin'].includes(role));
  documents.forEach(document => {
    const card = document.createElement('article'); card.className = 'document-card';
    const title = document.createElement('h3'); title.textContent = document.title;
    const meta = document.createElement('p');
    meta.textContent = `${document.visibility === 'shared' ? 'Общий доступ' : 'Личный документ'} · ${formatBytes(document.size_bytes)}`;
    card.append(title, meta);
    addButton(card, 'Скачать', () => downloadDocument(document.id, document.original_name).catch(e => setMessage(e.message, true)), 'primary');
    if (privileged) addButton(card, document.visibility === 'shared' ? 'Сделать личным' : 'Опубликовать', () => changeVisibility(document).catch(e => setMessage(e.message, true)));
    if (privileged) addButton(card, 'Удалить', () => deleteDocument(document).catch(e => setMessage(e.message, true)), 'danger');
    container.append(card);
  });
}

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} Б`;
  if (bytes < 1024 ** 2) return `${(bytes / 1024).toFixed(1)} КБ`;
  return `${(bytes / 1024 ** 2).toFixed(1)} МБ`;
}

async function loadAudit() {
  const events = await getJson('/audit');
  const panel = $('audit'); panel.replaceChildren(); panel.hidden = false;
  const heading = document.createElement('h2'); heading.textContent = 'Журнал аудита'; panel.append(heading);
  events.forEach(event => {
    const line = document.createElement('p');
    line.textContent = `${new Date(event.created_at).toLocaleString()} · ${event.actor} · ${event.action} · ${event.document_id || '—'}`;
    panel.append(line);
  });
}

function renderUser() {
  $('profile').textContent = `${currentUser.username} · ${currentUser.roles.join(', ')}`;
  $('login').hidden = true; $('logout').hidden = false;
  const privileged = currentUser.roles.some(role => ['librarian', 'admin'].includes(role));
  $('visibility').disabled = !privileged;
  if (!privileged) $('visibility').value = 'private';
  $('audit-button').hidden = !currentUser.roles.includes('admin');
}

function logout() {
  token = null; currentUser = null;
  sessionStorage.removeItem('access_token');
  sessionStorage.removeItem('pkce_verifier');
  sessionStorage.removeItem('oidc_state');
  location.reload();
}

$('login').addEventListener('click', () => login().catch(e => setMessage(e.message, true)));
$('logout').addEventListener('click', logout);
$('refresh').addEventListener('click', () => loadDocuments().catch(e => setMessage(e.message, true)));
$('search').addEventListener('keydown', event => { if (event.key === 'Enter') loadDocuments().catch(e => setMessage(e.message, true)); });
$('audit-button').addEventListener('click', () => loadAudit().catch(e => setMessage(e.message, true)));
$('upload').addEventListener('submit', async event => {
  event.preventDefault();
  try {
    const file = $('file').files[0];
    if (!file) throw new Error('Выберите файл');
    const data = new FormData();
    data.append('file', file); data.append('title', $('title').value.trim()); data.append('visibility', $('visibility').value);
    await api('/documents', {method: 'POST', body: data});
    $('upload').reset(); setMessage('Документ успешно загружен.'); await loadDocuments();
  } catch (error) { setMessage(error.message, true); }
});

(async () => {
  try {
    await processCallback();
    if (!token) return;
    currentUser = await getJson('/me');
    renderUser();
    await loadDocuments();
  } catch (error) { setMessage(error.message, true); }
})();
