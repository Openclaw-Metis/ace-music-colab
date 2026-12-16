# 在 Codex 使用 Google Colab MCP

依 2026-12-13 與 2026-12-16 已連接 Google Colab MCP 的工具說明及 L4、標準 T4 實測整理。先以宿主查可用工具與 schema。本文用工具尾名，Codex 可見的名稱可能帶 mcp__codex_apps__google_colab_ 前綴。只接受該連接器，不以第三方端點替代。指令分次送出，每次等待結果，執行中的同一 session 不併送。

## 1. 授權與選機
核對資料去向、成本、曲數與回收選項。主機需本機 Python 3.11+、可信任的 ffprobe 和 ffmpeg、可隱藏輸入的終端及 HTTPS 傳檔權限。先在本機讀入 scripts/colab_job.py 的 validate 檢查請求，避免花費額度才發現輸入錯誤。僅傳本次必要資料。保留程式與 JSON 的邊界，所有使用者字串經 JSON 序列化，禁止插入命令。

- [Google 說明](https://developers.google.com/health-ai-developer-foundations/faqs)列出免費層可提供 T4，實際資源隨供應變動。[Colab FAQ](https://research.google.com/colaboratory/faq.html?hl=en)說明付費方案依運算點數使用資源。eligible 只代表可申請，這版 MCP 不能鎖定免費層或證明扣點率為零。要求零扣點且無法確認時，停在 create_runtime 前。
- list_runtimes({}) 只擷取 name、runtimeSpec。原曲優先找原機、原 root。先評估既有工作，不搶占使用中裝置。只有無合適機器且已授權時，才用 list_runtime_specs({}) 取 eligible 為 true 的完整 key。
- 新工作預設選 NVIDIA T4 標準版。優先使用已核准且符合此規格的閒置機器。若需要新機，將 list_runtime_specs 回應中的 runtimeSpecs 傳入本機 colab_job.default_runtime_spec，僅採其回傳的完整 key。若回報 standard_t4_unavailable，停止選機，禁止依清單順序自動換機。重接或重做時優先確認原曲庫所在的機器。
- create_runtime({runtime:{runtimeSpec:key},requestId:uuid4})。可自訂唯一 runtimeId。逾時重用完全相同請求。FAILED_PRECONDITION 回報容量或配額，保持原預算。機器名稱取回應 name。
- create_session({parent:runtimeName,sessionId:ownId})，以小寫字母起頭，自訂本工作專屬 ID。保留回應 name。既有狀態只重用自己開的 session。
- execute_code({session:name,executionId:uuid4,code:pythonText})。使用 UUID v4，每個新步驟不同。只傳 session，不傳 runtime。成功須核對 executionError、outputTruncated、stdout、result 及下一步檢查。不要把連線物件、環境或原始日誌印出。

## 2. 載入及準備
先讀取技能內的 scripts/colab_job.py 全文，當作 code 傳入一次，只定義函式。後續在同一 kernel 依順序執行下列各段。請求資料 job 必須由宿主將物件序列化成合法 JSON，再將那份 JSON 字串序列化一次，組合為 Python 的 job=json.loads(字串常值)。不可將使用者原文當 Python 執行。下例只有可信任的固定測試資料。

```python
print(probe())
```

先核對機型、可用顯存、磁碟、驅動和算力版本。技能的自動準備採保守門檻 14,000 MiB 可用顯存、40 GiB 空間和 compute capability ≥ 7.5，並非官方最低需求。7.5 是 vLLM 0.34.0 的下限，涵蓋 Turing（T4）；V100 的 7.0 仍不支援。ACE Music 0.1.1 在 T4 因 BF16 暖機失敗；0.1.2 起在算力低於 8.0 時改用 FP16（可用 ACEMUSIC_VLLM_DTYPE 覆寫）。2026-12-16 標準 Tesla T4 以 0.1.2 實測成功，服務首次啟動約 876 秒，其中 vLLM 初始化約 531 秒，一首 30 秒配樂約 43 秒。暖機較久，start 會超過單次執行上限，請依第 4 節沿用原 executionId 重接。

```python
studio = Studio.create(authorized=True)
print(str(studio.root), studio.port)
```

只有授權成立才傳 True。記下工作目錄及連接埠，下次重新定義函式後可用 Studio(原目錄, 原埠號) 重接。所有路徑都由程式產生。新機依序逐行執行下列準備動作，各自一個 executionId。

```python
print(studio.install())
print(studio.prepare("setup"))
print(studio.prepare("download"))
```

檢查 hardware 回應 supported 與記憶體建議，若不支援就停。在 [v0.1.2 發行檔](https://github.com/ACE-Music/ACE-Music-V1-Flash/releases/tag/v0.1.2)核對 Linux x86_64 壓縮檔 SHA-256 後才取出 CLI，執行官方 setup 準備獨立環境，再從 Hugging Face 下載模型。來源更新需要重新確認摘要與介面。保留既有工作區時，先查環境、檔案與埠的歸屬，不重裝或覆蓋。

翻唱先執行 print(studio.cover_status())。若為 False，回報缺少 SheetSage2，停在上傳之前。若使用者已有可信任且核准的完整套件，以 studio.cover_status(folder, authorized=True) 指定 /content 之下含 SheetSage2/、MERT-v2-FullSong/、.venv/ 的絕對目錄，取得 True 才繼續。v0.1.1 的 sheetsage2 指令可設定已有資料夾，本技能未自動下載該套件。不要因缺少轉譜能力就假裝用文字重建等同翻唱。

```python
print(studio.start())
```

原服務在用時先用 studio.call("status", ["ps","--json"]) 驗證 host、running、readiness、busy。只在本工作擁有的服務 ready 且閒置時送歌。翻唱另確認 sheetsage2 為 true。新工作使用新的 job_id。下面每段要先取得可用結果再繼續。

```python
job_id = uuid.uuid4().hex
job = {"mode":"generate","description":"Instrumental felt piano, no vocals","duration":30,"seed":42}
print(validate(job), studio.reserve(job_id))
```

## 3. 傳檔及提交
從核准的工作區根目錄啟動傳檔程式，將目的地限制在該工作區內的全新檔案，拒絕符號連結及覆寫。上傳只可指定使用者預覽並允許的單一檔案。傳檔程式的參數格式如下，執行時以絕對路徑代入。使用 subprocess 引數陣列或正確引用的已驗證路徑，避免將未處理的歌名放入 shell。

```text
python -B scripts/transfer.py inspect LOCAL_FILE
python -B scripts/transfer.py put LOCAL_FILE /content/ace-ROOT/JOB/source.wav SHA256 --approved-upload
python -B scripts/transfer.py get LOCAL_NEW_FILE /content/ace-ROOT/JOB/song.flac SHA256
```

- inspect 在本機執行。put 與 get 使用實際格式及目錄。每次傳檔以 tty=true 啟動程式，等到 hidden 提示。以 get_runtime({name:runtimeName}) 取得 connectionInfo，僅在宿主工具內擷取 url、token；用 write_stdin 將 JSON.stringify({url,token}) 加一個 Enter 送入已核對的隱藏輸入，Windows PTY 用回車字元。只輸出狀態及摘要。禁止在工具參數的命令列、工作紀錄、檔案或對話放入真實憑證。沒有私密傳遞能力就停在 RENDERED，保留遠端。
- 使用官方 HTTPS 代理，限定此次 get_runtime 回傳的 *.r.colab.dev，標頭為 X-Colab-Runtime-Proxy-Token。停用轉址。GET /files/ 加無前導斜線的路徑，PUT /api/contents/ 以 JSON 傳檔，大檔每片 8 MiB。只讓傳輸程式處理檔案位元組。禁止用 execute_code 輸出整首歌的 Base64，禁止公開 tunnel、Drive 或外部分享。
- 僅取得此次檔案的上傳同意後才帶 --approved-upload。翻唱 put 前確認新資料夾的 source.副檔名 尚不存在。收到 VERIFY_REMOTE 後執行下列核對。重做改用 print(studio.original(job["song_id"])) 取得原作實長，核對完整識別碼及 at。原曲庫只有下載檔時停止。

```python
source = studio.folder(job_id) / ("source." + job["source_format"])
print(sha(source) == job["source_sha256"])
```

正式生成只送一次。保存尚未取得結果的原 executionId 與原始 code，將有效回應留作下載依據。

```python
receipt = studio.submit(job_id, job, authorized=True)
print(json.dumps(receipt))
```

使用回應 path、sha256 執行 get，對照 seconds、bytes、sha256，核對格式與聲道。輸出完成後保留必要版本資訊。若使用者需要精準切點或風格一致，提供試聽並註明待人工確認。

## 4. 恢復、清理與回滾
- DEADLINE_EXCEEDED、UNAVAILABLE 或 MCP request timed out 可能仍在跑。先按工作紀錄查是否已完成。執行尚未回傳時沿用原 session、原 executionId 與相同 code 重接，已取得成功就不重送。一般執行上限 600 秒，宿主可能較早逾時。重接兩次無結果，先檢查狀態，不建立第二個任務。必要時另開自己的唯讀 session 查該工作檔案，再關閉。
- 同一 executionId 已完成又呼叫可能再跑。若存在 submitted.json，優先以 studio.receipt(job_id) 查結果，暫無 result.json 時用 ps 與原曲庫查證。服務啟動逾時後用 ps 查 ready 與埠號，不再開服務。ABORTED 表示核心可能重啟，先讀回資料與排查資源；NOT_FOUND 重列機器。RESOURCE_EXHAUSTED 依 2、4、8 秒退避，耗盡就回報。
- HTTP 404 僅重新取得短效憑證一次。校驗失敗保留雲端，重新下載到新檔案，禁止重生成。對結果有疑義只顯示階段及脫敏錯誤。私人資料可能留在 submitted.json、CLI 日誌、歌詞檔與曲庫；依工作約定保留或清除，主機釋放後無法復原。
- 確認本服務埠及擁有關係後執行 print(studio.stop())，delete_session({name}) 只關自己開的核心。取消時檢查分離的服務是否仍在工作。只有明確授權才 delete_runtime({name})，先排除其他人的工作與未回存資料，再用 list_runtimes 確認。未授權時保留機器並提醒費用。回滾時保留舊檔案與已驗證成品，放棄新版本。
