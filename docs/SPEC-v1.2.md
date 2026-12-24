# SPEC v1.2.0 — 難度重整（CASUAL / NORMAL / EXPERT）＋ 4 語言 i18n ＋ 圖文玩法說明 ＋ BGM

v1.0 / v1.1 / v1.1.1 的 SPEC 全部仍然有效，本檔只講 v1.2 的新增／改動，衝突時以本檔為準。
權威規則：`pack-v12/core/*.ts`（v1.2）＋ `docs/RULES.md` 的 v1.2 delta。
權威文案：`pack-v12/i18n/strings.json`（4 語言 × 111 keys，逐字照搬，唔准改字或漏 key）。

---

## 1. 難度重整（`pack-v12/core` 已經改好，HTML 內 JS 要 1:1 跟）

- 難度 key 改名：`easy` → **`casual`**、`hard` → **`expert`**；`normal`、`custom` 不變。內部 key 用英文小寫。
  顯示名一律由 i18n（`diff.casual` 等）提供。
- **CASUAL**：`turnCount < 20` 用 `CASUAL_POOL`（24 個形狀）；`turnCount >= 20` 用 `CASUAL_LATE_POOL`（24 + `P5_OTHER` 7 個 5 格形狀 = 29）。
  每個 refill（`endTurn`）用當時 `turnCount` 決定 pool（注意 `turnCount` 係放完棋子之後已 +1 的值）。
  炸彈數不變：`1 … min(2, blocks)`。
- **NORMAL**：不變（38 池，40% 抽 `NORMAL_BOMBS`（32），炸彈 `0…1`）。
- **EXPERT**：不變（165 權重 / 41 形狀，炸彈 `0…1`）。變數名可沿用 `hardPool`，但 diff key 係 `expert`。
- **全炸彈棋子間隔**：`ALL_BOMB_INTERVAL = 8`（原本 5）——casual / normal / expert 都用 8。
  CUSTOM 預設 `bombPieceInterval = 8`，可選值 `CUSTOM_BOMB_INTERVAL_OPTIONS = [0, 5, 8, 10, 12]`（0 = OFF）。
  CUSTOM 畫面 `ALL-BOMB EVERY N TURNS` 的 pill 要變成 OFF / 5 / 8 / 10 / 12。
- 儲存：新 key **`bombliss3d.settings.v3`**：`{bestScores:{casual,normal,expert,custom}, muted, bgm, lang}`。
  首次載入如果冇 v3 但有 v2（`bombliss3d.settings.v2`）→ 遷移：`casual←easy, normal←normal, expert←hard, custom←custom, muted←v2.muted, bgm=true, lang=auto`，然後寫入 v3（v2 可以保留）。
  `bombliss3d.perf.v1` 不變。title 的 best 顯示改讀新 key（`#best-casual` / `#best-normal` / `#best-expert` / `#best-custom`，data-diff 屬性同步改）。

## 2. 多語言 i18n（繁體中文、简体中文、English、日本語；全部書面語）

- 語言碼：`zh-Hant`、`zh-Hans`、`en`、`ja`。`strings.json` 每一條 key 4 個語言都要有（111 條）。
- 載入時語言決定次序：URL `?lang=xx`（只套用今次 session，唔覆蓋已儲存偏好）→ `settings.v3.lang`（如有）→
  `navigator.languages` 自動判斷（`zh-TW/zh-HK/zh-MO/zh-Hant` → zh-Hant；`zh-CN/zh-SG/zh-Hans` → zh-Hans；`ja*` → ja；其他 → en）→ 預設 `en`。
- `t(key, params)`：`{name}` 佔位符替換；`applyLang()` 更新所有 DOM 文案（建議 `data-i18n` 屬性 + 動態字串用 `t()`），並更新 `<html lang>`。
- **所有玩家可見文字**都要經 i18n：標題、難度、START、玩法說明、how steps、hints（全部 touch/pad/key 版本）、HUD、按鈕、暫停 / 遊戲結束 modal、確認 bar、toast、chain banner、blast 名（`blast.cross` / `blast.crossPlus`；`5x5/7x7/9x9` 直接數字）、CUSTOM 畫面（包括 11 個分組 label，用 `group.1`…`group.11` 順序：1-block、2-block、3-block、4-block、4-block more、5-straight、5-shape、5-shape more、6-block、6-block more、9-block 3x3）。
  唔准再有 hardcode 英文字（例如 `SOUND`、`BEST`、`PAUSED`、`Resume`、`Play Again`、`TURN`、`READY`、`NEW BEST!`、`CHAIN x`、`WAVE`、`BIG BOMB!`、`7×7 MEGA BLAST` 全部要用 i18n key）。
- **語言切換 UI**：標題畫面 chips 加一個「語言」選擇（四個選項：繁中 / 简中 / EN / 日本語，用 `lang.zhHant` 等 key 做 label；一行 4 個小 pill，選中高亮）；
  暫停 modal 的 chips 也可以有（可選）。切換即時套用（唔使 reload），寫入 `settings.v3.lang`。
  鍵盤快捷：`L` 循環語言（可選）；遊戲中唔好阻輸入。
- **字型堆疊**：`"Noto Sans TC","Noto Sans SC","Noto Sans JP","PingFang TC","Hiragino Sans","Microsoft JhengHei","Microsoft YaHei",system-ui,sans-serif`（要有 CJK fallback）。
- **溢出**：zh-Hans / ja 字串長度唔同；所有 chip / 按鈕 / 標題卡片在 1440×900 同 390×844 兩個方向都唔可以爆版、重疊或者出橫向滾動。
  （可用 `white-space:normal` / `min-width:0` / flex wrap / 減小字級。）

## 3. 圖文玩法說明（DOM overlay，唔用 3D 字）

- 入口：標題畫面加一個 **`玩法說明`（`guide.btn`）按鈕**（START GAME 下面、how-strip 附近）。**唔要**首次自動彈出、**唔要**互動教學。
- 全螢幕 overlay：標題 `guide.title`、右上 / 底部 `關閉`（`guide.close`）。可以 scroll（直屏一定要可以 scroll 得完）；`Esc` 或點背景可關。
  開／關唔可以影響遊戲狀態（喺 title / pause 開）。
- 內容 9 節（`guide.s1t`+`guide.s1b` … `guide.s9t`+`guide.s9b`），每節左邊一個**示意圖**、右邊文字：
  1. 基本規則 — 圖：10×10 迷你盤，一行填滿成金黃色、上面有指標「填滿 → 引爆」。
  2. 三步操作 — 圖：三個小格：托盤一粒 L 形 → 箭嘴 → 棋盤鬼影（綠框）→ 已放下（藍方塊）。
  3. 爆風範圍 — 圖：**5 個迷你格網表**：1 條線 → 十字 5 格；2 條線 → 十字＋ 9 格；3 → 5×5；4 → 7×7；5+ → 9×9。每格網用「中心炸彈格＝紅色，爆風格＝橙黃」。
  4. 炸彈與連鎖 — 圖：左邊一粒紅炸彈 → 波浪「1」→ 炸到隔籬炸彈 → 波浪「2」，標 `×1` / `×2`。
  5. 大炸彈 — 圖：2×2 四粒紅炸彈 → 箭嘴 → 一粒紫黑大方塊炸彈 → 7×7 網（紫）。
  6. 全炸彈棋子 — 圖：一個計數環（圓）中間寫 `8`，隔籬一粒 4 格全部紅色炸彈的方塊。
  7. 計分 — 圖：公式卡：`1 × (1 + 波數) + 完成行列數`，加例：清 5 格 × 第 1 波 × totalFilled 1 = 5×2+5 = 15（用 `guide.s7b` 文字解釋，圖可以係文字卡）。
  8. 難度 — 圖：三個柱／三行：休閒 / 普通 / 專家 的 bomb 數同形狀數（用 `diff.*.desc` 文字）。
  9. 操作 — 圖：三行 icon 列（⌨ 鍵盤、👆 觸控、🎮 手掣）——用文字 / CSS 鍵帽（唔用 emoji 都可以），內容用 `guide.s9b` 或按裝置顯示。
- 示意圖建議用純 DOM + CSS grid（例如 7×7 個 8–14px 小方格）或者 inline SVG；**唔可以用外部圖片**。可以重用一個 `drawMiniGrid(rows, cols, filledSet, blastSet, bombSet)` JS 助手。
- 橫屏：卡片 2 欄（左圖右字），高 ≤ 90vh 可 scroll；直屏：單欄、圖在上、字在下。

## 4. BGM（由 Antigravity 生成 1 首 + 內嵌）

- Pack 已附工具：`pack-v12/tools/gen_bgm.py`（用法見檔頭）。它會：
  隨機揀一個適合 1010! Bombliss 的純音樂風格 → 叫 RunComfy ACE-Step 生成 → 裁剪成一個無縫 loop（2.5s crossfade）
  → loudnorm 到 -16 LUFS → 輸出 `bgm/bombliss_bgm.mp3`（mono 96kbps 44.1kHz、約 60–70 秒、≤ 700 KB）＋ `bgm/bombliss_bgm.json`（tags/seed/長度）。
  **你要執行它一次**（`python3 pack-v12/tools/gen_bgm.py --out bgm/`），確認出到 `bgm/bombliss_bgm.mp3`（如果 API 失敗，重試最多 3 次；真係唔得就回報，唔好靜靜跳過）。
- 內嵌：把 mp3 轉 base64 放入 HTML（例如 `<audio id="bgm" loop preload="auto" src="data:audio/mpeg;base64,...">` 或 JS `new Audio()` 設定 data URI）。
  **唔可以**用 `<script>` 內 `</script>` 字串；base64 冇呢個問題。HTML 大小上限提高到 **2.6 MB**。
- 播放規則：
  - 第一次用戶手勢（pointerdown / keydown / gamepad）時 `play()` 解鎖（autoplay policy）；`loop = true`；音量大約 **0.32**（BGM），SFX 不變。
  - `settings.v3.bgm`（預設 `true`）：UI 加 **`BGM` chip**（`bgm.on`/`bgm.off`）在標題畫面（同 SOUND、PERF、語言一齊）同暫停 modal 的 chips。
    關 → 暫停音樂；開 → 播。鍵盤 `B` 切換 BGM。
  - 暫停（PAUSE modal）：BGM 降到 0.35 倍音量（duck），繼續播；繼續遊戲回復。遊戲結束：BGM 繼續（唔停）。
  - 低效能模式：BGM 照播（音頻開銷細），音量不變。
  - `?bgm=0` 只限今次 session 關 BGM（唔寫入設定）；`?bgm=1` 強制播（同樣唔寫設定）。
  - 頁面 `visibilitychange` hidden 可以照播（唔需要特別處理）。
- 鉤子：`__BL.bgm()` 回傳 `{enabled, playing, volume, currentTime, duration, muted}`；`__BL.setBgm(bool)`（同 UI 一樣會存設定）。

## 5. 新／改嘅驗證鉤子（必加）

- `__BL.lang()` → 當前語言碼；`__BL.setLang('zh-Hans'|'en'|'ja'|'zh-Hant')`（即時套用＋存 settings）；`__BL.t(key, params)` 或 `__BL.strings(lang)` 回傳該語言 table（方便驗 key 齊全）。
- `__BL.setBgm(bool)`、`__BL.bgm()`（見上）。`__BL.screen()` 增加 `'guide'` 值（開咗玩法說明時）。
- `__BL.difficulty()` → 當前局 difficulty key（`casual|normal|expert|custom`）；`__BL.newGame({difficulty:'casual', seed})` 接受新 key（舊 `'easy'/'hard'` 唔使接受）。
- `__BL.snapshot()` 不變（`difficulty` 欄位會係新 key）。
- 版本：`version = '1.2.0'`，`[ready] Bombliss-3D 1.2.0`。

### selftest（`?selftest=1`，總數 ≥ 60 項，全部 pass）

舊 49 項按新規則更新（casual/normal/expert key、`ALL_BOMB_INTERVAL===8`、custom 選項 5 個），另加：
1. `v12_diff_keys`：`ALL_DIFFICULTIES` = casual/normal/expert/custom。
2. `v12_casual_pools`：casual 池 turn 0 = 24、turn 19 = 24、turn 20 = 29（29 = 24 + P5_OTHER 7）。
3. `v12_allbomb_interval`：casual/normal/expert 建局 `bombInterval === 8`；custom 預設 8；`CUSTOM_BOMB_INTERVAL_OPTIONS` = [0,5,8,10,12]。
4. `v12_custom_screen_options`：DOM 有 5 個 interval pill（OFF/5/8/10/12）。
5. `v12_storage_v3`：有 v2 舊資料時會遷移（casual←easy、expert←hard、muted 保留、bgm=true、lang）；
   寫入 key 係 `bombliss3d.settings.v3`。
6. `i18n_four_langs`：4 個語言表 key 數一樣（111）而且同 `strings.json` 的 key 集合一致；冇任何 key 係空字串。
7. `i18n_switch_live`：`__BL.setLang('ja')` → `document.getElementById('btn-start').textContent === 'ゲーム開始'`；
   `setLang('zh-Hans')` → `「开始游戏」`；`setLang('zh-Hant')` → `「開始遊戲」`；`setLang('en')` → `START GAME`；還原。
8. `i18n_no_leak`：切 4 次語言後 title / HUD 冇任何 `{` 未替換佔位符；`document.documentElement.lang` 跟住變。
9. `guide_opens`：點 `guide.btn` → `screen() === 'guide'`；有 9 節（DOM 有 9 個 section）；關閉後回 title；四語言切換時 guide 文字會跟。
10. `guide_diagrams`：guide 入面有 ≥ 6 個 mini-grid / SVG 示意圖（DOM 數得到）；爆風表 5 個圖。
11. `bgm_element`：`#bgm`（或 audio 物件）有 `src` 以 `data:audio/mpeg;base64,` 開頭、`loop === true`、解到長度 > 30 秒（用 `duration` 或 metadata）。
12. `bgm_toggle`：`__BL.setBgm(false)` → `bgm().enabled === false`；`setBgm(true)` → true；存 settings.v3.bgm。
13. `bgm_play_on_gesture`（headless 可能 blocked，寫成：播放函數存在、呼叫後冇 throw、`bgm()` 有 `playing` 欄位）——唔好硬 assert playing===true。

## 6. 唔准改

- 42 個形狀、權重、`NORMAL` 38 池、爆風表、BFS、計分、2×2 合併、全炸彈 counter 機制（除了 interval 5→8）、`DetRng`。
- 3D 美術（方塊炸彈 / 大炸彈 / 火焰 / 低效能 3D 設定）、橫直屏 fit、`visual()`、`fxDemo()`、`__BL` 舊方法。
- `script[0]`（three.min.js）逐位元不變。
- 檔案 ≤ 2.6 MB（多了 mp3 base64）；HIGH draw calls ≤ 220、LOW ≤ 90；600 回合無記憶體增長。
