# SPEC v1.3.0 — 純觸控手感（touch-friendly）

v1.0–v1.2 全部規格仍然有效；今次只改 **觸控／pointer 互動、拖曳視覺、觸控範圍、3 句 i18n 提示**。
**唔改任何遊戲規則**（`pack/core/*.ts` 同 v1.2 一模一樣）、唔改 3D 美術主題、唔改 4 語言機制、唔改 BGM。
版本 → **1.3.0**（`[ready] Bombliss-3D 1.3.0`，`__BL.version === '1.3.0'`）。`script[0]`（three.min.js）逐位元不變。

---

## 1. 用戶決定（照做）

> 「拖曳時棋子浮在手指上方約 2 格（＋棋盤 ghost）；鬆手落非法位或誤點佔用格只提示、唔取消（留在手上可再拖），CANCEL 才真正取消；加大觸控範圍」

## 2. 拖曳：手指上方 2 格 + 浮起棋子

- 觸控（`pointerType === 'touch' | 'pen'`）拖曳時，命中棋格的 lift 由 1.1 格改為 **2.0 格**：
  `TOUCH_LIFT_CELLS = 2.0`。
  實作：`hitTestBoard(x, y, liftCells)` 照舊收 cells；但要求**螢幕像素**偏移至少有 **56 CSS px**
  （即 `liftPx = max(56, 2.0 * cellPx)`，`cellPx = layout().board[3] / 10`；用 `liftCellsEff = liftPx / cellPx` 傳入 hitTestBoard）。
  效果：cursor / ghost 一定喺手指上方，手指唔會遮住落點。
- **浮起棋子**（拖曳中）：棋子要離開托盤，喺 3D 世界「浮起」顯示喺 ghost 位置上方：
  - 用棋盤同款方塊幾何（block / bomb / large bomb 材質），放喺 cursor 錨點對應嘅世界座標、
    抬高 **y ≈ +1.05 格**（即塊中心 y ≈ 0.41 + 1.05），輕微放大（1.0–1.08，可選），HIGH 模式加輕微上下浮動（sin，±0.04，約 2.2 s 週期）同一個淡淡腳下光圈；
  - LOW 模式：靜態（唔浮動、無光圈），但**一定要見到浮起棋子**；
  - 托盤嗰個 slot 被拎走嗰粒就**唔好再畫**（或者變暗 ghost，但唔可以有兩粒完整棋子同時出現）；
  - 同時間棋盤 ghost（綠／紅）照舊畫（可以略為透明少少，因為上面有浮起棋子）。
  - 浮起棋子要跟住 cursor 每格即時移動；`?speed=0` 唔影響（呢個係輸入即時狀態，唔係動畫）。
  - 狀態為 EXPLODING / IDLE / 放置完成後，浮起棋子唔可以殘留（要 hide）。
- 滑鼠（`pointerType === 'mouse'`）lift 保持 0（唔使改）；鍵盤唔變。
- 新 hook：`__BL.drag()` →
  ```js
  { active, idx, liftCells: 2.0, liftPx: 測量值, floatVisible, cursor: [r, c], valid }
  ```
  （`active` = `state === 'dragging'`；`floatVisible` = 而家真係畫緊浮起棋子。）

## 3. 鬆手／誤點非法位置：只提示，唔取消

- **pointerup**（touch / pen / mouse，`activeDragPointer === e.pointerId`）：
  - 如果 `dragMovedToBoard === true && game.validPos === true` → 照舊 `commitPlacementUI()` 放置。
  - 否則（鬆手喺非法格／棋盤外／冇移過）→ **唔可以 `game.cancelDrag()`**：
    保持 `DRAGGING`、`dragIdx` 不變、棋子留在手上；播 `sound.play('cancel')`（軟拒絕聲）＋ `buzz(4)`；
    設一個 140 ms 的「拒絕脈衝」（ghost 紅閃一下，唔影響狀態）。
  - `pointercancel` 都當普通鬆手（唔取消 drag）。
- **pointerdown 喺棋盤格，而家已經 DRAGGING**：
  - 合法 → 照舊立即 `commitPlacementUI()`（保持 tap-tap 兩段式流暢）。
  - 非法（已佔用／出界）→ `game.setCursor(cell.r, cell.c)`，保持 `DRAGGING`（**唔可以**再走 `activeDragPointer = ...; dragMovedToBoard = true;` 令 pointerup 去取消），
    播軟拒絕聲 + 再 setCursor 去嗰格顯示紅色 ghost。
  - **120 ms 揀子閘門**：只保留俾 mouse（`pointerType === 'mouse'`）；touch / pen **唔用**，否則快速「點棋子→點棋格」會食咗一次點擊。
- **已經拎起棋子（DRAGGING）之後，可以直接喺棋盤 pointerdown + 拖 + 鬆手**（唔使再掂托盤）：
  `pointerdown` 喺棋盤任何位置（即使嗰度唔係合法）都可以開始拖：`activeDragPointer = e.pointerId; dragMovedToBoard = true;`，移動更新 cursor（touch 用 lift），鬆手時合法就放、非法就留在手上。
- **真正取消嘅方法**（只有呢幾個）：
  1. `#btn-cancel`（touch 模式顯示 CANCEL）→ `game.cancelDrag()` + syncHud + sync scene；
  2. `Esc` 鍵；
  3. 手掣 B；
  4. **再 tap 一次同一個托盤 slot（即係手上嗰粒嘅 idx）→ 放返低（toggle）**；
  5. `__BL.cancel()`。
- 滑鼠拖曳：非法鬆手同樣「留在手」（同 touch 一致），合法鬆手照舊放置；用家按 Esc 或 CANCEL 取消。鍵盤 Enter 喺非法位置照舊唔放（狀態不變）；Esc 取消。
- `syncHud()` / `sync scene` 要跟新狀態（按鈕 disabled、hint 文字照舊由 i18n 出）。

## 4. 加大觸控範圍

- **托盤 hit test**：`hitTestTray` 由 `±0.56 w/d` 改為 `±0.62 w/d`，或者用 `layout().params.traySlots` 嘅 2D rect 加 **10 CSS px padding** 做判定（兩者都可以，但要求：3 個 slot 命中區唔可以互相重疊搶格；每個命中區 ≥ 44×44 CSS px）。
- **棋盤 hit test tolerance**：touch 時手指喺棋盤邊界外少少都要算（容忍 **0.6 格**：`z` / `x` 超出 [-5,5] 但距離 ≤ 0.6 就 clamp 到邊格）；mouse 容忍 0.25 格。
- `#btn-place`、`#btn-cancel`、`#hud-pause`、`#hud-sound` 等 touch 會撳嘅掣，min-height / min-width ≥ **44 CSS px**（現時 36–44 混合，細過 44 嘅要加大，橫直屏都要）。
- 鍵盤／手掣／title 按鈕唔可以因此爆版。

## 5. i18n（`pack/i18n/strings.json` 已更新 3 條 key，逐字照搬，仍然 111 keys × 4 語言）

- `hint.dragging.touch`、`hint.idle.touch`、`guide.s2b` 有新文案（4 語言）。
- 其他 108 條 key 同 v1.2 一樣。selftest 的字串對照要跟新 strings.json。

## 6. selftest（總數 ≥ 70 項，全部 pass）

舊 62 項要全部保留並通過（如有 touch 相關舊測試：`ui_tap_path_places` 要仍然 pass）。另加：
1. `v13_touch_lift`：`__BL.drag()` 的 `liftCells === 2.0`、`liftPx >= 56`（用 1440×900 同 390×844 兩個 layout 都試）。
2. `v13_invalid_release_keeps_drag`：合成 touch PointerEvent（`new PointerEvent('pointerdown', {clientX, clientY, pointerType:'touch', pointerId:7, bubbles:true})` 派去 `#gl` canvas）→ 由 tray slot 拖去棋盤外／非法位置 → `pointerup` → `snapshot().state === 'dragging'`、`dragIdx` 不變。
3. `v13_tap_invalid_keeps_drag`：pick 之後 tap 一個已佔用格 → 仍然 `state === 'dragging'`、`dragIdx` 不變。
4. `v13_cancel_only_explicit`：`__BL.cancel()` → `state === 'idle'`；同埋再 tap 同一 tray slot → idle。
5. `v13_float_piece_visible`：dragging 時 `__BL.drag().floatVisible === true`；idle 時 false；放完之後 false。
6. `v13_touch_targets`：tray slot 命中 rect ≥ 44×44；`#btn-place` / `#btn-cancel` 高度 ≥ 44；board tolerance（用一個 0.4 格出界嘅 point 試 `hitTestBoard` 仍然有格）。
7. `v13_mouse_invalid_keeps_drag`：mouse pointer path 同樣唔會因非法鬆手取消。
8. `v13_strings_111`：i18n 4 語言 111 keys 齊、`hint.dragging.touch` 含新文案字樣（例如 en 有 `stays in hand`）。

## 7. 唔准改

- 規則（`pack/core` 不變、parity 要 0 mismatch）、火焰／方塊炸彈／大炸彈視覺、低效能 3D 設定、橫直屏 fit、
  `visual()` / `fxDemo()` / `bgm()` / `lang()` / `setLang()` / `difficulty()` / 其他 `__BL` 舊方法、
  storage key（仍然 `bombliss3d.settings.v3`）、BGM、玩法說明 9 節內容（除 `guide.s2b` 新文案）、
  CUSTOM 11 組、`?seed` `?speed=0` `?lowperf` `?lang` `?bgm` `?auto=1` `?selftest=1`。
- 檔案 ≤ 2.6 MB；HIGH calls ≤ 220、LOW ≤ 90；600 回合無記憶體增長。
