/* Coup Telegram Mini App client */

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

const state = {
  initData: tg?.initData || "",
  userId: tg?.initDataUnsafe?.user?.id || null,
  name:
    [tg?.initDataUnsafe?.user?.first_name, tg?.initDataUnsafe?.user?.last_name]
      .filter(Boolean)
      .join(" ") || "",
  code: null,
  game: null,
  ws: null,
  ready: false,
  exchangeSelected: [],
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
      if (msg.type === "state" && msg.state) {
        applyState(msg.state);
      }
    } catch (_) {}
  };
  ws.onclose = () => {
    // soft reconnect while in room
    if (state.code === code) {
      setTimeout(() => connectWs(code, userId), 1500);
    }
  };
}

function applyState(s) {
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
  } else if (s.phase === "game_over") {
    showScreen("over");
    const winner = s.players.find((p) => p.user_id === s.winner_id);
    $("winnerTitle").textContent = winner
      ? `🏆 Победитель: ${winner.name}`
      : "Игра окончена";
  } else {
    showScreen("game");
    renderGame(s);
  }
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
    if (p.user_id === s.turn_player_id) seat.classList.add("turn");
    if (!p.alive) seat.classList.add("dead");
    seat.innerHTML = `
      <div class="seat-name">${escapeHtml(p.name)}</div>
      <div>🪙 ${p.coins}</div>
      <div class="seat-meta">${p.alive ? `влияний: ${p.influences_count}` : "выбыл"}</div>
    `;
    table.appendChild(seat);
  });

  const cards = $("yourCards");
  cards.innerHTML = "";
  (you?.influences || []).forEach((r) => {
    const c = document.createElement("div");
    c.className = "card";
    c.textContent = roleLabel(s, r);
    c.dataset.role = r;
    cards.appendChild(c);
  });
  $("yourCoins").textContent = `Монеты: ${you?.coins ?? 0}`;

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
        btn(roleLabel(s, role), async () => {
          await api("/api/game/lose", authPayload({ code: s.code, role }));
        }, "danger")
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
        selected.includes(key) ? "primary" : ""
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
        btn(m.label, async () => {
          if (m.needs_target) {
            pickTarget(s, m.targets, async (targetId) => {
              await api(
                "/api/game/action",
                authPayload({ code: s.code, action: m.action, target_id: targetId })
              );
            });
          } else {
            await api(
              "/api/game/action",
              authPayload({ code: s.code, action: m.action })
            );
          }
        }, "primary")
      );
    });
  }

  if (a.can_challenge || a.can_pass_challenge) {
    panel.appendChild(promptEl("Можно оспорить заявленную роль:"));
    if (a.can_challenge) {
      panel.appendChild(
        btn("Challenge!", async () => {
          await api("/api/game/challenge", authPayload({ code: s.code }));
        }, "danger")
      );
    }
    if (a.can_pass_challenge) {
      panel.appendChild(
        btn("Пропустить", async () => {
          await api("/api/game/pass_challenge", authPayload({ code: s.code }));
        })
      );
    }
  }

  if (a.can_block || a.can_pass_block) {
    panel.appendChild(promptEl("Можно заблокировать:"));
    (a.block_roles || []).forEach((role) => {
      panel.appendChild(
        btn(`Блок: ${roleLabel(s, role)}`, async () => {
          await api("/api/game/block", authPayload({ code: s.code, role }));
        }, "danger")
      );
    });
    if (a.can_pass_block) {
      panel.appendChild(
        btn("Не блокировать", async () => {
          await api("/api/game/pass_block", authPayload({ code: s.code }));
        })
      );
    }
  }

  if (a.can_challenge_block || a.can_pass_block_challenge) {
    panel.appendChild(promptEl("Оспорить блок?"));
    if (a.can_challenge_block) {
      panel.appendChild(
        btn("Challenge блока", async () => {
          await api("/api/game/challenge_block", authPayload({ code: s.code }));
        }, "danger")
      );
    }
    if (a.can_pass_block_challenge) {
      panel.appendChild(
        btn("Принять блок", async () => {
          await api("/api/game/pass_block_challenge", authPayload({ code: s.code }));
        })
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

function btn(label, onClick, cls = "") {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "btn" + (cls ? ` ${cls}` : "");
  b.textContent = label;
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
      b.textContent = p.name;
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

$("devBox").hidden = !isDev();
if (isDev() && !state.name) state.name = "Игрок";
if (isDev()) $("devName").value = state.name || "";

// deep link ?room=CODE or Telegram start_param
const params = new URLSearchParams(location.search);
const startRoom =
  params.get("room") ||
  tg?.initDataUnsafe?.start_param ||
  "";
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
  state.exchangeSelected = [];
  if (state.ws) {
    try {
      state.ws.close();
    } catch (_) {}
    state.ws = null;
  }
  $("roomChip").hidden = true;
  $("phaseLabel").textContent = "лобби";
  showScreen("home");
});

$("copyCode").addEventListener("click", async () => {
  if (!state.code) return;
  try {
    await navigator.clipboard.writeText(state.code);
    if (tg?.showPopup) {
      tg.showPopup({ message: `Код ${state.code} скопирован` });
    }
  } catch (_) {
    alert(state.code);
  }
});

$("targetCancel").addEventListener("click", () => $("targetDialog").close());

// health → detect server
fetch("/api/health")
  .then((r) => r.json())
  .then((h) => {
    if (h.dev_mode) $("devBox").hidden = false;
  })
  .catch(() => setHomeError("Сервер недоступен"));

showScreen("home");
