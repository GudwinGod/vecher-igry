/* 6 Nimmt! Telegram Mini App — hints + motion */

const tg = window.Telegram?.WebApp;
if (tg) {
  tg.ready();
  tg.expand();
  try {
    tg.setHeaderColor("secondary_bg_color");
  } catch (_) {}
}

const PHASE_RU = {
  lobby: "лобби",
  choosing: "выбор карт",
  pick_row: "выбор ряда",
  game_over: "финал",
};

const RULES_HTML = [
  ["Одновременно", "Все выбирают по одной карте из руки, затем карты вскрываются."],
  ["Ряд", "Карта идёт в ряд с ближайшим меньшим концом."],
  ["6-я карта", "Забираешь весь ряд (быки в штраф), твоя карта начинает новый."],
  ["Ниже всех", "Сам выбираешь, какой ряд забрать."],
  ["Быки", "×5→2, ×10→3, ×11→5, 55→7, иначе 1."],
  ["Финал", "Раздачи копятся, пока у кого-то не станет 66+ быков. Меньше — победа; равный минимум — ничья."],
];

const state = {
  initData: tg?.initData || "",
  userId: tg?.initDataUnsafe?.user?.id || null,
  name:
    [tg?.initDataUnsafe?.user?.first_name, tg?.initDataUnsafe?.user?.last_name]
      .filter(Boolean)
      .join(" ") || "",
  code: null,
  game: null,
  prev: null,
  ws: null,
  ready: false,
  selectedCard: null,
  lastToast: 0,
  lastEventKey: null,
};

const $ = (id) => document.getElementById(id);

const screens = {
  home: $("screenHome"),
  lobby: $("screenLobby"),
  game: $("screenGame"),
  over: $("screenOver"),
};

function showScreen(name) {
  Object.entries(screens).forEach(([k, el]) => {
    el.hidden = k !== name;
  });
}

function isDev() {
  return !state.initData;
}

function authPayload(extra = {}) {
  const body = { init_data: state.initData, ...extra };
  if (isDev()) {
    body.name = $("devName").value.trim() || state.name || "Игрок";
    const raw = $("devUserId").value.trim();
    body.user_id = raw ? Number(raw) : state.userId || Math.floor(Math.random() * 1e7);
    state.userId = body.user_id;
    state.name = body.name;
  } else {
    body.name = state.name || "Игрок";
    if (state.userId) body.user_id = state.userId;
  }
  return body;
}

async function api(path, body) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = data.detail || data.message || res.statusText;
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return data;
}

function wsUrl(code, userId) {
  const proto = location.protocol === "https:" ? "wss" : "ws";
  return `${proto}://${location.host}/ws/${code}?user_id=${userId}`;
}

function connectWs(code, userId) {
  if (state.ws) {
    try {
      state.ws.close();
    } catch (_) {}
  }
  const ws = new WebSocket(wsUrl(code, userId));
  state.ws = ws;
  ws.onmessage = (ev) => {
    try {
      const msg = JSON.parse(ev.data);
      if (msg.type === "state" && msg.state) applyState(msg.state);
    } catch (_) {}
  };
  ws.onclose = () => {
    if (state.code === code) {
      setTimeout(() => connectWs(code, userId), 1500);
    }
  };
}

function fillRules(el) {
  if (!el || el.dataset.filled) return;
  el.innerHTML = RULES_HTML.map(
    ([t, d]) => `<li><strong>${escapeHtml(t)}.</strong> ${escapeHtml(d)}</li>`
  ).join("");
  el.dataset.filled = "1";
}

function showToast(text, kind = "") {
  const el = $("fxToast");
  if (!el || !text) return;
  const now = Date.now();
  if (now - state.lastToast < 350) return;
  state.lastToast = now;
  el.textContent = text;
  el.className = "fx-toast show" + (kind ? ` ${kind}` : "");
  el.hidden = false;
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => {
    el.classList.remove("show");
    setTimeout(() => {
      el.hidden = true;
    }, 250);
  }, 1600);
}

function setCoach(title, body, tone = "info") {
  const box = $("coach");
  if (!box) return;
  if (!body) {
    box.hidden = true;
    return;
  }
  box.hidden = false;
  box.dataset.tone = tone;
  $("coachTitle").textContent = title;
  $("coachBody").textContent = body;
  box.style.animation = "none";
  void box.offsetWidth;
  box.style.animation = "";
}

function coachFromState(s) {
  const a = s.actions || {};
  const you = s.you;

  if (s.phase === "lobby") {
    setCoach(
      "Лобби",
      you?.is_host
        ? "Дождись 2+ игроков и жми «Начать игру»."
        : "Нажми «Готов» и жди хоста.",
      "wait"
    );
    return;
  }

  if (s.phase === "game_over") {
    if (s.is_tie) {
      setCoach(
        "Ничья",
        `Одинаковый минимум быков. Порог ${s.score_limit || 66} достигнут — победителя нет.`,
        "info"
      );
      return;
    }
    const winner = s.players.find((p) => p.user_id === s.winner_id);
    const youWin = winner && winner.user_id === s.you?.user_id;
    setCoach(
      "Финал",
      youWin
        ? `Ты набрал меньше всех быков (порог ${s.score_limit || 66}). Можно в меню.`
        : `Победитель — ${winner?.name || "игрок"}. Можно начать новую комнату.`,
      "info"
    );
    return;
  }

  if (a.must_pick_row) {
    setCoach(
      "Карта ниже всех рядов",
      `Карта ${s.picker_card}: выбери ряд, который заберёшь. Его быки добавятся к твоему штрафу.`,
      "alert"
    );
    return;
  }

  if (s.phase === "pick_row" && s.picker_id !== you?.user_id) {
    const name = s.players.find((p) => p.user_id === s.picker_id)?.name || "Игрок";
    setCoach("Жди", `${name} выбирает ряд под карту ${s.picker_card}.`, "wait");
    return;
  }

  if (a.can_choose) {
    if (you?.chosen != null) {
      setCoach(
        "Можно сменить",
        `Выбрана ${you.chosen}. Можно выбрать другую, пока не все сходили.`,
        "turn"
      );
    } else {
      setCoach(
        "Твой ход",
        "Выбери карту из руки. Ищи ряд без 6-й и без слишком больших быков.",
        "turn"
      );
    }
    return;
  }

  setCoach(
    "Жди",
    `Ждём остальных (${s.chosen_count}/${s.player_count}).`,
    "wait"
  );
}

function eventKey(ev) {
  if (!ev) return null;
  return JSON.stringify(ev);
}

function runMotions(prev, next) {
  if (!next) return;
  const ev = next.last_event;
  const key = eventKey(ev);
  if (ev && key !== state.lastEventKey) {
    state.lastEventKey = key;
    if (ev.type === "reveal") {
      showToast("Вскрытие карт!");
    } else if (ev.type === "place") {
      showToast(`Карта ${ev.card} → ряд ${ev.row_index + 1}`);
      const row = document.querySelector(`.row[data-ri="${ev.row_index}"]`);
      row?.classList.add("flash-place");
      setTimeout(() => row?.classList.remove("flash-place"), 700);
    } else if (ev.type === "take_row") {
      showToast(`+${ev.bulls} бык. (ряд ${ev.row_index + 1})`, "danger");
      const row = document.querySelector(`.row[data-ri="${ev.row_index}"]`);
      row?.classList.add("flash-take");
      setTimeout(() => row?.classList.remove("flash-take"), 850);
      const seat = document.querySelector(`.seat[data-uid="${ev.player_id}"]`);
      seat?.classList.add("score-flash");
      setTimeout(() => seat?.classList.remove("score-flash"), 600);
    } else if (ev.type === "need_pick") {
      showToast("Нужно выбрать ряд", "danger");
      $("actionPanel")?.classList.add("alert-pulse");
      setTimeout(() => $("actionPanel")?.classList.remove("alert-pulse"), 900);
    } else if (ev.type === "deal" && ev.deal > 1) {
      showToast(`Новая раздача ${ev.deal}`);
    } else if (ev.type === "game_over") {
      if (ev.is_tie) showToast("Ничья");
      else {
        const w = next.players.find((p) => p.user_id === ev.winner_id);
        showToast(w ? `Победа: ${w.name}` : "Финал");
      }
    }
  }

  if (prev?.you && next.you && prev.you.score !== next.you.score) {
    const d = next.you.score - prev.you.score;
    const delta = $("scoreDelta");
    const wrap = document.querySelector(".score-line");
    if (delta && wrap && d > 0) {
      delta.hidden = false;
      delta.textContent = `+${d}`;
      delta.className = "score-delta up";
      wrap.classList.add("pulse");
      setTimeout(() => {
        wrap.classList.remove("pulse");
        delta.hidden = true;
      }, 900);
    }
  }
}

function applyState(s) {
  const prev = state.prev;
  state.game = s;
  state.code = s.code;
  if (s.you?.user_id) state.userId = s.you.user_id;
  if (s.you?.ready != null) state.ready = s.you.ready;
  if (s.you?.chosen != null) state.selectedCard = s.you.chosen;
  if (s.phase === "choosing" && s.you?.chosen == null) state.selectedCard = null;

  $("roomChip").hidden = false;
  $("roomCode").textContent = s.code;
  $("phaseLabel").textContent = PHASE_RU[s.phase] || s.phase;

  if (s.phase === "lobby") {
    showScreen("lobby");
    renderLobby(s);
    coachFromState(s);
  } else if (s.phase === "game_over") {
    showScreen("over");
    const winner = s.players.find((p) => p.user_id === s.winner_id);
    const youWin = winner && winner.user_id === s.you?.user_id;
    const tied = new Set(s.tied_ids || []);
    if (s.is_tie) {
      $("winnerTitle").textContent = "🤝 Ничья";
      $("victoryHint").textContent = `Одинаковый минимум при пороге ${
        s.score_limit || 66
      }. Можно начать новую комнату из меню.`;
    } else {
      $("winnerTitle").textContent = winner
        ? `🏆 Победитель: ${winner.name}`
        : "Игра окончена";
      $("victoryHint").textContent = youWin
        ? `Меньше всех быков при пороге ${s.score_limit || 66} — стол твой.`
        : "Можно начать новую комнату из меню.";
    }
    const ul = $("finalScores");
    ul.innerHTML = "";
    [...s.players]
      .sort((a, b) => a.score - b.score)
      .forEach((p) => {
        const li = document.createElement("li");
        if ((!s.is_tie && p.user_id === s.winner_id) || (s.is_tie && tied.has(p.user_id))) {
          li.className = "winner";
        }
        li.innerHTML = `<span>${escapeHtml(p.name)}</span><span>${p.score} бык.</span>`;
        ul.appendChild(li);
      });
    coachFromState(s);
    requestAnimationFrame(() => runMotions(prev, s));
  } else {
    showScreen("game");
    renderGame(s);
    coachFromState(s);
    requestAnimationFrame(() => runMotions(prev, s));
  }

  const snap = {
    phase: s.phase,
    players: s.players,
    you: s.you,
    last_event: s.last_event,
  };
  state.prev = structuredClone ? structuredClone(snap) : JSON.parse(JSON.stringify(snap));
}

function renderLobby(s) {
  const ul = $("lobbyPlayers");
  ul.innerHTML = "";
  s.players.forEach((p) => {
    const li = document.createElement("li");
    const left = document.createElement("span");
    left.textContent = p.name + (p.is_host ? " · хост" : "");
    const right = document.createElement("span");
    right.className = "badge";
    right.textContent = p.ready ? "готов" : "ждёт";
    li.append(left, right);
    ul.appendChild(li);
  });
  $("btnReady").textContent = state.ready ? "Не готов" : "Готов";
  $("btnStart").hidden = !s.you?.is_host;
}

function cardBulls(n) {
  if (n === 55) return 7;
  if (n % 11 === 0) return 5;
  if (n % 10 === 0) return 3;
  if (n % 5 === 0) return 2;
  return 1;
}

function bullLabel(n) {
  return "🐂".repeat(Math.min(n, 5)) + (n > 5 ? `×${n}` : "");
}

function isHot(n) {
  return n % 5 === 0 || n % 11 === 0;
}

function renderMiniCard(n) {
  const bulls = cardBulls(n);
  const hot = isHot(n) ? " hot" : "";
  return `<div class="mini-card${hot}" data-n="${n}"><span>${n}</span><span class="bulls">${bullLabel(bulls)}</span></div>`;
}

function renderGame(s) {
  const board = $("scoreboard");
  board.innerHTML = "";
  s.players.forEach((p) => {
    const seat = document.createElement("div");
    seat.className = "seat" + (p.has_chosen ? " picked" : "");
    seat.dataset.uid = String(p.user_id);
    seat.innerHTML = `
      <div class="seat-name">${escapeHtml(p.name)}</div>
      <div class="seat-meta">${p.score} бык. · карт ${p.hand_count}${
      p.has_chosen ? " · ✓" : ""
    }</div>`;
    board.appendChild(seat);
  });

  const deal = s.deal || 1;
  const limit = s.score_limit || 66;
  $("roundLabel").textContent = `Раздача ${deal} · раунд ${s.round || 1}/${
    s.rounds_total || 10
  } · до ${limit}`;
  $("chosenLabel").textContent = `${s.chosen_count}/${s.player_count} выбрали`;

  const rowsEl = $("rowsBoard");
  rowsEl.innerHTML = "";
  const mustPick = s.actions?.must_pick_row;
  (s.rows || []).forEach((row, i) => {
    const div = document.createElement("div");
    div.className = "row" + (mustPick ? " pickable" : "");
    div.dataset.ri = String(i);
    div.innerHTML = `
      <div class="row-index">${i + 1}</div>
      <div class="row-cards">${row.cards.map((c) => renderMiniCard(c)).join("")}</div>
      <div class="row-bulls">${row.bulls} 🐂</div>`;
    if (mustPick) {
      div.addEventListener("click", async () => {
        try {
          const st = await api(
            "/api/game/pick_row",
            authPayload({ code: s.code, row_index: i })
          );
          applyState(st);
        } catch (e) {
          showToast(String(e.message || e), "danger");
        }
      });
    }
    rowsEl.appendChild(div);
  });

  const you = s.you;
  const cards = $("yourCards");
  cards.innerHTML = "";
  const canChoose = !!s.actions?.can_choose;
  (you?.hand || []).forEach((n, idx) => {
    const bulls = you.hand_bulls?.[idx] ?? 1;
    const c = document.createElement("button");
    c.type = "button";
    c.className =
      "card" +
      (isHot(n) ? " hot" : "") +
      (state.selectedCard === n || you.chosen === n ? " selected" : "") +
      (!canChoose ? " disabled" : "");
    c.innerHTML = `<span>${n}</span><span class="bulls">${bullLabel(bulls)}</span>`;
    c.disabled = !canChoose;
    if (canChoose) {
      c.addEventListener("click", async () => {
        state.selectedCard = n;
        c.classList.add("fly-out");
        try {
          const st = await api(
            "/api/game/choose",
            authPayload({ code: s.code, card: n })
          );
          applyState(st);
        } catch (e) {
          showToast(String(e.message || e), "danger");
          renderGame(state.game);
        }
      });
    }
    cards.appendChild(c);
  });
  $("yourScore").textContent = String(you?.score ?? 0);

  fillRules($("gameRules"));
  renderActions(s);
  renderLog(s);
}

function renderActions(s) {
  const panel = $("actionPanel");
  panel.innerHTML = "";
  const a = s.actions || {};

  if (a.must_pick_row) {
    const p = document.createElement("div");
    p.className = "prompt";
    p.textContent = `Карта ${s.picker_card} не подходит ни к одному ряду — нажми на ряд, который заберёшь.`;
    panel.appendChild(p);
    return;
  }

  if (a.can_choose) {
    const p = document.createElement("div");
    p.className = "prompt";
    p.textContent = s.you?.chosen
      ? `Выбрана карта ${s.you.chosen}. Можно сменить до вскрытия.`
      : "Нажми карту в руке, чтобы сыграть её в этом раунде.";
    panel.appendChild(p);
    return;
  }

  if (s.phase === "choosing") {
    const p = document.createElement("div");
    p.className = "prompt";
    p.textContent = "Карта отправлена. Ждём остальных игроков…";
    panel.appendChild(p);
  }
}

function renderLog(s) {
  const log = $("gameLog");
  log.innerHTML = (s.log || [])
    .slice()
    .reverse()
    .map((line) => `<div>${escapeHtml(line)}</div>`)
    .join("");
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function afterEnterRoom(st) {
  applyState(st);
  connectWs(st.code, state.userId);
}

async function onCreate() {
  $("homeError").textContent = "";
  try {
    const st = await api("/api/room/create", authPayload());
    afterEnterRoom(st);
  } catch (e) {
    $("homeError").textContent = String(e.message || e);
  }
}

async function onJoin() {
  $("homeError").textContent = "";
  const code = $("joinCode").value.trim().toUpperCase();
  if (!code) {
    $("homeError").textContent = "Введи код комнаты";
    return;
  }
  try {
    const st = await api("/api/room/join", authPayload({ code }));
    afterEnterRoom(st);
  } catch (e) {
    $("homeError").textContent = String(e.message || e);
  }
}

async function onReady() {
  const s = state.game;
  if (!s) return;
  const next = !state.ready;
  try {
    const st = await api("/api/room/ready", authPayload({ code: s.code, ready: next }));
    applyState(st);
  } catch (e) {
    showToast(String(e.message || e), "danger");
  }
}

async function onStart() {
  const s = state.game;
  if (!s) return;
  try {
    const st = await api("/api/room/start", authPayload({ code: s.code }));
    applyState(st);
  } catch (e) {
    showToast(String(e.message || e), "danger");
  }
}

function goHome() {
  if (state.ws) {
    try {
      state.ws.close();
    } catch (_) {}
  }
  state.ws = null;
  state.code = null;
  state.game = null;
  state.prev = null;
  state.ready = false;
  state.selectedCard = null;
  state.lastEventKey = null;
  $("roomChip").hidden = true;
  $("coach").hidden = true;
  showScreen("home");
  $("phaseLabel").textContent = "лобби";
}

function boot() {
  fillRules($("homeRules"));
  if (isDev()) {
    $("devBox").hidden = false;
    if (!$("devName").value) $("devName").value = state.name || "Alice";
    if (!$("devUserId").value && state.userId) $("devUserId").value = String(state.userId);
  }

  $("btnCreate").addEventListener("click", onCreate);
  $("btnJoin").addEventListener("click", onJoin);
  $("btnReady").addEventListener("click", onReady);
  $("btnStart").addEventListener("click", onStart);
  $("btnHome").addEventListener("click", goHome);
  $("copyCode").addEventListener("click", async () => {
    const code = $("roomCode").textContent;
    try {
      await navigator.clipboard.writeText(code);
      showToast("Код скопирован");
    } catch (_) {
      showToast(code);
    }
  });

  const params = new URLSearchParams(location.search);
  const room = (params.get("room") || tg?.initDataUnsafe?.start_param || "").toUpperCase();
  if (room) $("joinCode").value = room;

  showScreen("home");
}

boot();
