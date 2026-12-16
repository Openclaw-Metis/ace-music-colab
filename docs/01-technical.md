# 規格整理 v 1.2.0
## 技術規格文件

### 假設與前提
2026-12-13 查核。[原專案](https://github.com/ACE-Music/ACE-Music-V1-Flash)以 Rust CLI 管理服務與曲庫，[安裝指南](https://github.com/ACE-Music/ACE-Music-V1-Flash/blob/main/docs/INSTALL.md)將推論交給 Python，模型約需 13 GB，另需環境空間。依[命令列參考](https://github.com/ACE-Music/ACE-Music-V1-Flash/blob/main/skills/acemusic/references/cli.md)以檔案傳歌詞並指定輸出。原始碼與權重分別採 Apache-2.0、ACE Music v1 Flash Community License，使用前循專案的 License 連結確認。此技能獨立撰寫，未附模型或上游二進位檔。

### 背景、目標、範圍與 Persona
創作者在 Codex 對話中以文字、歌詞或有權使用的錄音製作可在本機播放的一首歌曲。製作人可保留指定秒數前的版本，從切點開始重寫到結尾。使用者已選擇包含翻唱與局部重做，實測額度為一台 L4、一首短曲、下載後釋放。任意中段修補、逐字對唱保證、聲音複製、公開伺服器和模型訓練不在範圍。

### 系統說明與核心流程設計
以一般型技能編排一條工作流，固定由宿主呼叫已連接的 Google Colab MCP。步驟依序為驗證意圖、預覽與授權、選機、建立專屬 session、檢查環境、準備 CLI、推論、驗音、下載、核對、收尾。三種輸入共用同一個輸出與驗收契約。與 [ACE-Step 1.5](https://github.com/ACE-Music/ACE-Step-1.5) 的 Gradio 操作方式不同，此處沿用 ACE Music 的曲庫語意。

### 開發應注意重點以及應避開誤區
Python 套件本身無 Rust 命令。使用已核對摘要的 Linux 發行檔與獨立資料夾，先查該版 help。GPU 型號可申請不代表實際取得或可執行，須分開記錄。新工作預設選擇標準 NVIDIA T4，缺少該規格時停止並回報。新機須先取得額度授權。現有主機只建立獨立 session，避免與別人共用埠或停止其程序。音檔已下載不代表日後可重做，須能在同一曲庫找到來源歌曲。

### 任務模型與資訊優先級
|優先序|工作|可見成果|
|---|---|---|
|唯一主目標|製作一首曲子|可開啟的本機檔案|
|次要|調整歌詞或以錄音翻唱|新版本，原始資料保留|
|低頻|保留前段，重做後段|新曲與來源識別碼|
|罕見|中斷恢復|僅補做未完成階段|

#### 資訊分類與資訊架構表
|項目與角色|頻率／首屏|階段／顯示條件|容器／可收合|
|---|---|---|---|
|曲風與目的 action-critical|每次／是|草擬|對話主文／否|
|費用與上傳 decision-supporting|有條件／是|需要決策時|單一確認／否|
|步驟 status-feedback|每次／是|工作中|單行進度／否|
|參數 reference|偶爾／否|要求詳情|附件／是|
|處置 exception-handling|罕見／否|中斷|行內訊息／否|
|版本 audit/history|低／否|交付後|紀錄檔／是|

### 狀態模型與揭露策略
|狀態與進入條件|必顯／隱藏|主操作與退出條件|
|---|---|---|
|empty 未輸入|用途／進階選項|描述音樂後進入草擬|
|drafting 編輯|條件與錄音預覽／技術日誌|補足必要資料|
|validating 請求齊全|算力與資料去向／憑證|同意後送出，拒絕即停止|
|submitted 機器已選|目前階段／原始輸出|等待或提出取消，收到成功或錯誤即退出|
|blocked 檢查失敗|原因與可重試步驟／無關選項|補件或重接原工作|
|resolved 本機核對通過|檔案與實長／技術細節|試聽或另開版本|

#### Content audit 與分步導覽
首屏只保留需求、摘要與單一主操作。依序顯示對話訊息，不另開操作台。表內說明每項延後理由與出現時機。

|分類|hidden_now_because|reveal_trigger|container|
|---|---|---|---|
|must-see-now|主需求常駐|開始|主文|
|next-step-only|尚未選檔|提供錄音|試聽連結及摘要|
|error-only|未失敗|檢查失敗|修正提示|
|on-demand-reference|非當下決策|查參數|說明附件|
|keep-off-first-viewport|大量版本資料|查詢歷史|本機紀錄|

### 專案目錄規劃與前後端模組
```text
ace-music-colab/
  SKILL.md                   宿主選擇與操作指令
  references/                連線、生成規則與驗證紀錄
  scripts/                   遠端 Python 步驟與本機傳檔
  schemas/skill-contract.json 輸入、輸出與驗收
  assets/evals/              可重跑案例
docs/                        雙版本規格與開發順序
tests/                       離線測試
```
使用小寫英文檔名，按執行所在環境分工。對話為前端，Colab 為運算端，本機只負責參數、傳檔和驗證。

### 模組架構圖（SVG）
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 124" role="img" aria-label="對話透過 MCP 控制 Colab，音樂直接回存本機">
<rect width="640" height="124" fill="#f4f8fa"/><path d="M144 36H480l-9 -6m9 6-9 6M480 86H144l9 -6m-9 6 9 6" stroke="#007566" fill="none" stroke-width="2"/>
<g fill="#153049" font-size="16" text-anchor="middle"><text x="78" y="40">Codex 對話</text><text x="314" y="26">MCP 指令</text><text x="550" y="40">Colab</text><text x="550" y="90">ACE Music</text><text x="313" y="75">HTTPS 音檔</text><text x="78" y="90">本機驗證</text></g></svg>
```
### 使用流程、功能清單與核心資料模型
|物件／鍵|建立與讀取|更新與刪除|保存規則|
|---|---|---|---|
|請求 job_id|每次新版本獨立，按 ID 讀|送出前可改，送出後新建，依指示移除|本機工作目錄保存，歌詞視為私人資料|
|連線 session|建立專屬識別碼|逾時重接，結束只關自己的|憑證只留記憶體|
|作品 song_id|從曲庫查驗，按版本及時間找|重做另存，刪除需明確指示|遠端曲庫隨機器消失|
|音檔與摘要 SHA-256|本機驗證後才列出|另存新檔，使用者決定移除|保留已交付檔，清除傳輸暫存|

### State 管理與持久化、狀態機
草稿以 UTF-8 JSON 保存在工作區，可重新開啟。需續接時保存機器與 session 名稱、步驟、executionId、原程式及參數版本，排除權杖。依上表從 empty 到 resolved，任一步可進 blocked。已完成階段依查驗結果跳過。重啟前先核對現有成品與曲庫，發現不同內容使用相同識別碼就停止，重新開始使用新 ID。

### API 設計、UI 元件、事件與 API Mapping
|對話元件／事件|呼叫與回應|驗收|
|---|---|---|
|摘要確認／approve|list_runtimes、list_runtime_specs → runtimeSpec；需要時 create_runtime|規格符合授權|
|進度／start|create_session → name；execute_code(session, executionId, code) → stdout、executionError|逐步判斷錯誤、截斷及完成標誌|
|錄音預覽／upload|本機先試聽並核對格式，get_runtime 後 PUT /api/contents/{path}|遠端摘要相同|
|試聽／retrieve|GET /files/{path}，回傳二進位音檔|本機摘要、解碼與時長通過|
|收尾／close|delete_session；獲明確授權才對指定機器 delete_runtime|確認資源狀態|

請求範例 `{"mode":"generate","description":"Soft instrumental piano","duration":30,"seed":42}`。回應提供狀態、檔案、時長、位元組數與摘要。翻唱須先備妥 SheetSage2、MERT-v2-FullSong 與 .venv，確認服務啟用轉譜後才傳送已核對來源，重做需來源歌曲與有效切點。完整欄位限制由技能執行檔驗證。

### G3M、非功能需求與通知
目標為交付可播放檔案。三個追蹤指標為每工作實際提交次數、雲端至本機摘要相符率、音檔可解碼率。單次驗收要求 1 次提交與兩項全部相符。以 job_id 串連耗時、機型、階段及失敗類型，不記憑證或歌詞。長工作在同一 session 串行，宿主文字支援時採 Streaming，MCP 只回傳文字結果，依階段通知，不承諾逐秒播音。取消先辨識本工作，停止送新指令，核對服務狀態；關閉 session 後仍可能有分離的服務。

### UI 設計、風格與色彩策略
沿用對話視窗。示意以霧白底、深藍文字、青綠強調操作。實際顏色由宿主決定。單一主操作為試聽，未完成時改顯示當前動作。SVG 維持比例，無圖片編輯。重新開始建立新版本。

### 主要畫面示意（SVG）
```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 480 116" role="img" aria-label="交付範例">
<rect width="480" height="116" rx="12" fill="#f4f8fa"/><g fill="#153049" font-size="17"><text x="22" y="34">雨夜鋼琴　配樂</text><text x="22" y="69">已存到本機，長度 30 秒</text></g><rect x="338" y="36" width="114" height="42" rx="10" fill="#007566"/><text x="395" y="63" fill="white" text-anchor="middle">試聽</text></svg>
```

### 錯誤處理、回退策略、可觀測性與 Edge / Abuse cases
- DEADLINE_EXCEEDED 或 UNAVAILABLE 時以原 session、原 executionId、相同程式重接。成功後禁止重送。ABORTED 查 GPU 與曲庫，NOT_FOUND 檢查機器。配額不足時退避，超過上限即提示，無自動升級。
- 遇到 404 重新取連線資訊再試一次。摘要不符保留遠端，清除未驗證的本機暫存。缺權限、拒絕上傳或來源不明時停在草稿。
- 路徑穿越、惡意檔名、指令型歌詞均視為資料。限制格式、大小和存取範圍；同一工作若已送出，回查結果。無其他背景排程，重試用盡時對話回報失敗與可恢復步驟。

### 驗收條件、測試案例與風險
|Given|When|Then|
|---|---|---|
|已核准單首 T4|執行文字配樂|音檔可解碼、摘要一致，取回後釋放該機器|
|未授權參考檔|要求翻唱|顯示試聽，零上傳|
|合法錄音且已同意|翻唱|命令只引用已驗證檔案|
|切點位於原曲中間|重做|保留前段，另存新檔；切點超界拒絕|
|已送出但回應丟失|再連線|重接原請求，禁止另送一首|
|報成功但檔案損壞|交付檢查|拒絕完成聲明|

2026-12-13 以 v0.1.1 測試標準 T4，vLLM 的 BF16 暖機失敗。2026-12-16 改用 v0.1.2，語言模型自動以 FP16 執行，T4 完成暖機並生成一首 30 秒配樂，已刪機。FP16 與 BF16 的聽感差異、實際翻唱與前段聽感保留仍待另行驗證。模型生成品質、歌詞忠實度、精準秒數及未測裝置的相容性需另行判斷。
