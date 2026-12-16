const tokenKey = "watchqueue_token";
let mode = "login";
let queue = [];

const banner = document.getElementById("banner");
const authPanel = document.getElementById("auth-panel");
const appPanel = document.getElementById("app-panel");
const userBox = document.getElementById("user-box");

function showMessage(text, ok) {
  banner.textContent = text;
  banner.classList.remove("hidden", "ok");
  if (ok) banner.classList.add("ok");
}

function clearMessage() {
  banner.classList.add("hidden");
  banner.textContent = "";
}

async function api(path, options = {}) {
  const headers = Object.assign({ "Content-Type": "application/json" }, options.headers || {});
  const token = localStorage.getItem(tokenKey);
  if (token) headers.Authorization = "Bearer " + token;
  const response = await fetch(path, Object.assign({}, options, { headers }));
  if (response.status === 204) return null;
  const text = await response.text();
  let data = null;
  if (text) {
    try { data = JSON.parse(text); } catch (_err) { data = null; }
  }
  if (!response.ok) {
    const error = new Error(data && data.error && data.error.message ? data.error.message : "Не удалось выполнить запрос.");
    error.code = data && data.error ? data.error.code : "HTTP_ERROR";
    throw error;
  }
  return data;
}

function fmt(minutes) {
  const value = Number(minutes) || 0;
  const hours = Math.floor(value / 60);
  const rest = value % 60;
  if (hours <= 0) return rest + " мин";
  return hours + " ч " + rest + " мин";
}

function statusLabel(status) {
  if (status === "watching") return "смотрю";
  if (status === "done") return "просмотрено";
  return "в очереди";
}

async function refresh() {
  queue = await api("/api/queue");
  const summary = await api("/api/plan/summary");
  renderQueue();
  const summaryNode = document.getElementById("summary");
  if (!summary.items.length) {
    summaryNode.textContent = "Очередь пуста.";
  } else {
    summaryNode.textContent = "До конца очереди: " + fmt(summary.total_remaining_minutes) + ".";
  }
}

function renderQueue() {
  const root = document.getElementById("queue");
  root.innerHTML = "";
  if (!queue.length) {
    root.innerHTML = "<p class='hint'>Пока ничего нет.</p>";
    return;
  }
  queue.forEach((item, index) => {
    const media = item.media;
    const box = document.createElement("article");
    box.className = "q-item";
    const title = document.createElement("h3");
    title.textContent = media.title + (media.year ? " (" + media.year + ")" : "");
    const meta = document.createElement("p");
    meta.className = "meta";
    const kind = media.type === "series" ? "сериал" : "фильм";
    const left = item.plannable ? "осталось " + fmt(item.remaining_minutes) : (item.plan_error || "нет данных о длительности");
    meta.textContent = kind + " · " + statusLabel(item.status) + " · " + left;
    box.append(title, meta);

    const form = document.createElement("form");
    form.className = "stack";
    form.dataset.id = String(item.id);
    if (media.type === "series") {
      form.append(field("Серий всего", "episode_count", item.episode_count));
      form.append(field("Минут на серию", "avg_episode_minutes", item.avg_episode_minutes));
      form.append(field("Серий уже посмотрено", "progress_episode", item.progress_episode));
      form.append(field("Минут текущей серии", "progress_minutes", item.progress_minutes));
    } else {
      form.append(field("Длительность, мин", "runtime_minutes", item.runtime_minutes));
      form.append(field("Уже посмотрено, мин", "progress_minutes", item.progress_minutes));
    }
    const actions = document.createElement("div");
    actions.className = "actions";
    actions.append(
      button("Сохранить", "submit"),
      button("Выше", "button", () => move(index, -1), index === 0),
      button("Ниже", "button", () => move(index, 1), index === queue.length - 1),
      button("Готово", "button", () => markDone(item.id)),
      button("Удалить", "button", () => removeItem(item.id), false, true),
    );
    form.append(actions);
    form.addEventListener("submit", (event) => saveItem(event, item.id, media.type));
    box.append(form);
    root.append(box);
  });
}

function field(labelText, name, value) {
  const label = document.createElement("label");
  label.textContent = labelText;
  const input = document.createElement("input");
  input.type = "number";
  input.min = "0";
  input.name = name;
  input.value = value == null ? "" : String(value);
  label.append(input);
  return label;
}

function button(text, type, onClick, disabled, danger) {
  const node = document.createElement("button");
  node.type = type;
  node.textContent = text;
  if (type !== "submit") node.className = danger ? "danger" : "ghost";
  if (disabled) node.disabled = true;
  if (onClick) node.addEventListener("click", onClick);
  return node;
}

async function saveItem(event, id, kind) {
  event.preventDefault();
  const form = event.currentTarget;
  const payload = {};
  const names = kind === "series"
    ? ["episode_count", "avg_episode_minutes", "progress_episode", "progress_minutes"]
    : ["runtime_minutes", "progress_minutes"];
  names.forEach((name) => {
    const raw = form.elements[name].value;
    if (raw !== "") payload[name] = Number(raw);
  });
  try {
    clearMessage();
    await api("/api/queue/" + id, { method: "PATCH", body: JSON.stringify(payload) });
    await refresh();
    showMessage("Сохранено.", true);
  } catch (error) {
    showMessage(error.message);
  }
}

async function move(index, direction) {
  const ids = queue.map((item) => item.id);
  const target = index + direction;
  if (target < 0 || target >= ids.length) return;
  const swap = ids[index];
  ids[index] = ids[target];
  ids[target] = swap;
  try {
    clearMessage();
    await api("/api/queue/reorder", { method: "PUT", body: JSON.stringify({ ids }) });
    await refresh();
  } catch (error) {
    showMessage(error.message);
  }
}

async function markDone(id) {
  try {
    clearMessage();
    await api("/api/queue/" + id, { method: "PATCH", body: JSON.stringify({ status: "done" }) });
    await refresh();
  } catch (error) {
    showMessage(error.message);
  }
}

async function removeItem(id) {
  try {
    clearMessage();
    await api("/api/queue/" + id, { method: "DELETE" });
    await refresh();
  } catch (error) {
    showMessage(error.message);
  }
}

function showApp(username) {
  authPanel.classList.add("hidden");
  appPanel.classList.remove("hidden");
  userBox.classList.remove("hidden");
  userBox.innerHTML = "";
  const name = document.createElement("span");
  name.textContent = username;
  const logout = document.createElement("button");
  logout.type = "button";
  logout.className = "ghost";
  logout.textContent = "Выйти";
  logout.addEventListener("click", () => {
    localStorage.removeItem(tokenKey);
    location.reload();
  });
  userBox.append(name, logout);
}

function showAuth() {
  authPanel.classList.remove("hidden");
  appPanel.classList.add("hidden");
  userBox.classList.add("hidden");
}

document.getElementById("tab-login").addEventListener("click", () => setMode("login"));
document.getElementById("tab-register").addEventListener("click", () => setMode("register"));

function setMode(next) {
  mode = next;
  document.getElementById("tab-login").classList.toggle("active", mode === "login");
  document.getElementById("tab-register").classList.toggle("active", mode === "register");
  document.getElementById("auth-submit").textContent = mode === "login" ? "Войти" : "Создать аккаунт";
}

document.getElementById("auth-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const payload = {
    username: form.username.value,
    password: form.password.value,
  };
  try {
    clearMessage();
    if (mode === "register") {
      await api("/api/auth/register", { method: "POST", body: JSON.stringify(payload) });
    }
    const token = await api("/api/auth/login", { method: "POST", body: JSON.stringify(payload) });
    localStorage.setItem(tokenKey, token.access_token);
    const me = await api("/api/auth/me");
    showApp(me.username);
    await refresh();
    showMessage(mode === "register" ? "Аккаунт создан." : "Вы вошли.", true);
  } catch (error) {
    showMessage(error.message);
  }
});

document.getElementById("search-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const query = event.currentTarget.q.value;
  const root = document.getElementById("search-results");
  root.innerHTML = "";
  try {
    clearMessage();
    const hits = await api("/api/movies/search?q=" + encodeURIComponent(query));
    if (!hits.length) {
      root.innerHTML = "<p class='hint'>Ничего не найдено.</p>";
      return;
    }
    hits.forEach((hit) => root.append(renderHit(hit)));
  } catch (error) {
    showMessage(error.message);
  }
});

function renderHit(hit) {
  const box = document.createElement("article");
  box.className = "hit";
  const title = document.createElement("h3");
  title.textContent = hit.title + (hit.year ? " (" + hit.year + ")" : "");
  const meta = document.createElement("p");
  meta.className = "meta";
  meta.textContent = hit.type === "series" ? "сериал" : "фильм";
  const extra = document.createElement("div");
  extra.className = "row hidden";
  const runtime = numberInput("runtime_minutes", "Длительность");
  const episodes = numberInput("episode_count", "Серий");
  const avg = numberInput("avg_episode_minutes", "Мин/серия");
  extra.append(runtime.label, episodes.label, avg.label);
  const add = document.createElement("button");
  add.type = "button";
  add.textContent = "В очередь";
  add.addEventListener("click", () => addFromSearch(hit, extra, { runtime, episodes, avg }));
  box.append(title, meta, extra, add);
  return box;
}

function numberInput(name, labelText) {
  const label = document.createElement("label");
  label.textContent = labelText;
  const input = document.createElement("input");
  input.type = "number";
  input.min = "1";
  input.name = name;
  label.append(input);
  return { label, input };
}

async function addFromSearch(hit, extra, fields) {
  const payload = { external_id: hit.external_id };
  ["runtime", "episodes", "avg"].forEach((key) => {
    const name = fields[key].input.name;
    const raw = fields[key].input.value;
    if (raw) payload[name] = Number(raw);
  });
  try {
    clearMessage();
    await api("/api/queue", { method: "POST", body: JSON.stringify(payload) });
    await refresh();
    showMessage("Добавлено в очередь: " + hit.title, true);
  } catch (error) {
    if (error.code === "MEDIA_INCOMPLETE") extra.classList.remove("hidden");
    showMessage(error.message);
  }
}

document.getElementById("manual-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const payload = {
    title: form.title.value,
    type: form.type.value,
    year: form.year.value || null,
  };
  ["runtime_minutes", "episode_count", "avg_episode_minutes"].forEach((name) => {
    if (form.elements[name].value) payload[name] = Number(form.elements[name].value);
  });
  try {
    clearMessage();
    await api("/api/queue", { method: "POST", body: JSON.stringify(payload) });
    form.reset();
    await refresh();
    showMessage("Добавлено в очередь.", true);
  } catch (error) {
    showMessage(error.message);
  }
});

document.getElementById("plan-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const minutes = Number(event.currentTarget.available_minutes.value);
  const root = document.getElementById("plan-result");
  root.innerHTML = "";
  try {
    clearMessage();
    const plan = await api("/api/plan/session", {
      method: "POST",
      body: JSON.stringify({ available_minutes: minutes }),
    });
    const message = document.createElement("p");
    message.textContent = plan.message;
    root.append(message);
    plan.segments.forEach((segment) => {
      const row = document.createElement("div");
      row.className = "segment";
      const title = document.createElement("strong");
      title.textContent = segment.title;
      const text = document.createElement("div");
      text.textContent = segment.description;
      row.append(title, text);
      root.append(row);
    });
    if (!plan.segments.length) {
      const empty = document.createElement("p");
      empty.className = "hint";
      empty.textContent = "В этот промежуток ничего не поставлено.";
      root.append(empty);
    }
  } catch (error) {
    showMessage(error.message);
  }
});

async function boot() {
  const token = localStorage.getItem(tokenKey);
  if (!token) {
    showAuth();
    return;
  }
  try {
    const me = await api("/api/auth/me");
    showApp(me.username);
    await refresh();
  } catch (_error) {
    localStorage.removeItem(tokenKey);
    showAuth();
  }
}

boot();
