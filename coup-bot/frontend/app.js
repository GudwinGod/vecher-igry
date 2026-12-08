/* Coup Telegram Mini App client — hints + motion */

const tg = window.Telegram?.WebApp;
if (tg) {
  tg.ready();
  tg.expand();
  try {
    tg.setHeaderColor("secondary_bg_color");
  } catch (_) {}
}

const ROLE_FALLBACK = {
  duke: "Герцог",
  assassin: "Убийца",
  captain: "Капитан",
  ambassador: "Посол",
  contessa: "Графиня",
};

const ROLE_HINT = {
  duke: "Налог +3; блокирует иностранную помощь",
  assassin: "Убийство: −3 при заявке (без возврата)",
  captain: "Кража 2 монет; блокирует кражу",
  ambassador: "Обмен с двором; блокирует кражу",
  contessa: "Блокирует убийство",
};

const ACTION_HINT = {
  income: "Безопасно: +1 монета. Нельзя оспорить.",
  foreign_aid: "+2 монеты. Любой может заблокировать Герцогом.",
  coup: "За 7 монет цель теряет влияние. Обязательно при 10+.",
  tax: "Заяви Герцога → +3. Можно challenge.",
  assassinate:
    "−3 сразу при заявке (не возвращаются). Challenge; блок Графиней.",
  steal: "Заяви Капитана → 2 у цели. Блок: Капитан/Посол.",
  exchange: "Заяви Посла: посмотри 2 карты двора и оставь нужные.",
};

const PHASE_RU = {
  lobby: "лобби",
  turn: "ход",
  challenge_window: "challenge",
  block_window: "блок",
  block_challenge_window: "challenge блока",
  lose_influence: "сброс",
  exchange_pick: "обмен",
  game_over: "финал",
};

const RULES_HTML = [
  ["Доход", ACTION_HINT.income],
  ["Иностр. помощь", ACTION_HINT.foreign_aid],
  ["Переворот", ACTION_HINT.coup],
  ["Налог (Герцог)", ACTION_HINT.tax],
  ["Убийство (Убийца)", ACTION_HINT.assassinate],
  ["Кража (Капитан)", ACTION_HINT.steal],
  ["Обмен (Посол)", ACTION_HINT.exchange],
  ["Герцог", ROLE_HINT.duke],
  ["Убийца", ROLE_HINT.assassin],
  ["Капитан", ROLE_HINT.captain],
  ["Посол", ROLE_HINT.ambassador],
  ["Графиня", ROLE_HINT.contessa],
  [
    "Challenge",
    "Блеф — актёр теряет влияние; правда — оспаривающий. За убийство 3 монеты уже списаны и не возвращаются.",
  ],
  [
    "Блок",
    "Помощь — Герцог; убийство — Графиня; кража — Капитан/Посол. Успешный блок отменяет эффект, но плата за убийство остаётся.",
  ],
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
  exchangeSelected: [],
  lastToast: 0,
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
  if (name === "home" || name === "lobby") {
    // keep coach for lobby; hide on pure home until needed
  }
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
      if (msg.type === "state" && msg.state) {
        applyState(msg.state);
      }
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
  if (now - state.lastToast < 400) return;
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
  // retrigger animation
  box.style.animation = "none";
  void box.offsetWidth;
  box.style.animation = "";
}

function coachFromState(s) {
  const a = s.actions || {};
  const you = s.you;
  const turnName =
    s.players.find((p) => p.user_id === s.turn_player_id)?.name || "игрок";

  if (s.phase === "lobby") {
    if (you?.is_host) {
      setCoach(
        "Лобби",
        "Дождись 2+ игроков, отметьте «Готов», затем жми «Начать игру».",
        "wait"
      );
    } else {
      setCoach("Лобби", "Нажми «Готов» и жди, пока хост начнёт партию.", "wait");
    }
    return;
  }

  if (s.phase === "game_over") {
    setCoach("Финал", "Партия окончена — можно вернуться в меню.", "info");
    return;
  }

  if (!you?.alive) {
    setCoach("Наблюдение", "Вы выбыли. Следите за ходами остальных.", "wait");
    return;
  }

  if (a.must_lose) {
    setCoach(
      "Потеря влияния",
      "Выбери карту, которую сбросишь. Без влияний — выбываешь.",
      "alert"
    );
    return;
  }

  if (a.must_exchange) {
    setCoach(
      "Обмен",
      "Выбери карты, которые оставишь. Остальные вернутся в колоду двора.",
      "turn"
    );
    return;
  }

  if (a.can_challenge || a.can_pass_challenge) {
    setCoach(
      "Challenge",
      "Можно оспорить роль. Правда — теряешь ты; блеф — теряет заявивший.",
      "alert"
    );
    return;
  }

  if (a.can_block || a.can_pass_block) {
    setCoach(
      "Блок",
      "Можно заявить роль и заблокировать действие — или пропустить.",
      "alert"
    );
    return;
  }

  if (a.can_challenge_block || a.can_pass_block_challenge) {
    setCoach(
      "Challenge блока",
      "Оспорь блок, если думаешь, что это блеф, или прими блок.",
      "alert"
    );
    return;
  }

  if (a.can_act) {
    const must = (you.coins ?? 0) >= 10;
    setCoach(
      "Твой ход",
      must
        ? "У тебя 10+ монет — обязателен переворот."
        : "Выбери действие. На кнопках — краткие подсказки; справка ниже.",
      "turn"
    );
    return;
  }

  setCoach(
    "Жди",
    `Сейчас ходит ${turnName}. Фаза: ${PHASE_RU[s.phase] || s.phase}.`,
    "wait"
  );
}

function runMotions(prev, next) {
  if (!prev || !next) return;

  // Turn change
  if (
    prev.turn_player_id !== next.turn_player_id &&
    next.phase === "turn" &&
    next.turn_player_id
  ) {
    const name =
      next.players.find((p) => p.user_id === next.turn_player_id)?.name || "";
    const yours = next.turn_player_id === next.you?.user_id;
    showToast(yours ? "Твой ход" : `Ход: ${name}`);
  }

  // Phase: challenge / block
  if (prev.phase !== next.phase) {
    if (next.phase === "challenge_window") {
      showToast("Можно Challenge!", "challenge");
      $("actionPanel")?.classList.add("alert-pulse");
      setTimeout(() => $("actionPanel")?.classList.remove("alert-pulse"), 900);
    } else if (next.phase === "block_window") {
      showToast("Окно блока", "block");
    } else if (next.phase === "block_challenge_window") {
      showToast("Challenge блока?", "challenge");
    } else if (next.phase === "lose_influence" && next.loser_id === next.you?.user_id) {
      showToast("Сбрось влияние", "challenge");
    }
  }

  // Coin delta for you
  if (prev.you && next.you && prev.you.coins !== next.you.coins) {
    const d = next.you.coins - prev.you.coins;
    const delta = $("coinsDelta");
    const wrap = $("yourCoins");
    if (delta && wrap) {
      delta.hidden = false;
      delta.textContent = d > 0 ? `+${d}` : `${d}`;
      delta.className = "coins-delta " + (d > 0 ? "up" : "down");
      wrap.classList.add("pulse");
      setTimeout(() => {
        wrap.classList.remove("pulse");
        delta.hidden = true;
      }, 900);
    }
  }

  // Seat coin / influence flashes
  const prevMap = Object.fromEntries((prev.players || []).map((p) => [p.user_id, p]));
  (next.players || []).forEach((p) => {
    const old = prevMap[p.user_id];
    if (!old) return;
    const seat = document.querySelector(`.seat[data-uid="${p.user_id}"]`);
    if (!seat) return;
    if (old.coins !== p.coins) {
      seat.classList.add("coin-flash");
      setTimeout(() => seat.classList.remove("coin-flash"), 700);
    }
    if (old.influences_count > p.influences_count || (old.alive && !p.alive)) {
      seat.classList.add("influence-lost");
      setTimeout(() => seat.classList.remove("influence-lost"), 600);
      if (p.user_id === next.you?.user_id) {
        document.querySelectorAll("#yourCards .card").forEach((c) => {
          c.classList.add("losing");
        });
      }
    }
  });
}

function applyState(s) {
  const prev = state.prev;
  state.game = s;
  state.code = s.code;
  if (s.you?.user_id) state.userId = s.you.user_id;
  if (s.you?.ready != null) state.ready = s.you.ready;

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
    $("winnerTitle").textContent = winner
      ? `🏆 Победитель: ${winner.name}`
      : "Игра окончена";
    $("victoryHint").textContent = youWin
      ? "Ты остался с влиянием — стол твой."
      : "Можно начать новую комнату из меню.";
    coachFromState(s);
    if (!prev || prev.phase !== "game_over") {
      showToast(winner ? `Победа: ${winner.name}` : "Финал");
    }
  } else {
    showScreen("game");
    renderGame(s);
    coachFromState(s);
    // motions after DOM painted
    requestAnimationFrame(() => runMotions(prev, s));
  }

  state.prev = structuredClone
    ? structuredClone({
        phase: s.phase,
        turn_player_id: s.turn_player_id,
        loser_id: s.loser_id,
        players: s.players,
        you: s.you,
      })
    : JSON.parse(
        JSON.stringify({
          phase: s.phase,
          turn_player_id: s.turn_player_id,
          loser_id: s.loser_id,
          players: s.players,
          you: s.you,
        })
      );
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
  const isHost = s.you?.is_host;
  $("btnStart").hidden = !isHost;
}

function roleLabel(s, role) {
  return s.labels?.roles?.[role] || ROLE_FALLBACK[role] || role;
}

function renderGame(s) {
  const you = s.you;
  const table = $("tablePlayers");
  table.innerHTML = "";
  s.players.forEach((p) => {
    const seat = document.createElement("div");
    seat.className = "seat";
    seat.dataset.uid = String(p.user_id);
    if (p.user_id === s.turn_player_id) seat.classList.add("turn");
    if (!p.alive) seat.classList.add("dead");
    seat.innerHTML = `
      <div class="seat-name">${escapeHtml(p.name)}</div>
      <div class="seat-coins">🪙 ${p.coins}</div>
      <div class="seat-meta">${p.alive ? `влияний: ${p.influences_count}` : "выбыл"}</div>
    `;
    table.appendChild(seat);
  });

  const cards = $("yourCards");
  cards.innerHTML = "";
  (you?.influences || []).forEach((r) => {
    const c = document.createElement("div");
    c.className = "card";
    c.dataset.role = r;
    c.innerHTML = `${escapeHtml(roleLabel(s, r))}<span class="card-sub">${escapeHtml(
      ROLE_HINT[r] || ""
    )}</span>`;
    c.title = ROLE_HINT[r] || roleLabel(s, r);
    cards.appendChild(c);
  });
  $("coinsValue").textContent = String(you?.coins ?? 0);

  fillRules($("gameRules"));
  renderActions(s);
  renderLog(s);
}

function renderLog(s) {
  const log = $("gameLog");
  log.innerHTML = (s.log || [])
    .slice()
    .reverse()
    .map((line) => `<div>${escapeHtml(line)}</div>`)
    .join("");
}

function renderActions(s) {
  const panel = $("actionPanel");
  panel.innerHTML = "";
  const a = s.actions || {};
  const you = s.you;

  if (!you?.alive) {
    panel.innerHTML = `<div class="prompt">Вы выбыли — наблюдайте за партией.</div>`;
    return;
  }

  if (a.must_lose) {
    panel.appendChild(promptEl("Выбери влияние, которое сбросишь:"));
    a.lose_options.forEach((role) => {
      panel.appendChild(
        btn(
          roleLabel(s, role),
          async () => {
            document
              .querySelectorAll("#yourCards .card")
              .forEach((c) => {
                if (c.dataset.role === role) c.classList.add("losing");
              });
            await api("/api/game/lose", authPayload({ code: s.code, role }));
          },
          "danger",
          ROLE_HINT[role] || "Эта карта уйдёт из руки"
        )
      );
    });
    return;
  }

  if (a.must_exchange) {
    panel.appendChild(
      promptEl(
        `Выбери ${you.influences.length} карт(ы), которые оставишь (из руки + двора):`
      )
    );
    const pool = s.exchange_pool || [];
    const selected = state.exchangeSelected;
    const need = you.influences.length;

    pool.forEach((role, idx) => {
      const key = `${role}:${idx}`;
      const b = btn(
        roleLabel(s, role) + (selected.includes(key) ? " ✓" : ""),
        () => {
          const i = selected.indexOf(key);
          if (i >= 0) selected.splice(i, 1);
          else if (selected.length < need) selected.push(key);
          renderActions(s);
        },
        selected.includes(key) ? "primary" : "",
        ROLE_HINT[role]
      );
      panel.appendChild(b);
    });

    const confirm = btn(
      `Оставить (${selected.length}/${need})`,
      async () => {
        if (selected.length !== need) return;
        const keep = selected.map((k) => k.split(":")[0]);
        state.exchangeSelected = [];
        await api("/api/game/exchange", authPayload({ code: s.code, keep }));
      },
      "primary"
    );
    confirm.disabled = selected.length !== need;
    panel.appendChild(confirm);
    return;
  }

  if (a.can_act) {
    panel.appendChild(promptEl("Твой ход — выбери действие:"));
    (a.moves || []).forEach((m) => {
      panel.appendChild(
        btn(
          m.label,
          async () => {
            if (m.needs_target) {
              pickTarget(s, m.targets, async (targetId) => {
                await api(
                  "/api/game/action",
                  authPayload({
                    code: s.code,
                    action: m.action,
                    target_id: targetId,
                  })
                );
              });
            } else {
              await api(
                "/api/game/action",
                authPayload({ code: s.code, action: m.action })
              );
            }
          },
          "primary",
          ACTION_HINT[m.action] || ""
        )
      );
    });
  }

  if (a.can_challenge || a.can_pass_challenge) {
    panel.appendChild(promptEl("Можно оспорить заявленную роль:"));
    if (a.can_challenge) {
      panel.appendChild(
        btn(
          "Challenge!",
          async () => {
            await api("/api/game/challenge", authPayload({ code: s.code }));
          },
          "danger",
          "Правда → теряешь влияние; блеф → теряет заявивший"
        )
      );
    }
    if (a.can_pass_challenge) {
      panel.appendChild(
        btn(
          "Пропустить",
          async () => {
            await api("/api/game/pass_challenge", authPayload({ code: s.code }));
          },
          "",
          "Не оспаривать — ход может продолжиться"
        )
      );
    }
  }

  if (a.can_block || a.can_pass_block) {
    panel.appendChild(promptEl("Можно заблокировать:"));
    (a.block_roles || []).forEach((role) => {
      panel.appendChild(
        btn(
          `Блок: ${roleLabel(s, role)}`,
          async () => {
            await api("/api/game/block", authPayload({ code: s.code, role }));
          },
          "danger",
          ROLE_HINT[role] || "Заявить роль для блока"
        )
      );
    });
    if (a.can_pass_block) {
      panel.appendChild(
        btn(
          "Не блокировать",
          async () => {
            await api("/api/game/pass_block", authPayload({ code: s.code }));
          },
          "",
          "Пропустить блок — действие пройдёт"
        )
      );
    }
  }

  if (a.can_challenge_block || a.can_pass_block_challenge) {
    panel.appendChild(promptEl("Оспорить блок?"));
    if (a.can_challenge_block) {
      panel.appendChild(
        btn(
          "Challenge блока",
          async () => {
            await api("/api/game/challenge_block", authPayload({ code: s.code }));
          },
          "danger",
          "Если блок блеф — действие всё же сработает"
        )
      );
    }
    if (a.can_pass_block_challenge) {
      panel.appendChild(
        btn(
          "Принять блок",
          async () => {
            await api(
              "/api/game/pass_block_challenge",
              authPayload({ code: s.code })
            );
          },
          "",
          "Блок остаётся — действие отменяется"
        )
      );
    }
  }

  if (!panel.children.length) {
    panel.appendChild(promptEl("Ждём других игроков…"));
  }
}

function promptEl(text) {
  const d = document.createElement("div");
  d.className = "prompt";
  d.textContent = text;
  return d;
}

function btn(label, onClick, cls = "", hint = "") {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "btn" + (cls ? ` ${cls}` : "") + (hint ? " has-tip" : "");
  if (hint) {
    b.title = hint;
    b.innerHTML = `${escapeHtml(label)}<span class="btn-sub">${escapeHtml(hint)}</span>`;
  } else {
    b.textContent = label;
  }
  b.addEventListener("click", async () => {
    try {
      b.disabled = true;
      await onClick();
    } catch (e) {
      alert(e.message || String(e));
    } finally {
      b.disabled = false;
    }
  });
  return b;
}

function pickTarget(s, targetIds, onPick) {
  const dialog = $("targetDialog");
  const list = $("targetList");
  list.innerHTML = "";
  s.players
    .filter((p) => targetIds.includes(p.user_id))
    .forEach((p) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "btn primary";
      b.textContent = `${p.name} · 🪙${p.coins} · влияний ${p.influences_count}`;
      b.addEventListener("click", async () => {
        dialog.close();
        await onPick(p.user_id);
      });
      list.appendChild(b);
    });
  dialog.showModal();
}

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function setHomeError(msg) {
  $("homeError").textContent = msg || "";
}

// --- wire UI ---

fillRules($("homeRules"));
fillRules($("gameRules"));

$("devBox").hidden = !isDev();
if (isDev() && !state.name) state.name = "Игрок";
if (isDev()) $("devName").value = state.name || "";

const params = new URLSearchParams(location.search);
const startRoom =
  params.get("room") || tg?.initDataUnsafe?.start_param || "";
if (startRoom) $("joinCode").value = startRoom.toUpperCase();

$("btnCreate").addEventListener("click", async () => {
  setHomeError("");
  try {
    const s = await api("/api/room/create", authPayload());
    applyState(s);
    connectWs(s.code, state.userId);
  } catch (e) {
    setHomeError(e.message);
  }
});

$("btnJoin").addEventListener("click", async () => {
  setHomeError("");
  const code = $("joinCode").value.trim().toUpperCase();
  if (!code) {
    setHomeError("Введи код комнаты");
    return;
  }
  try {
    const s = await api("/api/room/join", authPayload({ code }));
    applyState(s);
    connectWs(s.code, state.userId);
  } catch (e) {
    setHomeError(e.message);
  }
});

$("btnReady").addEventListener("click", async () => {
  try {
    await api(
      "/api/room/ready",
      authPayload({ code: state.code, ready: !state.ready })
    );
  } catch (e) {
    alert(e.message);
  }
});

$("btnStart").addEventListener("click", async () => {
  try {
    await api("/api/room/start", authPayload({ code: state.code }));
  } catch (e) {
    alert(e.message);
  }
});

$("btnHome").addEventListener("click", () => {
  state.code = null;
  state.game = null;
  state.prev = null;
  state.exchangeSelected = [];
  if (state.ws) {
    try {
      state.ws.close();
    } catch (_) {}
    state.ws = null;
  }
  $("roomChip").hidden = true;
  $("phaseLabel").textContent = "лобби";
  $("coach").hidden = true;
  showScreen("home");
});

$("copyCode").addEventListener("click", async () => {
  if (!state.code) return;
  try {
    await navigator.clipboard.writeText(state.code);
    showToast(`Код ${state.code}`);
  } catch (_) {
    alert(state.code);
  }
});

$("targetCancel").addEventListener("click", () => $("targetDialog").close());

fetch("/api/health")
  .then((r) => r.json())
  .then((h) => {
    if (h.dev_mode) $("devBox").hidden = false;
  })
  .catch(() => setHomeError("Сервер недоступен"));

showScreen("home");
setCoach(
  "Старт",
  "Создай комнату или войди по коду. В партии подсказки сверху подскажут, что делать.",
  "info"
);
