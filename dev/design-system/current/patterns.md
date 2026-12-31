# Patterns

Parts of the live app (`tangoapp/static/tango.css` and the page templates) that are not bundle components. Same tokens and rules as everywhere else: no raw hex, nothing below 12px, each phone screen fits without scrolling.

## Apple's sizes

Since 2026-12-31, in `tangoapp/static/sizes.css` (loaded last). `cozy.css` says how Tango looks; `sizes.css` says how big things are, after Apple's Human Interface Guidelines. Where a component's own page here shows a bigger size, this section wins.

- **Heights:** top bar 44px (50px on a laptop and iPad), tab bar 50px, a row in a list 44px, a button 44px (small 34px), a choice switch 32px.
- **Text:** 17px main (page names, buttons, decks, words, inputs), 15px second, 13px small, 12px the smallest. Names in lists are 500, page names and main buttons 700.
- **Edges:** 1px, with a 2px ledge. Cards 20px round, sheets and the study card 26px.
- **Lists:** things you choose from are rows in one card, divided by a 1px `line`: decks, ways to study, 設定 on a phone. No boxes inside boxes: どう練習する？ has no card around it.
- **The word on a study card** is still the biggest thing: up to 64px, 56px once answered.

## Cozy look

Since 2026-12-27, in `tangoapp/static/cozy.css` (loaded after each page's own styles). Original, in a cozy village spirit; Tango's own colours only.

- **Puffy:** cards, sheets, buttons and the tab bar have a 1px soft edge (32% `sakura` in `line`) and a solid ledge of 1–2px below in the same colour. A pressed button sinks 2px into it. The main button is `brand-fill` with a darker ledge.
- **Background:** a soft glow: `sakura-soft` at the top of every page, fading into `bg` by about 60% of the screen. Pieces that sit straight on it are `surface`, not `sakura-soft`, or they disappear (the goal ring's track, the deck page's filters). It replaced faint dots on 2026-12-31. (Hills at the bottom were tried on 2026-12-27 and removed the same day: the owner didn't want them.)
- **Stitches:** a 1px dashed line in each deck's colour square and inside the study card.
- **Name tag:** この単語、覚えてる？ is a `brand-fill` pill, tilted 2°, stuck on the bubble's top left corner.
- **Round lettering** everywhere (M PLUS Rounded 1c).

## The bar at the top

Every page starts with a solid bar in `brand-fill` with `on-brand-fill` text: 44px high, edge to edge, sticky, with a dashed `--stitch` line 3px above its lower edge. **Home** never shows the app's name; it shows the streak (a 26px pill), 今日 *n* 枚 for all decks in the middle (number 17px), and on a phone ⚙ at the right. With nothing left: 今日の分は完了. **Other pages** show their name (17px, 700), in the middle on a phone; pages one step deeper (設定, マスコット, a deck) have a 44px back arrow. The strip behind the clock takes the same colour (`theme-color`). Lessons have no bar, and the strip is `bg`; on a phone the same goes for どう練習する？ and the results. A laptop and an iPad have the same bar, 50px high, with its words above the page's column. Design phones for a page of 393×793.

## Laptop and iPad (wider than 720px)

The phone's bar and menu, placed for a wide screen, so Tango is one app everywhere.

- **Menu:** the tab bar becomes a column at the left, under the bar, that always stays: `surface` with a 1px `--edge` line. ホーム comes first and 設定 sits at the bottom. 96px wide with the name under the icon; from 1100px wide 208px with the name beside it. The page you are on is `sakura-soft`. No "← back" links to Home.
- **Pages:** every page has the same column, at most 880px wide, in the middle of the whole screen: the right side keeps as much room free as the menu takes at the left. The words in the top bar follow it. From 1100px, 記録 and 設定 put their cards in two columns.
- **Home:** the same list of decks as on a phone, as wide as the page.
- **Lesson:** the bar and the menu step aside; the card is half the screen high (at most 520px).

## Start today's cards

Home's one main button, under the mascot: はじめる › (no number: the bar at the top already says 今日 33枚), full width, 44px. It mixes today's cards from every deck, reviews first, at most 40 in a lesson, in the mode last used for 今日の分. It is gone when nothing is left today. Starting from a deck still works.

## The number on the icon and the daily reminder

The app's icon shows today's number, the same as in the bar. 設定 has 毎日のお知らせ: オフ, 8時, 12時, 20時, for this device only. Permission is asked when a time is picked, never before. The message is the mascot's: 今日の単語が待ってるよ, with today's number. It stays quiet on days you have already studied.

## Waiting for the AI

The mascot waits with you (`ai-wait.js`): 92px, swaying 5°, with a `sakura-soft` bubble (うーん… → ふむふむ → なるほど… → もうすこし, a new one every 3.2 s), the seconds, and the AI's own thoughts in two 12px lines. States: 考えています, 答えを書いています, できました！ (cheer and hop, 1.4 s, only then the answer), できませんでした (the reason and a tip in `sakura-soft`, 14px). On 追加 it takes the place of the buttons. In a lesson it is small (60px) and never shows thoughts. With the mascot off: the four coloured dots.

## The mascot confirms

Everything that worked plays an animation first and shows the words after it (`cheer.js`). It plays at the bottom, just above the tab bar (at the window's lower edge on a computer), and never blocks a tap. On a laptop it is in the middle of the page, not under the menu. It replaced the toast on 2026-12-30.

- **Into the deck:** the deck rises in its own colour, the mascot (108px) peeks out behind it, and a 60×72 word card drops in. When it lands, the deck squashes, the mascot hops twice, and stars and hearts fly out. Only then the bubble appears: a 17px line (保存したよ！) and a 13px `ink-muted` line. About one second of animation, then 3 seconds to read.
- **The card tells what happened:** saved or edited: into the deck. Moved: from one deck to the other. Deleted: out of the deck and away, with a calm face and no stars. Imported: up to four cards, one after another. Not saved: it bounces off.
- **Without a deck** (name, study record, Jisho details): the mascot alone, 122px.
- **Undo:** a `sakura-soft` pill 元に戻す in the bubble, which then stays 8 seconds.
- **Failed:** the bubble is `tint-missing` with `miss-ink` text, the mascot shakes its head, never a cheer. It stays 5 seconds.
- Mascot off: only the card and the deck. AI answers already end with the waiting mascot's cheer, so they don't get a second one.

## The mascot explains

Explanations are told by the mascot with its whole body (92px, 村のなかま style) beside a 2px `--edge` speech bubble (`guide.js`): 追加, 検索, 今日の分, 自由に練習 on a computer, and the 記録 backup. In 今日の分 it is 70px and the title is in the bubble too. With the mascot off, only the bubble shows.

## One big button

A page has one big button for its main action. A helper button sits next to the fields it fills in (自動入力 is on the 例文 line, small, 44px high). Other choices are quiet too: underlined 15px `ink-muted` links, 44px high (辞書, 手入力, 読み込む, 別のデッキへ移動, もう一度 while there are missed words). Throwing something away is a quiet underlined 14px `ink-muted` link, apart from the main button (破棄: 16px below 保存 on a phone, at the far right on a computer).

## Say it once

No repetition on a screen: a button, heading, label or line never says what another one there already says. Buttons are one or two words: at most 6 Japanese characters or 14 English ones, with no number or mode that shows elsewhere (はじめる, 保存, 復習, もう一度, AIで作成, 使う). 単語を追加 has no heading above its form, because the bar and the button already say it.

## Motion

Animations finish before the next thing appears and always take the same time, however fast things load; the splash is about 2.8 s. With "Reduce Motion" every animation keeps its pace but only fades: pages and cards cross-fade, the mascot breathes (3 to 5% larger and back), snow and petals glow where they are. Nothing slides, turns or bounces, and nothing is ever simply switched off.

## 最近の単語 (the sticker book)

Opened from 最近の単語 on Home, beside ＋ 新しいデッキ (`/recent`). The words added lately as puffy stickers in a binder, one month at a time, newest first. It opens on the newest month that has words, so an empty month goes back by itself and the mascot says so. One screen, no scrolling.

- **Book:** `surface` page with a dot grid, seven rings at the left, two strips of washi tape. It takes the height that is left.
- **Stickers:** nine a page, scattered and tilted on purpose, never in a grid. Eight shapes (heart, star, strawberry, cloud, bear, cat, flower, round), each with a white die-cut edge, a shine and a soft shadow. Colours are the `sticker-*` tokens, the same in light and dark, with `sticker-ink` words (13 to 22px) and a white glow round them. A word always gets the same shape.
- **Turning:** swipe the book or use the ‹ › under it; arrows at the top change the month.
- **Peeling:** tapping a sticker peels it off and shows reading, meaning, example, deck and the day it was added. はりなおす puts it back.

## Navigation (a straight line)

Studying goes in one line: **ホーム → どう練習する？ → lesson → results**. Every step has a way back exactly one step, and a way to Home.

- **Back:** a chevron-left at the top left, `ink-muted`. With a label on setup (‹ ホーム) and results (‹ どう練習する？); icon only in the lesson.
- **Home:** the tab bar where it shows; in the lesson (no tab bar) and on the results screen, a 44px home icon button at the top right.
- **Leaving a lesson early** asks first (it won't count as completed), in Tango's own dialog, never the browser's box. ‹ goes back to どう練習する？ with the last mode and word count still picked, so changing the mode is one step back.
- **Results actions:** primary まちがえた単語を復習 (only when there are misses), then outline もう一度（同じ設定）.
- Every other page (記録, ニュース, 検索, 追加, 設定, deck page) keeps the tab bar, so Home is always one tap away. Sheets and dialogs close back to the screen they opened from.

## One app, not pages

Home loads once; every other page opens on top of it and stays loaded, so tabs switch instantly and keep their place (`static/nav.js`). The tab bar is Home's and never moves or redraws. The whole standard, and the steps that built it, are in `APP-FEEL.md` in the repo.

- **Switching tabs:** the new page fades in (180ms, a slight 8px rise), ホーム included. The five tabs sit side by side, so moving between them never slides. The tab lights up the moment it is touched.
- **Going deeper** (設定, マスコット, a deck's words): the page slides in from the right (260ms, ease-out). **Going back:** it slides away to the right, showing the page underneath. Home's own screens (どう練習する？, results) slide 28px with a fade, forward from the right and back from the left.
- **Swipe between tabs:** on 記録 · ニュース · ホーム · 検索 · 追加 a sideways swipe moves the page with the finger and brings the next tab in from the side (tab-bar order). Let go past a third of the width, or flick, to switch (240ms to finish); otherwise it springs back. At the first and last tab the page only gives a quarter of the movement. Not on どう練習する？, in a lesson, on text boxes or with a sheet open; vertical scrolling never switches.
- **Swipe back:** in the installed app, a swipe from the left edge (first 24px) goes back one step, the same place as ‹. A 44px round bubble with ‹ follows the finger: `surface` with `shadow-float`, turning `inverse` / `on-inverse` once far enough (80px) to go. Off during a lesson, where the card uses swipes. On the five main tabs the edge swipe belongs to the tab swipe (previous tab).
- **Pressed:** buttons, tabs and chips shrink to 96% while pressed (deck cards 98%), 120ms. No grey tap flash.
- **Vibration:** a short tick on a right answer, two ticks on a wrong one.
- **No zoom, no bounce:** pinch and double-tap zoom are off; pages don't stretch past their edges. The app fills the whole screen; the tab bar sits on the bottom edge, from side to side, and fills the strip around the home bar.
- Reduced motion: slides become quick fades.

## Reading field

The answer for the 読み (reading) and 意味→読み modes. **One plain text field on a notebook line**, so the Japanese keyboard's conversion and delete work normally. It replaced the one-box-per-character tiles, which broke while the keyboard was still converting.

- Label 読みをひらがなで in `label`, centred above.
- The field has no box, just a 2px `line` underline. The text is in `answer` (26px M PLUS Rounded 1c), left-aligned, with a `sakura-ink` caret. While focused the line turns `sakura`. The placeholder is タップして入力.
- Under the line on the left is a `caption` counter: `3 文字` before typing, then `2 / 3 文字`. It turns `miss-ink` when you type more characters than the answer has.
- On the right is a 44px round ⏎ button: `surface` with a `line` border, then `brand-fill` with a soft pulse once enough characters are typed. ⏎ or the keyboard's 改行 checks early. A correct answer is checked automatically.
- **Correct:** the line turns `ok` and the text pops. After about 0.5s the next card comes in and the reading flash shows what the card didn't (the meaning, or the kanji and reading). The answer is never repeated on the card.
- **Wrong:** the line turns `miss` and the field shakes. Wrong characters turn `miss-ink` with a 3px `miss` underline, so colour is never the only signal. The status says 正しくは「…」. After about 0.7s the next card comes in and the missed-word card opens.
- The answer decides: there is no 覚えた and no ほぼ正解 in typing or choice modes. The only other way out is わからない (button, swipe left or ←). Tapping the card focuses the field instead of revealing the answer.

## Splash

Shown once per visit, then fades after 1.5s, or straight away when tapped. Full-screen `brand-fill` with `on-brand-fill` text: 単 / 語 in 128px M PLUS Rounded 1c 800, たんご spaced underneath, and "Tango" near the bottom. When the person has given Tango a name (asked once on Home, changed in 設定), the top line says おはよう (4:00–10:59), こんにちは (11:00–17:59) or こんばんは, followed by 〇〇さん. Long names are cut short with an ellipsis.

**Name question (once, 2026-12-24):** a new person is asked after the splash has gone, in a bottom sheet over Home: なんと呼べばいいですか？ (19px heading), a 13px `ink-muted` line (アプリを開いたときのあいさつに使います。あとで設定で変えられます。), a 50px text field (17px M PLUS Rounded 1c, `sakura` ring when focused), a `surface-sunken` preview box (12px あいさつの表示 label, then the greeting as it will look, e.g. こんばんは、ロブさん; empty: （名前なし：あいさつは出ません）), a full-width `inverse` はじめる and a ghost スキップ. スキップ counts as an answer. A save error shows in `miss-ink` above the button.

## Missed-word card

Opens after もう一回. It shows the word, reading and meaning, with a countdown ring, then fades away after the time set in 設定 (4, 6 or 8 seconds; 4 by default). Tapping it stops the countdown. Swipe up or down to continue: the swipe can start **anywhere on the screen**, not only on the card. One small up-and-down arrow sits under the hint at the bottom of the card; nothing at the top. A tap outside the card closes it. With a keyboard, Space or Enter stops the countdown and then goes on, ↑ ↓ send it away, and on a computer the card says スペースかEnterで止める / 続ける instead of the touch hints. You can swipe straight away while it is counting down; a touch stops the countdown and the swipe follows the finger. After a wrong typed or chosen answer it adds an あなた：… line under the reading: 15px `ink-muted`, with the wrong characters underlined in `miss` and set in `miss-ink`.

## Answer buttons and the flip hint

カード has three buttons: もう一回 (`surface`), a 56px round ↶ in `sakura-ink` (前のカードに戻す; 40% opacity when there's nothing to take back) and 覚えた (`ok`). The other modes show わからない and ↶. The card slides back in from the side it left on (280ms). タップでめくる is helper text, never a button: 13px `ink-muted`, centred at the bottom inside the card, on the front only; on wide screens the line under the buttons names the keys instead.

## Memory tip (覚え方)

Only on the mistake card. The mascot (60px, encouraging face) sits left of a `sakura-soft` button with a 20px radius and a 3px `--edge` lip: 覚えにくい？ コツを教えるよ / Hard one? I can help! While the AI works it reads コツを考えています… and is disabled; if it fails, the button offers another try. The tip replaces the example sentence: a `sakura-soft` box (22px radius) with the title in `sakura-ink`, up to four `surface` tiles (kanji 24px, meaning 12px) and a 15px story. Tapping stops the countdown. Mascot off: only the button.

## Reading flash

After a correct answer, the part the card didn't show flashes briefly in `ok-ink` over the next card: the kanji and reading (22px M PLUS Rounded 1c 700, wide tracking) after 意味から or a カード swipe without flipping, or the English meaning (18px M PLUS Rounded 1c) after 読み or 漢字. A small `caption` line above names the word. It never blocks input.

## Loading bubble

The home mascot is drawn straight away from what's saved on the phone (its choice and the goal ring); it doesn't wait for the account or the deck. While the word of the day loads, the speech bubble hides its label and choices and shows one centred line (15px M PLUS Rounded 1c 500, `ink`, line breaks kept) above the four deck-colour dots:

- **Everyday:** 単語を準備中… / ちょっと待っててね / カードをシャッフル中… / 今日の単語を探してるよ / ノートを開いてるところ…
- **After 3 seconds:** もう少しだけ… / サーバーが起きるのを、待ってるよ / お茶でも飲んで、待とうか
- **First sign-in on a device:** 記録を持ってきてるよ / はじめまして！、準備するね

One line is picked at random. Long lines break at a natural point (shown here with 、).

## Mascots

Six friends (bunny, tanuki, shiba, owl, hamster, cat), drawn as SVG in `static/mascot.js`, in three styles picked on the マスコット page (スタイル row above the friends; saved with the settings, so it syncs):

- **ふわふわ / Fluffy (default, 2026-12-25):** just the head, like a plush toy. No outlines; lit from the top left (a soft radial light and shade), a faint shadow below. Bunny and cat ears are a shade darker so they show without lines.
- **村のなかま / Village:** the whole friend, a big round head on a small body in a shirt (bunny green, shiba blue, owl and cat pink) or overalls (tanuki, hamster), with little arms (the owl has wings) and tails for the tanuki and cat. Outlines are a darker shade of each animal, never black.
- **クラシック / Classic:** the original round heads with dark outlines.

Every style has the same four faces (うれしい, やった！ with sparkles, ねむい with z z, ふつう), blush cheeks and the tanuki's leaf, and wears the seasonal accessory (in 村のなかま the summer hat and winter scarf sit higher, on the head and neck). Sizes in use: 60px (picker), 64px (記録), 92px (設定), 104px (Home ring), 128px (summary), 144px (マスコット page preview). Original designs in a cozy village-animal spirit; they copy no game's characters or look. Mockups: `dev/mockups/mascots/`.

## Study setup

Two tabs at the top in a `surface-sunken` pill: **今日の分** (the main one, always open first) and **自由に練習**. The picked tab is a `surface` pill with `ink` text; the other is `ink-muted`.

**今日の分** (spaced repetition): a `surface-sunken` box (radius-lg), without a title because the tab above says 今日の分, with two white number tiles, 復習 (cards due today) and 新しい単語 (new words, with a `sakura-ink` line such as 「世・向 でまとめて」 when new words share a kanji). Below it the mode step (カード is picked by default; 今日の分 remembers its own mode) and the big start button はじめる ›. When nothing is left the box says 今日の分はおわり and the button is greyed out.

**Four modes** as rows in one card: 読み, 意味から, 漢字, カード. The name is at the left (17px), what it does at the right (13px); the chosen one is `sakura-ink` with a ✓. **カード proves it** (2026-12-27): 覚えた on a card that wasn't flipped keeps the card and shows この単語の意味は？ with 4 English meanings below (15px, at most two short meanings each), わからない and ↶. Right: a moment of `ok`, then the next card. Wrong: the missed-word card. Wrong choices are about as long as the right one, verbs with verbs, and never share a meaning with it.

**自由に練習**: numbered steps, **1** mode, **2** word count. The step numbers are 22px `brand-fill` circles with `on-brand-fill` numbers. おまかせ (random mode and count) is a text button at the bottom. Train-line decks add the line picker here as step 1.

Home's deck rows start with a 28px square in the deck's colour, then the name (17px), and at the right 「今日 34枚」 (15px, `ink-muted`) while today's cards wait, then the word count and ✓. In a lesson, a never-seen card has a 「✦ 新しい」 tag, the same shape as 「↻ もう一度」.

## Deck ⋯ menu and sheets

With accounts on, each deck row ends with a ⋯ button (44px to tap, `ink-muted`). It opens a bottom **sheet**: a `surface` panel with a grab handle, a 17px heading and menu rows. On a page with the tab bar, a short sheet (ニュース, 設定's 名前) sits 4px above the tab bar (`.tg-sheet.above-tabbar`), so its buttons are never under it; tall sheets (the deck page's 単語を編集) keep their own room at the bottom instead.

- **Menu row:** at least 44px tall, a 30px `sakura-soft` icon tile, a 17px label and an optional `caption` note.
- **Destructive row:** `miss-ink` text on a `tint-missing` icon tile.
- **Switch** (路線モード): 48×28, `line` when off and `ok` when on.
- **Colour picker:** four 40px deck-colour circles. The selected one gets a `surface` + `ink` double ring.
- **Import preview:** count pills in `tint-changed`, `tint-added`, `tint-missing` and `surface-sunken`. Changed words show the old value struck through in `ink-muted` and the new one in `ok-ink`.

## Deck page (edit decks and cards)

Opened from a deck's ⋯ menu (単語を見る・編集 / View and edit words, the first row) at `/deck/<id>`. This is the one screen besides 記録 where content scrolls. The page itself stays fixed, and only the word list scrolls inside it.

- **Header:** ← ホーム in `sakura-ink`, then the deck's colour dot, its name (26px, 700) and the word count in `ink-muted` on the right.
- **Search:** a `tg-input` with a search icon. It matches the word, reading and meaning.
- **Filters:** pills (34px): すべて / 苦手 / 例文なし. The selected one is `inverse`, the others `sakura-soft`.
- **List rows:** 52px or more, each with a `line` divider. The word is 17px M PLUS Rounded 1c; then reading · meaning in 13px `ink-muted` with an ellipsis; a 苦手 tag (`tint-missing` / `miss-ink`) when it applies; and a chevron. When nothing matches, the list says 見つかりませんでした。, or まだ単語がありません。 for an empty deck.
- **Footer:** one full-width primary ＋ 単語を追加 (50px). It opens the 追加 page set to save into this deck.

**Edit sheet** (a tall sheet): 単語, 読み方, 意味 (textarea), 例文 and 例文の英訳 (textareas), all at 16px.

- **AI example:** while 例文 is empty, a secondary pill ✦ AIで作成 sits under it. Tapping it fills the example and translation for you to check, and nothing is saved until 保存. Offline it is disabled and says オンライン時のみ.
- **Actions row:** secondary 別のデッキへ移動, a `miss-ink` text button 削除, and the primary 保存 on the right.
- **Status line:** a 13px line under the fields shows errors in `miss-ink`, such as a missing required field or a word already in a deck.
- **Move** opens a second sheet listing the other decks with their colour dots.
- **Delete** removes the card at once and the mascot offers 元に戻す (*The mascot confirms*). Every change keeps the card's progress (see TangoLog.moveItem in the app).

## Dialog

- **Dialog:** centred on `surface` with `radius-lg` and `shadow-float`. Full-width 50px buttons. Questions (stop the lesson, discard the draft) have the answer as the main button and キャンセル below it. The final destructive action is the `danger` button (削除する, バックアップして削除).

## ニュース (NHK headlines)

The tab that replaced 読解 (2026-12-24). The page never scrolls: it shows as many headlines as fit above the tab bar.

- **Top:** the bar, then a 13px `ink-muted` line: NHKニュース · 21:05 更新 · 点線はあなたのデッキの単語 (点線 itself drawn with the dotted underline).
- **Your words:** a 2px dotted `sakura-ink` underline, 4px below the text, wherever a word from your deck (2+ characters) appears in a headline or paragraph.
- **Categories:** 主要 · 社会 · 科学 · 経済 · 国際 · スポーツ as 13px pills (`surface`, 1.5px `line` border); the chosen one is `sakura-soft` with a `sakura-ink` border and text. They wrap to a second line rather than scroll sideways (a sideways swipe changes tabs). English: Top · Society · Science · Business · World · Sports.
- **List:** one `surface` card (`radius-lg`, `shadow-card`), a row per headline divided by `line`: the headline in 16px semibold M PLUS Rounded 1c, then a 12px `ink-muted` time and, when it has your words, a `sakura-soft` pill あなたの単語 N in `sakura-ink`. Loading, errors (with もう一度) and "no news" show as one centred `ink-muted` line inside the card.
- **Sheet (tap a headline):** the standard bottom sheet, raised so it ends above the tab bar. A `sakura-soft` tag (category · time), the headline at 21px bold, NHK's first paragraph at 17px with line-height 2, then a 13px hint: あなたの単語：**防衛** (names in `sakura-ink`) 知らない言葉は長押しで選ぶと調べられます.
- **Look up a word:** selecting text in the sheet shows an `inverse` box (`radius-md`): the word in 17px bold, its reading, the first meanings on one line (cut with …), and a `surface` pill ＋ 追加 that opens 追加 with the word filled in.
- **NHKで続きを読む ↗:** full-width 50px `inverse` button; opens the story on NHK.

## 設定 (settings)

An account card (your name, email, sync status, ログアウト), then cards of rows with segmented controls. The study settings share one card, one row each with the name on the left and the choices on the right: 1日の目標, 1日の新しい単語 (5/10/20/30), まちがえた単語の表示時間, 毎日のお知らせ. On a phone 効果音 is one row: name, volume, ▶, switch. アカウントを削除 is a `miss-ink` text link that opens a dialog, where you have to type 削除 before it continues. The whole page fits without scrolling. On short phones, card subtitles hide and the delete link moves into the header row.

- **Name:** the account card's first line is your name in 17px bold M PLUS Rounded 1c with a 15px `ink-muted` pen icon; without one it says ＋ 名前を設定 in `sakura-ink` (15px, no pen). Tapping it opens the same sheet as the name question, titled 名前, with 保存 and no スキップ. Below the name: the email (13px semibold `ink-muted`), then the sync status.

## Login

Uses the same ground as the app: the app icon, Tango in `display`, one primary メールでログイン button, and a line about email codes. Not invited shows まだ招待されていません with the email that was used.
