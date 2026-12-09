# 2026 Shopping Design Award｜Taiwan Design BEST100（DEMO）

互動展示網頁：99 座壓克力書盒漂浮在無重力展間，點書盒可翻開看每個獎項的得獎介紹。

- 網址：https://humaninterface2026-rgb.github.io/sda-best100-demo/
- 設計：日目視覺藝術
- 技術：純靜態網頁（`index.html` + `assets/`），3D 用 three.js 0.160（放在 `lib/three/`，官方原檔，MIT 授權），字型 Noto Sans TC 與 Mulish（放在 `assets/fonts/`）

## 本機預覽

```
python -m http.server 8765
```

然後打開 http://localhost:8765/ 。直接雙擊 `index.html` 不行，因為頁面要用 `fetch` 讀 `assets/*.json`。

## 對焦保護（角色不擋住對焦的書）

在日目 12/09 版上另外加的修改，完整差異在 `patches/focus-guard.diff`（日目給新版時可用 `git apply patches/focus-guard.diff` 套回去）。

- 「對焦的書」：起始畫面那本、點獎項或選單帶到中間的那本、滾輪推近時鎖定的那本；都沒有時，鏡頭停下來後取畫面中央、景深焦點附近的書。
- 角色不會選這本書停留，落點和跳躍路徑也不會穿過「鏡頭→這本書」之間，或從鏡頭正前方掠過。
- 對焦的書換了、或鏡頭移動後，擋在中間的角色會提早跳走（錯開時間，不會一起跑）；已經在空中的會順著原本的速度改道。萬一還擋到，會較快地往側邊讓開，並避開穿過旁邊的書。
- 角色就在鏡頭眼前（距離 2.4 以內，例如拖曳或推近時撞上）也會較快讓開。
- 點開一本書閱讀時，這本書原本的位置仍保留給它，回到場景時不會有一群角色同時跑開。
- 一併修正（原本的問題）：角色讓開畫面時只讓一半；選單帶過去的書在鏡頭飛行途中就被取消保護；載入時書還沒定位，所有角色從畫面中央往外飛，起始畫面那本書的保護也在第一個畫格就被取消。

## 角色動態可以調的地方（`index.html`）

| 想調的 | 位置 | 參數 |
|---|---|---|
| 漂浮的上下擺動 | `updateChar` 的 float 段、`floatBook` | `Math.sin(...)` 前的幅度與頻率 |
| 跳躍的高度、時間、蹲的預備動作 | `startHop` | `H`、`dur`、`anti` |
| 落地的擠壓與回彈 | `updateChar` 結尾 | `K1`/`D1`（擠壓）、`K2`/`D2`（傾斜）、落地時的 `c.sqV-=6.5…` |
| 推書、碰撞的力道 | `updateChar` 的 push 段、`collideBooks`、`separateChars` | `kickV`、`spinV`、`GAP` |
| 在一本書上停多久 | `pickNext`、`updateChar` | `c.timer=rand(4,9)…` |
| 讓開畫面的速度 | `computeAvoid` 的 `ease2` | 一般 `K=3.2`、最高 `.55`；擋到對焦的書、或就在鏡頭眼前（`2.4` 以內）時 `K=16`、最高 `3.5` |
| 和對焦的書保持的距離 | 對焦保護段 | `GUARD.M`（目前 .2） |
