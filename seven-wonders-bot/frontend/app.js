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
  ["Лобби", "От 3 до 7 игроков. Хост стартует — каждому случайное чудо и 3 монеты."],
  ["Драфт", "По 7 карт. Все сразу выбирают карту и действие, потом руки передают соседу."],
  ["Действия", "Построить (иногда бесплатно по цепочке), этап чуда или продать за 3 монеты."],
  ["Ресурсы", "Свои + чудо; недостающее — только у соседей слева/справа, обычно по 2 монеты."],
  ["Война", "Конец возраста: жетоны +1 / +3 / +5 победителю, проигравшему всегда −1."],
  ["Победа", "Сумма: война + монеты÷3 + чудо + синие + жёлтые очки + гильдии + наука (n²)."],
];

const GAME_HELP = [
  ["Построить", "Платишь стоимость (или бесплатно по цепочке / Олимпии)."],
  ["Чудо", "Тратишь карту как «строительный материал» и платишь этап чуда."],
  ["Сброс", "+3 монеты. Карта уходит в общий сброс."],
  ["Передача", "Возраст I и III — влево; II — вправо."],
  ["Галикарнас", "После этапа чуда можно бесплатно взять карту из сброса."],
];

/** Full rules for the Rules modal — sections + key points (plain language). */
const FULL_RULES = [
  {
    id: "overview",
    title: "Цель и старт",
    key: "Играют от 3 до 7 человек. За три возраста набери больше всех победных очков. У каждого своё чудо света и 3 монеты в начале.",
    points: [
      ["Цель", "После третьего возраста складываются все очки. У кого сумма больше — тот победил."],
      ["Сколько человек", "Можно играть втроём, вчетвером, впятером, вшестером или всемером. Меньше трёх — нельзя."],
      ["Что меняется с числом игроков", "Чем больше людей за столом, тем больше копий одних и тех же карт кладут в колоду. На 3–4 игроков набор короче; на 5, 6 и 7 добавляются дополнительные карты (это уже заложено в раздаче)."],
      ["Лобби", "Один создаёт комнату (хост), остальные входят по коду. Хост жмёт «Начать», когда все готовы."],
      ["Старт партии", "Каждому случайно достаётся одно из семи чудес света и по 3 монеты. Карты в руке видишь только ты."],
      ["Соседи", "Слева и справа от тебя за кругом стола — твои соседи. С ними торгуешь ресурсами и с ними же воюешь в конце возраста."],
    ],
  },
  {
    id: "draft",
    title: "Драфт (выбор карт)",
    key: "Все ходят сразу: каждый выбирает одну карту из своей руки и что с ней сделать. Потом руки передают соседу.",
    points: [
      ["Раздача", "В начале возраста у каждого по 7 карт этого возраста."],
      ["Одновременно", "Не нужно ждать очереди. Пока не все подтвердили ход, свой выбор можно поменять."],
      ["Куда уходит рука", "В возрастах I и III руки передают влево. В возрасте II — вправо. На экране это подписано."],
      ["Шесть выборов", "Так повторяют 6 раз. Седьмую (последнюю) карту в руке просто выбрасывают в сброс — от неё ничего не получаешь."],
    ],
  },
  {
    id: "ages",
    title: "Три возраста и конец возраста",
    key: "Партия = возраст I → война → возраст II → война → возраст III → война → финальный подсчёт.",
    points: [
      ["Возраст I", "Дешёвые ресурсы, простые постройки, торговые посты, первые научные символы, по 1 щиту на военных картах."],
      ["Возраст II", "Более сильные ресурсы (часто по 2 штуки), стены и другие карты с 2 щитами, постройки, которые бесплатно продолжают карты из I возраста."],
      ["Возраст III", "Дорогие здания с большими очками, сильная армия (часто 3 щита), наука и фиолетовые гильдии."],
      ["Конец возраста — по шагам", "1) Все сделали 6 выборов. 2) Последние карты рук уходят в сброс. 3) Считается война с соседями (жетоны −1 / +1 / +3 / +5). 4) Если это был не III возраст — раздают новые 7 карт следующего возраста."],
      ["После возраста III", "Война в последний раз, затем полный подсчёт очков и объявление победителя."],
    ],
  },
  {
    id: "actions",
    title: "Три действия с картой",
    key: "Выбрал карту — выбери одно: построить её, потратить на этап чуда или продать за 3 монеты.",
    points: [
      ["Построить", "Карта ложится на твой стол. Обычно нужно заплатить ресурсы и/или монеты, написанные на карте. Эффект карты начинает работать сразу (ресурсы, щиты, очки, монеты и т.д.)."],
      ["Бесплатная цепочка", "На многих картах есть «продолжение» от более ранней постройки. Если у тебя уже есть нужная предыдущая карта, новую можно построить бесплатно — ресурсы и монеты за неё не платишь. Кнопка «Построить» в этом случае доступна без оплаты."],
      ["Этап чуда", "Карту не кладёшь на стол: она уходит «под чудо» как строительный материал и больше не нужна. Вместо этого платишь стоимость текущего (следующего) этапа своего чуда. Этап даёт очки, щиты, монеты или особый эффект — смотри доску чуда."],
      ["Продать за 3", "Сброс карты = сразу +3 монеты. Карта уходит в общий сброс (её могут потом взять через Галикарнас)."],
      ["Одинаковые названия", "Нельзя построить вторую постройку с тем же названием, что уже стоит у тебя на столе."],
    ],
  },
  {
    id: "resources",
    title: "Ресурсы и покупка у соседей",
    key: "Сначала тратишь свои ресурсы (карты + ресурс чуда). Чего не хватает — покупаешь только у левого или правого соседа, обычно по 2 монеты за штуку. Монеты уходят этому соседу.",
    points: [
      ["Откуда ресурсы", "Коричневые карты — сырьё (дерево, камень, руда, глина). Серые — готовые товары (стекло, папирус, ткань). Плюс один постоянный ресурс твоего чуда света."],
      ["«Один из»", "Некоторые карты и этапы чуда дают выбор: один ресурс из двух или трёх вариантов. При оплате считается, что ты выбрал нужный."],
      ["Только соседи", "Купить ресурс можно лишь у того, кто сидит слева или справа. У игроков через одного и дальше покупать нельзя — их «банка» для тебя нет."],
      ["Что можно купить", "Только то, что сосед реально производит своими картами и чудом. Если у соседа нет нужного ресурса — купить негде."],
      ["Цена 2 монеты", "Базовая цена: 2 монеты за каждую купленную единицу ресурса. Деньги платишь ты, получает сосед."],
      ["Дешевле через жёлтые карты", "Восточный торговый пост — сырьё у правого соседа по 1 монете. Западный — сырьё у левого по 1. Рынок — готовые товары (стекло/папирус/ткань) у любого соседа по 1."],
      ["Свои ресурсы бесплатны", "То, что производишь сам, при строительстве не покупаешь — оно просто есть."],
    ],
  },
  {
    id: "military",
    title: "Война и жетоны",
    key: "В конце каждого возраста сравни число щитов с левым соседом и отдельно с правым. Победитель берёт жетон +1 (возраст I), +3 (II) или +5 (III). Проигравший всегда получает −1.",
    points: [
      ["Щиты", "Складываются щиты на красных картах и на построенных этапах чуда (у Родоса щиты как раз на этапах)."],
      ["Два боя", "Сравниваешься и слева, и справа. За круг стола каждая пара соседей считается один раз."],
      ["Жетоны победы", "Возраст I: победителю +1. Возраст II: +3. Возраст III: +5."],
      ["Жетон поражения", "У кого щитов меньше в этой паре — всегда −1, в любом возрасте."],
      ["Равная сила", "Если щитов поровну — никто ничего не получает за эту пару."],
      ["В финале", "Все жетоны (+1, +3, +5 и все −1) просто складываются в военные очки."],
    ],
  },
  {
    id: "science",
    title: "Наука",
    key: "Три вида символов на зелёных картах: компас, табличка, шестерня. Очки = «количество в квадрате» по каждому виду + 7 за каждый полный набор из трёх разных.",
    points: [
      ["Откуда символы", "Каждая зелёная карта даёт один символ. Считай, сколько у тебя компасов, сколько табличек, сколько шестерён."],
      ["Квадрат (n²)", "Возьми число символов одного вида и умножь само на себя. Пример: 3 компаса → 3×3 = 9 очков только за компасы. То же отдельно для табличек и шестерён."],
      ["Полный набор", "Если есть хотя бы по одному символу каждого вида, за каждый такой «тройной» набор ещё +7. Сколько полных наборов — столько раз по 7 (это минимум из трёх чисел)."],
      ["Пример", "2 компаса, 1 табличка, 1 шестерня: 2×2 + 1×1 + 1×1 = 6, плюс один полный набор +7 → всего 13."],
      ["Свободный символ", "Средний этап Вавилона и гильдия учёных дают «любой» символ. При подсчёте программа подставит его так, чтобы наука дала максимум очков."],
    ],
  },
  {
    id: "wonders",
    title: "Чудеса и этапы",
    key: "У каждого чуда обычно 3 этапа. Этапы строят по порядку действием «Чудо»: платишь стоимость этапа и отдаёшь одну карту из руки как материал.",
    points: [
      ["Порядок", "Сначала первый этап, потом второй, потом третий. Пропустить этап нельзя. Когда все три готовы — больше этапов строить нечего."],
      ["Оплата этапа", "Смотри ресурсы на текущем этапе доски чуда. Их платишь так же, как за карту (свои + покупка у соседей). Сама карта из руки эффекта не даёт — только «строительный мусор»."],
      ["Что даёт этап", "Победные очки, щиты, монеты, выбор ресурса или особое умение — написано на этапе."],
      ["Родос", "Этапы добавляют щиты к войне."],
      ["Александрия", "Этапы дают выбор ресурса (сырьё или готовые товары)."],
      ["Эфес", "Монеты и победные очки."],
      ["Вавилон", "Средний этап — свободный научный символ (см. «Наука»)."],
      ["Олимпия", "Средний этап: один раз за каждый возраст можно построить карту бесплатно (кнопка «Бесплатно (Олимпия)»)."],
      ["Галикарнас", "После нужного этапа можно сразу бесплатно взять одну карту из общего сброса и построить её."],
      ["Гиза", "Этапы дают только победные очки (много очков за каменные ступени)."],
    ],
  },
  {
    id: "guilds",
    title: "Гильдии (фиолетовые)",
    key: "Фиолетовые карты бывают только в возрасте III. Они дают очки в самом конце по своим правилам — часто за карты у тебя и у соседей.",
    points: [
      ["Когда появляются", "В колоду III возраста кладут несколько случайных гильдий (на 2 больше, чем игроков). Не все гильдии из набора попадут в игру."],
      ["Как играют", "Строятся как обычные карты (ресурсы / цепочка / Олимпия). Очки с них считаются только при финальном подсчёте."],
      ["За соседей", "Многие гильдии смотрят коричневые, серые, синие, красные, жёлтые или зелёные карты слева и справа и дают очки за каждую."],
      ["За себя", "Есть гильдии, которые считают твои собственные ресурсы/гильдии или этапы чуда у тебя и соседей."],
      ["Гильдия учёных", "Даёт свободный научный символ (как у Вавилона)."],
      ["Гильдия стратегов", "Очки за жетоны поражения (−1) у соседей."],
    ],
  },
  {
    id: "cards",
    title: "Цвета карт",
    key: "Цвет карты = её роль. Коричневые и серые кормят ресурсами; синие дают очки сразу; жёлтые — торговля и монеты; красные — щиты; зелёные — наука; фиолетовые — гильдии.",
    points: [
      ["Коричневые", "Сырьё: дерево, камень, руда, глина. Нужны, чтобы строить почти всё остальное."],
      ["Серые", "Готовые товары: стекло, папирус, ткань. Часто нужны на дорогих картах и этапах."],
      ["Синие", "Гражданские здания. Сразу дают победные очки (написаны на карте)."],
      ["Жёлтые", "Торговля (дешевле покупать у соседей), монеты сейчас или очки/монеты за твои постройки определённого цвета."],
      ["Красные", "Щиты для войны в конце возраста."],
      ["Зелёные", "Научные символы для формулы n² и наборов."],
      ["Фиолетовые", "Только возраст III — гильдии (см. отдельный раздел)."],
    ],
  },
  {
    id: "scoring",
    title: "Подсчёт и победа",
    key: "Сложи семь частей: война + монеты÷3 + чудо + синие + жёлтые очки + гильдии + наука. Больше сумма — победа. При равенстве смотрят, у кого больше монет осталось.",
    points: [
      ["Война", "Сумма всех жетонов: +1, +3, +5 и все −1."],
      ["Казна", "Каждые полные 3 монеты = 1 очко. Остаток 1–2 монеты в очки не идёт."],
      ["Чудо", "Победные очки с уже построенных этапов твоей доски."],
      ["Синие", "Очки, написанные на синих картах."],
      ["Жёлтые очки", "То, что жёлтые карты дают именно как победные очки (не путать с монетами, которые ты уже получил раньше)."],
      ["Гильдии", "По тексту каждой фиолетовой карты на столе."],
      ["Наука", "По формуле из раздела «Наука»."],
      ["Победитель", "Наибольшая сумма. Если суммы равны — побеждает тот, у кого больше монет. Если и монеты равны — ничья."],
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
  if (!toc || !sections) return;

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

  toc.querySelectorAll("[data-rules-jump]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const body = $("rulesModalBody");
      const target = $("rules-" + btn.getAttribute("data-rules-jump"));
      if (!body || !target) return;
      const top = target.offsetTop - (toc.offsetHeight || 0) - 8;
      body.scrollTo({ top: Math.max(0, top), behavior: "smooth" });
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
