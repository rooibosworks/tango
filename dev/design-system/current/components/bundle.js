/* @ds-bundle: {"format":4,"namespace":"Tango","components":[{"name":"Button"},{"name":"Chip"},{"name":"Icon"},{"name":"DeckCard"},{"name":"DeckStack"},{"name":"DeckMenu"},{"name":"Flashcard"},{"name":"AnswerBar"},{"name":"LevelPicker"},{"name":"ProgressBar"},{"name":"StatTile"},{"name":"HintPanel"},{"name":"TabBar"}]} */
(function () {
  var React = window.React, h = React.createElement;
  function cx() { return Array.prototype.filter.call(arguments, Boolean).join(" "); }

  var PATHS = {
    "arrow-right": ["M5 12h14", "M13 6l6 6-6 6"],
    "book": ["M4 5.5A1.5 1.5 0 0 1 5.5 4H11v16H5.5A1.5 1.5 0 0 1 4 18.5z", "M20 5.5A1.5 1.5 0 0 0 18.5 4H13v16h5.5a1.5 1.5 0 0 0 1.5-1.5z"],
    "search": ["M15.6 15.6L20 20", "M11 4.5a6.5 6.5 0 1 1 0 13a6.5 6.5 0 1 1 0-13z"],
    "plus": ["M12 5v14", "M5 12h14"],
    "speaker": ["M4 10v4h4l5 4V6L8 10z", "M16.5 9a4 4 0 0 1 0 6", "M19 6.5a7.5 7.5 0 0 1 0 11"],
    "home": ["M4 11l8-6.5 8 6.5V19a1 1 0 0 1-1 1h-4v-5h-6v5H5a1 1 0 0 1-1-1z"],
    "bulb": ["M9 17h6", "M10 20h4", "M12 3.5a5.5 5.5 0 0 0-3.2 10c.5.4.7.9.7 1.5h5c0-.6.2-1.1.7-1.5A5.5 5.5 0 0 0 12 3.5z"],
    "repeat": ["M4 9a6 6 0 0 1 10.5-3.5L17 8", "M17 4v4h-4", "M20 15a6 6 0 0 1-10.5 3.5L7 16", "M7 20v-4h4"],
    "bookmark": ["M6 6.5A1.5 1.5 0 0 1 7.5 5h9A1.5 1.5 0 0 1 18 6.5V20l-6-3.5L6 20z"],
    "chart": ["M4 20V10M10 20V4M16 20v-7M22 20H2"],
    "chevron-down": ["M5 9l7 7 7-7"],
    "arrow-left": ["M19 12H5", "M11 6l-6 6 6 6"]
  };

  function Icon(p) {
    var d = PATHS[p.name] || [];
    return h("svg", { className: cx("tg-icon", p.className), viewBox: "0 0 24 24", fill: "none", stroke: "currentColor", strokeWidth: 1.75, strokeLinecap: "round", strokeLinejoin: "round", "aria-hidden": p.label ? undefined : true, "aria-label": p.label, role: p.label ? "img" : undefined, style: p.size ? { width: p.size, height: p.size } : undefined },
      d.map(function (x, i) { return h("path", { key: i, d: x }); }));
  }

  function Button(p) {
    var variant = p.variant || "secondary", size = p.size || "md";
    var rest = Object.assign({}, p); ["variant", "size", "icon", "iconRight", "block", "className", "children"].forEach(function (k) { delete rest[k]; });
    return h("button", Object.assign({ type: "button" }, rest, {
      className: cx("tg-btn", "tg-btn-" + variant, size === "sm" && "tg-btn-sm", !p.children && p.icon && "tg-btn-icon", p.block && "tg-btn-block", p.className)
    }), p.icon && h(Icon, { name: p.icon }), p.children, p.iconRight && h(Icon, { name: p.iconRight }));
  }

  function Chip(p) {
    return h("span", { className: cx("tg-chip", p.tone && "tg-chip-" + p.tone, p.className) }, p.children);
  }

  function DeckCard(p) {
    var color = p.color || "sakura";
    return h("button", { type: "button", className: cx("tg-deck", "tg-deck-" + color, p.className), onClick: p.onOpen, "aria-label": p.title + "を開く", style: p.style },
      h("div", { className: "tg-deck-head" },
        h("h3", { className: "tg-deck-title" }, p.title),
        p.percent != null && h("span", { className: "tg-deck-pct" }, p.percent + "%")),
      h("div", { className: "tg-deck-foot" },
        p.level && h(Chip, null, p.level),
        p.count != null && h(Chip, null, p.count + "語"),
        h("span", { className: "tg-deck-arrow", "aria-hidden": true }, h(Icon, { name: "arrow-right" }))));
  }

  function DeckStack(p) {
    var decks = p.decks || [];
    return h("div", { className: "tg-deck-stack" }, decks.map(function (d, i) {
      return h(DeckCard, Object.assign({ key: d.id || i }, d, { onOpen: function () { p.onOpen && p.onOpen(d); }, style: { zIndex: i } }));
    }));
  }

  var MENU_DOT = { sakura: "var(--sakura)", peach: "var(--deck-peach)", sand: "var(--deck-sand)", cocoa: "var(--deck-cocoa)" };
  function DeckMenu(p) {
    return h("div", { className: "tg-menu", role: "menu", "aria-label": "語彙デッキを選択" }, (p.decks || []).map(function (d) {
      var active = d.id === p.activeId;
      return h("button", { key: d.id, type: "button", role: "menuitemradio", "aria-checked": active, className: cx("tg-menu-item", active && "is-active"), onClick: function () { p.onSelect && p.onSelect(d); } },
        h("span", { className: "tg-menu-dot", style: { background: MENU_DOT[d.color] || MENU_DOT.sakura } }),
        d.title,
        active && h("span", { className: "tg-menu-check" }, "学習中"));
    }));
  }

  function Flashcard(p) {
    var revealed = !!p.revealed, word = p.word || "";
    var ex = p.example;
    function mark(s) {
      if (!s || !word || s.indexOf(word) < 0) return s;
      var parts = s.split(word), out = [];
      parts.forEach(function (x, i) { out.push(x); if (i < parts.length - 1) out.push(h("span", { key: i, className: "tg-mark" }, word)); });
      return out;
    }
    return h("div", { className: "tg-card-wrap" },
      p.stacked !== false && h("div", { className: "tg-card-layer", "aria-hidden": true }),
      p.stacked !== false && h("div", { className: "tg-card-layer", "aria-hidden": true }),
      h("div", { className: "tg-card", role: "button", tabIndex: 0, "aria-pressed": revealed, onClick: p.onFlip, onKeyDown: function (e) { if ((e.key === "Enter" || e.key === " ") && p.onFlip) { e.preventDefault(); p.onFlip(); } } },
        p.onSpeak && h("span", { className: "tg-card-speak" }, h(Button, { variant: "ghost", size: "sm", icon: "speaker", "aria-label": "発音を聞く", onClick: function (e) { e.stopPropagation(); p.onSpeak(); } })),
        !revealed && h("div", { className: "tg-card-prompt" }, p.prompt || "この単語の意味は？"),
        h("div", { className: cx("tg-card-word", word.length > 4 && "is-long"), lang: "ja" }, word),
        revealed && p.reading && h("div", { className: "tg-card-reading", lang: "ja" }, p.reading),
        revealed && p.meaning && h("div", { className: "tg-card-meaning" }, p.meaning),
        revealed && ex && h("div", { className: "tg-card-example" },
          h("p", { className: "jp", lang: "ja" }, mark(ex.ja)),
          ex.en && h("p", { className: "en" }, ex.en))));
  }

  function AnswerBar(p) {
    return h("div", null,
      h("div", { className: "tg-answers" },
        h("button", { type: "button", className: "tg-answer tg-answer-missed", onClick: p.onMissed, disabled: p.disabled }, h(Icon, { name: "arrow-left" }), "もう一回"),
        h("button", { type: "button", className: "tg-answer tg-answer-remembered", onClick: p.onRemembered, disabled: p.disabled }, "覚えた", h(Icon, { name: "arrow-right" }))),
      p.hint !== false && h("p", { className: "tg-answers-hint" }, p.hint || "カードをタップで意味を表示 · ← → キーやスワイプでも回答できます"));
  }

  var LEVELS = [{ size: 10, name: "ライト" }, { size: 20, name: "スタンダード", recommended: true }, { size: 40, name: "集中" }, { size: 80, name: "チャレンジ" }];
  function LevelPicker(p) {
    var levels = p.levels || LEVELS;
    return h("div", { className: "tg-levels", role: "radiogroup", "aria-label": "学習レベル" }, levels.map(function (l) {
      var sel = p.value === l.size;
      return h("button", { key: l.size, type: "button", role: "radio", "aria-checked": sel, className: cx("tg-level", l.recommended && "is-recommended", sel && "is-selected"), onClick: function () { p.onChange && p.onChange(l.size); } },
        l.recommended && h("span", { className: "tg-level-badge" }, "おすすめ"),
        h("strong", null, l.size + "語"),
        h("span", null, l.name));
    }));
  }

  function ProgressBar(p) {
    var total = p.total || 0, done = p.done || 0, pct = total ? Math.round(done / total * 100) : 0;
    return h("div", null,
      h("div", { className: "tg-progress-labels" }, h("span", null, "ラウンド " + (p.round || 1)), h("span", null, done + " / " + total)),
      h("div", { className: "tg-progress-track", role: "progressbar", "aria-label": "学習の進捗", "aria-valuemin": 0, "aria-valuemax": 100, "aria-valuenow": pct },
        h("div", { className: "tg-progress-bar", style: { width: pct + "%" } })));
  }

  function StatTile(p) {
    return h("div", { className: cx("tg-stat", p.hero && "is-hero") },
      h("div", { className: "tg-stat-value" }, p.value),
      h("div", { className: "tg-stat-label" }, p.label));
  }

  function HintPanel(p) {
    return h("section", { className: "tg-hint", "aria-live": "polite" },
      h("h4", { className: "tg-hint-head" }, h(Icon, { name: "bulb" }), p.title || "例文ヒント"),
      p.status && h("p", { className: "tg-hint-status", role: "status" }, p.status),
      p.children && h("div", { className: "tg-hint-body" }, p.children),
      p.actions && h("div", { className: "tg-hint-actions" }, p.actions));
  }

  var TABS = [{ id: "stats", label: "記録", icon: "chart" }, { id: "news", label: "ニュース", icon: "book" }, { id: "home", label: "ホーム", icon: "home" }, { id: "search", label: "検索", icon: "search" }, { id: "add", label: "追加", icon: "plus" }];
  function TabBar(p) {
    var tabs = p.tabs || TABS, active = p.active || "home";
    return h("nav", { className: "tg-tabbar", "aria-label": "メインメニュー" }, tabs.map(function (t) {
      var on = t.id === active;
      return h("button", { key: t.id, type: "button", className: cx("tg-tab", on && "is-active"), "aria-current": on ? "page" : undefined, onClick: function () { p.onChange && p.onChange(t.id); } },
        h(Icon, { name: t.icon }), t.label);
    }));
  }

  window.Tango = Object.assign(window.Tango || {}, { Button: Button, Chip: Chip, Icon: Icon, DeckCard: DeckCard, DeckStack: DeckStack, DeckMenu: DeckMenu, Flashcard: Flashcard, AnswerBar: AnswerBar, LevelPicker: LevelPicker, ProgressBar: ProgressBar, StatTile: StatTile, HintPanel: HintPanel, TabBar: TabBar });
})();
