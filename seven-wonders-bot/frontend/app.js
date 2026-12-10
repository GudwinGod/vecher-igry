/* 7 Wonders Telegram Mini App — hints + motion */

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
  drafting: "драфт",
  hali_discard: "сброс Галикарнаса",
  age_resolve: "война",
  game_over: "финал",
};

const AGE_RU = { 1: "I", 2: "II", 3: "III" };

const RES_RU = {
  wood: "🌲",
  stone: "🪨",
  ore: "⛏️",
  clay: "🧱",
  glass: "🔷",
  papyrus: "📜",
  textile: "🧵",
};

const RULES_HTML = [
  ["Лобби", "3–7 игроков. Хост стартует — каждому случайное чудо света."],
  ["Драфт", "В возрасте у всех по 7 карт. Одновременно выбираете карту и действие, затем руки передаются."],
  ["Действия", "Построить карту, построить этап чуда (карта под чудо) или сбросить за 3 монеты."],
  ["Ресурсы", "Свои + чудо; недостающее покупается у соседей (обычно по 2💰)."],
  ["Война", "В конце возраста сравниваете военную силу с соседями (±1 / 3 / 5)."],
  ["Победа", "После III возраста: военные + казна/3 + чудо + синие + коммерция + гильдии + наука."],
];

const GAME_HELP = [
  ["Построить", "Платишь стоимость (или бесплатно по цепочке / Олимпии)."],
  ["Чудо", "Тратишь карту как «строительный материал» и платишь этап чуда."],
  ["Сброс", "+3 монеты. Карта уходит в общий сброс."],
  ["Передача", "Возраст I и III — влево; II — вправо."],
  ["Галикарнас", "После этапа чуда можно бесплатно взять карту из сброса."],
];

/** Full rules for the Rules modal — sections + key points. */
const FULL_RULES = [
  {
    id: "overview",
    title: "Цель и старт",
    key: "Набери больше всех победных очков за три возраста. 3–7 игроков, у каждого своё чудо света и стартовые 3 монеты.",
    points: [
      ["Цель", "Побеждает игрок с наибольшей суммой очков после возраста III."],
      ["Лобби", "Хост создаёт комнату, остальные входят по коду. Нужно минимум 3 игрока."],
      ["Старт", "Каждому случайно выдаётся чудо (сторона A) и по 3 монеты. Рука видна только тебе."],
      ["Соседи", "Слева и справа за столом — важные для торговли и войны."],
    ],
  },
  {
    id: "draft",
    title: "Драфт",
    key: "Все одновременно выбирают одну карту из руки и действие. Затем руки передаются соседу.",
    points: [
      ["Раздача", "В начале возраста у каждого 7 карт своего возраста."],
      ["Одновременность", "Пока не все сходили, можно сменить выбранную карту и действие."],
      ["Передача", "Возрасты I и III — руки влево; возраст II — вправо."],
      ["6 раундов", "Шесть раз выбираете карту; седьмая (последняя) уходит в сброс без эффекта."],
    ],
  },
  {
    id: "ages",
    title: "Три возраста",
    key: "Игра = возраст I → война → II → война → III → война → подсчёт.",
    points: [
      ["Возраст I", "Базовые ресурсы, лёгкие постройки, торговые посты, наука ×1."],
      ["Возраст II", "Усиленные ресурсы, стены (⚔️2), цепочки от карт I возраста."],
      ["Возраст III", "Дорогие синие/красные/зелёные и фиолетовые гильдии."],
      ["Между возрастами", "Считается военная сила с соседями, затем новая раздача."],
    ],
  },
  {
    id: "actions",
    title: "Действия за ход",
    key: "Три варианта на выбранную карту: построить, этап чуда или сброс за 3 монеты.",
    points: [
      ["Построить", "Платишь стоимость ресурсами/монетами (или бесплатно по цепочке). Карта ложится на твой стол."],
      ["Чудо", "Карта уходит «под чудо» как материал; платишь стоимость текущего этапа чуда."],
      ["Сброс", "+3 монеты сразу; карта в общий сброс."],
      ["Уникальность", "Нельзя построить вторую постройку с тем же названием."],
      ["Цепочки", "Некоторые карты бесплатны, если уже есть указанная предыдущая постройка."],
    ],
  },
  {
    id: "resources",
    title: "Ресурсы и торговля",
    key: "Свои ресурсы + ресурс чуда. Недостающее покупай у соседей слева/справа — обычно по 2 монеты за единицу.",
    points: [
      ["Производство", "Коричневые (сырьё) и серые (готовые) карты, плюс стартовый ресурс чуда."],
      ["Выбор (OR)", "Некоторые карты/этапы дают «один из» ресурсов — выбирается при оплате."],
      ["Покупка", "Можно купить только то, что сосед производит. Деньги уходят соседу."],
      ["Цена 2💰", "Базовая цена за единицу у соседа."],
      ["Дешевле", "Восточный/западный торговый пост — сырьё у одного соседа по 1💰; рынок — готовые ресурсы по 1💰."],
      ["Свои не продаёшь себе", "Торговля только с соседями, не со всеми за столом."],
    ],
  },
  {
    id: "military",
    title: "Военные",
    key: "В конце каждого возраста сравни силу (щиты) с соседями. Победа: +1 / +3 / +5; поражение: −1.",
    points: [
      ["Сила", "Сумма щитов на красных картах и этапах чуда (например, Родос)."],
      ["Конфликт", "Отдельно с левым и с правым соседом."],
      ["Очки", "Возраст I → +1; II → +3; III → +5 победителю каждой пары. Проигравший всегда −1."],
      ["Ничья", "При равной силе жетонов нет."],
      ["Подсчёт", "Сумма всех жетонов (плюс и минус) идёт в финальные очки."],
    ],
  },
  {
    id: "science",
    title: "Наука",
    key: "Три символа: компас, табличка, шестерня. Очки = квадраты количеств + 7×число полных наборов.",
    points: [
      ["Символы", "Зелёные карты дают один из трёх научных символов."],
      ["Формула", "n² за каждый тип + 7 очков за каждый комплект из трёх разных символов."],
      ["Пример", "2 / 1 / 1 → 4+1+1 + 7 = 13 очков."],
      ["Джокеры", "Этап Вавилона и Гильдия учёных дают «дикий» символ — выбирается оптимально при подсчёте."],
    ],
  },
  {
    id: "wonders",
    title: "Чудеса",
    key: "У каждого 3 этапа. Строишь этап действием «Чудо»: платишь стоимость этапа, карта уходит под чудо.",
    points: [
      ["Этапы", "Обычно 3 ступени с ресурсами; дают VP, щиты, монеты или особый эффект."],
      ["Родос", "Военные щиты на этапах."],
      ["Александрия", "Этапы с выбором ресурсов."],
      ["Эфес", "Монеты и победные очки."],
      ["Вавилон", "Научный джокер на среднем этапе."],
      ["Олимпия", "Раз за возраст — бесплатная постройка карты (кнопка «Бесплатно»)."],
      ["Галикарнас", "После этапа — бесплатно взять карту из сброса."],
      ["Гиза", "Только победные очки на этапах."],
    ],
  },
  {
    id: "cards",
    title: "Цвета карт",
    key: "Коричневые/серые — ресурсы; синие — VP; жёлтые — торговля/монеты; красные — щиты; зелёные — наука; фиолетовые — гильдии (III).",
    points: [
      ["Коричневые", "Сырьё: дерево, камень, руда, глина."],
      ["Серые", "Готовые: стекло, папирус, ткань."],
      ["Синие", "Гражданские постройки — сразу победные очки."],
      ["Жёлтые", "Торговля, монеты сейчас или VP/монеты за свои постройки."],
      ["Красные", "Военные щиты для конфликтов."],
      ["Зелёные", "Научные символы."],
      ["Фиолетовые", "Гильдии возраста III — очки за свои/соседские наборы карт."],
    ],
  },
  {
    id: "scoring",
    title: "Подсчёт и победа",
    key: "Сумма: военные + казна÷3 + чудо + синие + коммерция + гильдии + наука. Больше — победа; при равенстве — у кого больше монет.",
    points: [
      ["Военные", "Сумма жетонов конфликтов всех возрастов."],
      ["Казна", "Каждые 3 монеты = 1 очко (остаток не считается)."],
      ["Чудо", "VP, напечатанные на построенных этапах."],
      ["Синие", "VP с гражданских карт."],
      ["Коммерция", "VP с жёлтых карт (по условиям карты)."],
      ["Гильдии", "VP с фиолетовых по их тексту."],
      ["Наука", "По формуле символов (см. раздел «Наука»)."],
      ["Ничья", "Равный итог и равные монеты — ничья без победителя."],
    ],
  },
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

function fillRules(el, rows) {
  if (!el || el.dataset.filled) return;
  el.innerHTML = rows
    .map(([t, d]) => `<li><strong>${escapeHtml(t)}.</strong> ${escapeHtml(d)}</li>`)
    .join("");
  el.dataset.filled = "1";
}

function ensureFullRulesMounted() {
  const toc = $("rulesToc");
  const sections = $("rulesSections");
  if (!toc || !sections || sections.dataset.filled) return;

  toc.innerHTML = FULL_RULES.map(
    (s) =>
      `<button type="button" data-rules-jump="${s.id}">${escapeHtml(s.title)}</button>`
  ).join("");

  sections.innerHTML = FULL_RULES.map(
    (s) => `<section class="rules-section" id="rules-${s.id}">
      <h3>${escapeHtml(s.title)}</h3>
      <p class="key-points"><strong>Ключевое.</strong> ${escapeHtml(s.key)}</p>
      <ul>${s.points
        .map(
          ([t, d]) =>
            `<li><strong>${escapeHtml(t)}.</strong> ${escapeHtml(d)}</li>`
        )
        .join("")}</ul>
    </section>`
  ).join("");
  sections.dataset.filled = "1";

  toc.querySelectorAll("[data-rules-jump]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = $("rules-" + btn.getAttribute("data-rules-jump"));
      target?.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });
}

function openRulesModal() {
  ensureFullRulesMounted();
  const modal = $("rulesModal");
  if (!modal) return;
  modal.hidden = false;
  modal.setAttribute("aria-hidden", "false");
  document.body.style.overflow = "hidden";
  const body = $("rulesModalBody");
  if (body) body.scrollTop = 0;
  $("btnRulesClose")?.focus();
}

function closeRulesModal() {
  const modal = $("rulesModal");
  if (!modal) return;
  modal.hidden = true;
  modal.setAttribute("aria-hidden", "true");
  document.body.style.overflow = "";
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
  }, 1700);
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
        ? "Собери 3–7 игроков и жми «Начать игру»."
        : "Нажми «Готов» и жди хоста.",
      "wait"
    );
    return;
  }

  if (s.phase === "game_over") {
    if (s.is_tie) {
      setCoach("Ничья", "Одинаковый итог и монеты — победителя нет.", "info");
      return;
    }
    const winner = s.players.find((p) => p.user_id === s.winner_id);
    const youWin = winner && winner.user_id === s.you?.user_id;
    setCoach(
      "Финал",
      youWin
        ? "Ты набрал больше всех победных очков. Можно в меню."
        : `Победитель — ${winner?.name || "игрок"}.`,
      "info"
    );
    return;
  }

  if (a.must_hali) {
    setCoach(
      "Галикарнас",
      "Выбери карту из сброса — построишь бесплатно.",
      "alert"
    );
    return;
  }

  if (a.waiting_hali) {
    const name = s.players.find((p) => p.user_id === s.hali_player_id)?.name || "Игрок";
    setCoach("Жди", `${name} берёт карту из сброса (Галикарнас).`, "wait");
    return;
  }

  if (s.phase === "drafting") {
    if (you?.choice) {
      setCoach(
        "Можно сменить",
        `Выбрано: ${actionRu(you.choice.action)}. Можно выбрать другую карту, пока не все сходили.`,
        "turn"
      );
    } else {
      setCoach(
        "Твой ход",
        "Выбери карту → Построить / Чудо / Сброс. Смотри ресурсы соседей и цепочки.",
        "turn"
      );
    }
    return;
  }

  setCoach("Жди", "Синхронизация стола…", "wait");
}

function actionRu(a) {
  return { build: "постройка", wonder: "чудо", discard: "сброс" }[a] || a;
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
    if (ev.type === "game_start") {
      showToast("Чудеса розданы!");
    } else if (ev.type === "age_start") {
      showToast(`Возраст ${AGE_RU[ev.age] || ev.age}`);
    } else if (ev.type === "reveal") {
      showToast("Вскрытие ходов!");
      (ev.plays || []).forEach((p) => {
        const seat = document.querySelector(`.seat[data-uid="${p.player_id}"]`);
        seat?.classList.add("flash-play");
        setTimeout(() => seat?.classList.remove("flash-play"), 700);
      });
    } else if (ev.type === "pass") {
      showToast(ev.direction === "left" ? "Руки ← влево" : "Руки → вправо");
    } else if (ev.type === "military") {
      showToast(`Война возраста ${AGE_RU[ev.age]} (±${ev.victory_points})`, "danger");
      document.querySelectorAll(".seat").forEach((el) => {
        el.classList.add("score-flash");
        setTimeout(() => el.classList.remove("score-flash"), 600);
      });
    } else if (ev.type === "hali_prompt") {
      showToast("Галикарнас: сброс", "danger");
      $("actionPanel")?.classList.add("alert-pulse");
      setTimeout(() => $("actionPanel")?.classList.remove("alert-pulse"), 900);
    } else if (ev.type === "hali_build") {
      showToast("Постройка из сброса", "ok");
    } else if (ev.type === "game_over") {
      if (ev.is_tie) showToast("Ничья");
      else {
        const w = next.players.find((p) => p.user_id === ev.winner_id);
        showToast(w ? `Победа: ${w.name}` : "Финал");
      }
    }
  }

  if (prev?.you && next.you && prev.you.coins !== next.you.coins) {
    const d = next.you.coins - prev.you.coins;
    if (d !== 0) showToast(`${d > 0 ? "+" : ""}${d}💰`, d > 0 ? "ok" : "danger");
  }
}

function costText(card) {
  const parts = [];
  if (card.coins_cost) parts.push(`${card.coins_cost}💰`);
  const cost = card.cost || {};
  Object.entries(cost).forEach(([r, n]) => {
    parts.push(`${RES_RU[r] || r}${n > 1 ? n : ""}`);
  });
  return parts.join(" ") || "бесплатно";
}

function effectText(card) {
  const bits = [];
  if (card.vp) bits.push(`+${card.vp}☆`);
  if (card.military) bits.push(`⚔️${card.military}`);
  if (card.science) bits.push(`🔬${card.science}`);
  if (card.coins) bits.push(`+${card.coins}💰`);
  const prod = card.produces || {};
  Object.entries(prod).forEach(([r, n]) => bits.push(`${RES_RU[r] || r}${n > 1 ? n : ""}`));
  if (card.produces_or?.length) {
    bits.push(card.produces_or.map((r) => RES_RU[r] || r).join("/"));
  }
  if (card.effect) bits.push(card.effect.replace(/_/g, " "));
  return bits.join(" · ") || "—";
}

function applyState(s) {
  const prev = state.prev;
  state.game = s;
  state.code = s.code;
  if (s.you?.user_id) state.userId = s.you.user_id;
  if (s.you?.ready != null) state.ready = s.you.ready;
  if (s.you?.choice?.card_id) state.selectedCard = s.you.choice.card_id;
  // Drop selection only when the hand itself changed (pass / new age), not on every WS sync
  const handIds = (s.you?.hand || []).map((c) => c.id).join(",");
  if (state._handKey && state._handKey !== handIds) {
    if (!s.you?.choice) state.selectedCard = null;
  }
  state._handKey = handIds;
  if (s.phase !== "drafting" && s.phase !== "hali_discard") {
    state.selectedCard = null;
  }

  $("roomChip").hidden = false;
  $("roomCode").textContent = s.code;
  $("phaseLabel").textContent = PHASE_RU[s.phase] || s.phase;

  if (s.phase === "lobby") {
    showScreen("lobby");
    renderLobby(s);
    coachFromState(s);
  } else if (s.phase === "game_over") {
    showScreen("over");
    renderOver(s);
    coachFromState(s);
    requestAnimationFrame(() => runMotions(prev, s));
  } else {
    showScreen("game");
    renderGame(s);
    coachFromState(s);
    requestAnimationFrame(() => runMotions(prev, s));
  }

  state.prev = JSON.parse(JSON.stringify(s));
}

function renderLobby(s) {
  const ul = $("lobbyPlayers");
  ul.innerHTML = "";
  s.players.forEach((p) => {
    const li = document.createElement("li");
    const tags = [];
    if (p.is_host) tags.push("хост");
    if (p.ready) tags.push("готов");
    if (p.is_you) tags.push("ты");
    li.innerHTML = `<span>${escapeHtml(p.name)}</span><span class="tag">${tags.join(" · ")}</span>`;
    ul.appendChild(li);
  });
  $("btnReady").textContent = s.you?.ready ? "Не готов" : "Готов";
  const canStart = s.you?.is_host && s.player_count >= (s.min_players || 3);
  $("btnStart").hidden = !s.you?.is_host;
  $("btnStart").disabled = !canStart;
}

function renderGame(s) {
  $("ageLabel").textContent = `Возраст ${AGE_RU[s.age] || s.age}`;
  $("roundLabel").textContent = `драфт ${s.draft_round}/${s.draft_rounds}`;
  $("chosenLabel").textContent = `${s.chosen_count}/${s.player_count} выбрали`;
  $("passHint").textContent =
    s.pass_direction === "left" ? "передача ← влево" : "передача → вправо";

  const table = $("tableBoard");
  table.innerHTML = "";
  s.players.forEach((p) => {
    const div = document.createElement("div");
    div.className = "seat" + (p.is_you ? " you" : "") + (p.chosen ? " chosen-ready" : "");
    div.dataset.uid = p.user_id;
    const side = p.is_left ? "← сосед" : p.is_right ? "сосед →" : "";
    div.innerHTML = `
      <div class="seat-top">
        <span class="seat-name">${escapeHtml(p.name)}${p.is_you ? " (ты)" : ""}</span>
        <span class="seat-wonder">${escapeHtml(p.wonder?.name || "—")} ${side}</span>
      </div>
      <div class="seat-stats">
        <span>💰 ${p.coins ?? "—"}</span>
        <span>⚔️ ${p.military ?? 0}</span>
        <span>🏛️ ${p.stages_built}/${p.wonder?.stages_total || 3}</span>
        <span>🃏 ${p.building_count}</span>
        <span>${p.chosen ? "✓ ход" : "…"}</span>
      </div>`;
    table.appendChild(div);
  });

  const you = s.you;
  $("youWonder").textContent = you?.wonder
    ? `${you.wonder.name} (${RES_RU[you.wonder.resource] || you.wonder.resource})`
    : "Чудо";
  $("youCoins").textContent = `💰 ${you?.coins ?? 0}`;
  $("youMilitary").textContent = `⚔️ ${you?.military ?? 0}`;
  $("youStages").textContent = `🏛️ ${you?.wonder?.stages_built ?? 0}/${you?.wonder?.stages_total ?? 3}`;

  const strip = $("builtStrip");
  strip.innerHTML = "";
  (you?.built || []).forEach((c) => {
    const span = document.createElement("span");
    span.className = `mini-card color-${c.color}`;
    span.textContent = c.name;
    span.title = effectText(c);
    strip.appendChild(span);
  });

  const cardsEl = $("yourCards");
  cardsEl.innerHTML = "";
  const affordable = you?.affordable || {};
  (you?.hand || []).forEach((c) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `card color-${c.color}`;
    if (state.selectedCard === c.id) btn.classList.add("selected");
    if (you?.choice && you.choice.card_id !== c.id) btn.classList.add("dim");
    btn.innerHTML = `<div class="cname">${escapeHtml(c.name)}</div>
      <div class="cmeta">цена: ${escapeHtml(costText(c))}</div>
      <div class="cmeta">${escapeHtml(effectText(c))}</div>`;
    btn.addEventListener("click", () => {
      state.selectedCard = c.id;
      renderGame(state.game);
    });
    cardsEl.appendChild(btn);
    void affordable;
  });

  renderActions(s);
  const log = $("gameLog");
  log.innerHTML = (s.log || []).map((l) => `<div>${escapeHtml(l)}</div>`).join("");
  fillRules($("gameRules"), GAME_HELP);
}

function renderActions(s) {
  const panel = $("actionPanel");
  panel.innerHTML = "";
  const a = s.actions || {};
  const you = s.you;

  if (a.must_hali) {
    const title = document.createElement("div");
    title.className = "hint";
    title.textContent = "Сброс — выбери карту для бесплатной постройки:";
    panel.appendChild(title);
    const wrap = document.createElement("div");
    wrap.className = "cards";
    (s.discard || []).forEach((c) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = `card color-${c.color}`;
      btn.innerHTML = `<div class="cname">${escapeHtml(c.name)}</div>
        <div class="cmeta">${escapeHtml(effectText(c))}</div>`;
      btn.addEventListener("click", () => doHali(c.id));
      wrap.appendChild(btn);
    });
    panel.appendChild(wrap);
    return;
  }

  if (a.waiting_hali) {
    const p = document.createElement("p");
    p.className = "hint";
    p.textContent = "Ждём выбор из сброса…";
    panel.appendChild(p);
    return;
  }

  if (!(a.can_play || a.can_change)) {
    const p = document.createElement("p");
    p.className = "hint";
    p.textContent = `Ждём остальных (${s.chosen_count}/${s.player_count})…`;
    panel.appendChild(p);
    return;
  }

  const cardId = state.selectedCard;
  const aff = (you?.affordable && cardId && you.affordable[cardId]) || {};
  const row = document.createElement("div");
  row.className = "action-row";

  const mk = (label, action, enabled, free = false) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "btn" + (action === "discard" ? " danger" : action === "build" ? " primary" : "");
    if (action === "discard") b.classList.add("wide");
    b.textContent = label;
    b.disabled = !cardId || !enabled;
    b.addEventListener("click", () => doPlay(cardId, action, free));
    row.appendChild(b);
  };

  mk("Построить", "build", !!aff.build);
  mk("Чудо", "wonder", !!aff.wonder);
  if (you?.free_build_available) {
    mk("Бесплатно (Олимпия)", "build", !!aff.free, true);
  }
  mk("Сброс +3💰", "discard", true);
  panel.appendChild(row);

  if (!cardId) {
    const hint = document.createElement("p");
    hint.className = "hint";
    hint.textContent = "Сначала выбери карту в руке.";
    panel.appendChild(hint);
  } else if (you?.choice) {
    const hint = document.createElement("p");
    hint.className = "hint";
    hint.textContent = `Сейчас выбрано: ${actionRu(you.choice.action)}. Можно изменить.`;
    panel.appendChild(hint);
  }
}

function renderOver(s) {
  const winner = s.players.find((p) => p.user_id === s.winner_id);
  const youWin = winner && winner.user_id === s.you?.user_id;
  const tied = new Set(s.tied_ids || []);
  if (s.is_tie) {
    $("winnerTitle").textContent = "Ничья";
    $("victoryHint").textContent = "Одинаковый итог и запас монет.";
  } else {
    $("winnerTitle").textContent = winner ? `Победитель: ${winner.name}` : "Игра окончена";
    $("victoryHint").textContent = youWin
      ? "Три возраста позади — стол твой."
      : "Можно начать новую комнату из меню.";
  }
  const ul = $("finalScores");
  ul.innerHTML = "";
  const scores = s.scores || {};
  [...s.players]
    .sort((a, b) => (scores[b.user_id]?.total || 0) - (scores[a.user_id]?.total || 0))
    .forEach((p) => {
      const sc = scores[p.user_id] || {};
      const li = document.createElement("li");
      if ((!s.is_tie && p.user_id === s.winner_id) || (s.is_tie && tied.has(p.user_id))) {
        li.className = "winner";
      }
      const br = [
        `⚔ ${sc.military ?? 0}`,
        `💰 ${sc.treasury ?? 0}`,
        `🏛 ${sc.wonder ?? 0}`,
        `🔵 ${sc.civilian ?? 0}`,
        `🟡 ${sc.commercial ?? 0}`,
        `🟣 ${sc.guilds ?? 0}`,
        `🔬 ${sc.science ?? 0}`,
      ].join(" · ");
      li.innerHTML = `<div class="row"><span>${escapeHtml(p.name)}</span><span>${
        sc.total ?? 0
      } очк.</span></div><div class="break">${escapeHtml(br)}</div>`;
      ul.appendChild(li);
    });
}

async function doPlay(cardId, action, free = false) {
  try {
    const data = await api("/api/game/play", authPayload({
      code: state.code,
      card_id: cardId,
      action,
      free,
    }));
    applyState(data);
  } catch (e) {
    showToast(e.message || String(e), "danger");
  }
}

async function doHali(cardId) {
  try {
    const data = await api("/api/game/hali", authPayload({
      code: state.code,
      card_id: cardId,
    }));
    applyState(data);
  } catch (e) {
    showToast(e.message || String(e), "danger");
  }
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function boot() {
  fillRules($("homeRules"), RULES_HTML);
  if (isDev()) {
    $("devBox").hidden = false;
    if (!$("devName").value) $("devName").value = state.name || "Alice";
    if (!$("devUserId").value && state.userId) $("devUserId").value = String(state.userId);
  }

  const params = new URLSearchParams(location.search);
  const roomParam = params.get("room") || tg?.initDataUnsafe?.start_param;
  if (roomParam) $("joinCode").value = String(roomParam).toUpperCase();

  $("btnCreate").addEventListener("click", async () => {
    $("homeError").textContent = "";
    try {
      const data = await api("/api/room/create", authPayload());
      connectWs(data.code, state.userId);
      applyState(data);
    } catch (e) {
      $("homeError").textContent = e.message || String(e);
    }
  });

  $("btnJoin").addEventListener("click", async () => {
    $("homeError").textContent = "";
    const code = $("joinCode").value.trim().toUpperCase();
    if (!code) {
      $("homeError").textContent = "Введи код комнаты";
      return;
    }
    try {
      const data = await api("/api/room/join", authPayload({ code }));
      connectWs(data.code, state.userId);
      applyState(data);
    } catch (e) {
      $("homeError").textContent = e.message || String(e);
    }
  });

  $("btnReady").addEventListener("click", async () => {
    try {
      const data = await api(
        "/api/room/ready",
        authPayload({ code: state.code, ready: !state.ready })
      );
      applyState(data);
    } catch (e) {
      showToast(e.message || String(e), "danger");
    }
  });

  $("btnStart").addEventListener("click", async () => {
    try {
      const data = await api("/api/room/start", authPayload({ code: state.code }));
      applyState(data);
    } catch (e) {
      showToast(e.message || String(e), "danger");
    }
  });

  $("btnHome").addEventListener("click", () => {
    state.code = null;
    state.game = null;
    state.prev = null;
    state.selectedCard = null;
    if (state.ws) {
      try {
        state.ws.close();
      } catch (_) {}
      state.ws = null;
    }
    $("roomChip").hidden = true;
    $("phaseLabel").textContent = "лобби";
    setCoach("", "");
    showScreen("home");
  });

  $("copyCode").addEventListener("click", async () => {
    const code = $("roomCode").textContent;
    try {
      await navigator.clipboard.writeText(code);
      showToast("Код скопирован", "ok");
    } catch (_) {
      showToast(code);
    }
  });

  $("btnRules")?.addEventListener("click", openRulesModal);
  $("btnRulesClose")?.addEventListener("click", closeRulesModal);
  $("rulesBackdrop")?.addEventListener("click", closeRulesModal);
  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape" && $("rulesModal") && !$("rulesModal").hidden) {
      closeRulesModal();
    }
  });
  ensureFullRulesMounted();
}

boot();
