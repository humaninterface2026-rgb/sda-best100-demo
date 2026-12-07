# 2026 Shopping Design Award｜Taiwan Design BEST100（DEMO）

互動展示網頁：99 座壓克力書盒漂浮在無重力展間，點書盒可翻開看每個獎項的得獎介紹。

- 網址：https://humaninterface2026-rgb.github.io/sda-best100-demo/
- 設計：日目視覺藝術
- 技術：純靜態網頁（`index.html` + `assets/`），3D 用 three.js 0.160（放在 `lib/three/`，官方原檔，MIT 授權），字型 Noto Sans TC（Google Fonts）

## 本機預覽

```
python -m http.server 8765
```

然後打開 http://localhost:8765/ 。直接雙擊 `index.html` 不行，因為頁面要用 `fetch` 讀 `assets/*.json`。
