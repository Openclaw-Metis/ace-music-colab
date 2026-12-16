# 驗證紀錄
技能版本 0.1.0，檢查日期 2026-12-13。範圍為 GitHub 原始碼與範例，不包含全域安裝、技能登錄或服務部署。

## 行為要求、安全與常見錯誤
- 在 Windows Python 3.13.15 執行 `python -B -m unittest discover -s tests -v`，初次修正測試中的 Linux 路徑模擬，以及 Windows 以 rename 保證不覆寫後，補上使用者授權、元件檢查與格式案例後共 18 項通過。
- 使用 Google Colab MCP 單一 L4，Python 3.13.18，ACE Music 0.1.1，vLLM 0.34.0、PyTorch、BF16。官方發行檔摘要核對成功。實際使用 setup 與 download 下載 10,554,616,846 bytes 模型，服務首次啟動約 296 秒。安裝與下載先用相同 CLI 指令分別執行，後續由技能的 Studio 接手啟動、生成、查核及停止。
- 一首文字配樂，種子 42，目標 30 秒，實長 29.96 秒，FLAC 48000 Hz 雙聲道、5,293,462 bytes。兩端 SHA-256 同為 3b120db39e23ca9c0d9ee6aa1e317d5d45563e4279e6b0f2b60b46c2b1211dd5。兩個自建 session 已關閉，專用 L4 已刪除並重新列舉確認。
- 目標正反例及失敗路徑驗證依 assets/evals 的案例及工作區 tests。未使用外部模型做觸發 benchmark。歌詞演唱、參考翻唱、後段重做皆未進行實機生成。官方 sheetsage2 --json 在新環境回傳 ready=false，翻唱需額外備妥轉譜環境。
- 實測後補上 ps、準備狀態、轉譜能力與原作狀態的檢查，並調整 Windows 落檔方式。追加邏輯採離線驗證，未重開雲端機器。

- MP3 由同一份 FLAC 在本機以 FFmpeg libmp3lame 320 kbps 轉出。transfer.py inspect 完整解碼兩檔，ffprobe 核對位元率。MP3 為 1,201,027 bytes，SHA-256 為 ee5f166737dbad7892ba6afe97324a17464d099c198f74374ecdb0d82ba20828。
- 驗證範圍從 0 個技能檔案增為 10 個，含測試案例及維護紀錄。沒有與舊版配對比較，也沒有評估創作聽感。

## 標準 T4 相容性驗證　2026-12-13
本次僅允許一台 SHAPE_STANDARD 的 T4，最多試作一首，完成或失敗即刪除。原有門檻會提前擋下 7.5，為實測上游，僅在獨立測試工作目錄直接建立 Studio 實例，工作區的 create 檢查與預設均保留。

- 透過 Colab MCP 取得 Tesla T4，驅動 580.82.07，初始可用顯存 14,913 MiB。驗證 ACE Music 0.1.1 發行檔後，hardware --json 建議 lm-int8 與 vLLM，依據為估算。
- setup 約 135 秒，download 約 231 秒，兩者都成功。服務啟動約 107 秒後失敗。遠端 lm.log 顯示 BF16 至少需要算力版本 8.0，實機為 7.5。已核對安裝版 acemusic/backend/pytorch/lm.py 的 INT8 權重仍使用 bfloat16。這次無法進入可生成狀態。
- 送出使用者歌曲 0 首，無成品。三個專用 session 已關閉，delete_runtime 後以 list_runtimes 確認已移除。未改用其他 GPU，未獲扣點明細。未驗證 FP16 或其他後端。
- 一般製作保留原選機門檻。回滾本次說明修訂不影響原 Python 路徑。該次相容性測試後技能檔案總數維持 10 個。

## GitHub 原始碼公開檢查
2026-12-13 將新工作預設機型明訂為標準 L4，缺少該規格就停止。未再次啟動 GPU。本機重新執行 `python -B -m unittest discover -s tests -v`，20 項通過，包括標準 L4 選機及不可用時不自動升級。公開版新增發布規則後，共 11 個技能檔案。SkillOps 的 revise 檢查通過。首次 publish 檢查指出缺少發布規則，補上範例範圍、隱私與回滾規範後，重新執行 `python -B release_gate.py ace-music-colab --stage publish --json` 通過。權限聲明提醒如下。

## 格式、引用與回滾
實際執行 `python -B stage_gate.py ace-music-colab --stage create --require-security --json`，以本機維護工具的 scripts 目錄定位 stage_gate.py。初次指出兩個用途不明的連結，補足使用時機後通過。安全檢查有一項權限宣告提醒。技能正文說明檔案、網路及子程序範圍，未在 frontmatter 預先放行工具，仍依宿主授權執行。未執行付費 benchmark。

維護時重跑 SkillOps stage_gate.py 的 create 與安全檢查，外部稽核器僅供維護。回滾只需停止引用此資料夾。已交付的音檔與原作應分開保留。

## 標準 T4 預設化驗證　2026-12-16
上游 ACE Music v0.1.2（2026-12-13 發行）在算力版本低於 8.0 的 CUDA 裝置上將語言模型改為 FP16，並註明 vLLM 0.34.0 的下限為 7.5。本次將技能釘選的發行檔改為 v0.1.2，選機門檻由 8.0 降為 7.5，再以修改後的 colab_job.py 實測。

- 透過 Colab MCP（Pro 方案）建立一台 SHAPE_STANDARD 的 Tesla T4，驅動 580.82.07，可用顯存 14,913 MiB，磁碟 235 GiB。v0.1.2 Linux x86_64 壓縮檔 4,625,975 bytes，SHA-256 為 6e7826040cf6b85bb810f7f261d9a38a6b4dfa59ba76ff07538d1d09a931f714，由技能下載後比對通過。原程式只讀前 4,600,000 bytes，已放寬為 6,000,000。
- hardware --json 建議 vLLM、lm-int8、16 GB 級設定，依據仍為估算。setup 約 95 秒，download 約 184 秒，均成功。
- 服務啟動約 876 秒，超過單次執行上限，沿用原 executionId 重接後取得結果。lm.log 顯示 dtype=torch.float16；vLLM 引擎初始化約 531 秒，含 Triton 為 sm_75 編譯核心。FlashAttention 2 不支援 7.5，vLLM 自動改用其他注意力實作，未影響啟動。
- 一首文字配樂，種子 42，目標 30 秒，生成約 42.7 秒，音樂 token 約 60 tok/s。FLAC 48000 Hz 雙聲道、30.0 秒、5,620,836 bytes，遠端 ffmpeg 完整解碼通過，SHA-256 為 4dc2854de65cfb6c877aa0ef4a4c395e65417a0b80c1b592637fbbbf4f6cdea6。生成後顯存使用 13,389 / 15,360 MiB。
- 本次未下載回本機，未試聽，未比較 FP16 與 BF16。未測翻唱、重做與歌詞演唱。服務已停止，自建 session 已關閉，delete_runtime 後以 list_runtimes 確認已移除。未取得扣點明細。
- 預設機型改為標準 T4，缺少該規格時停止並回報 standard_t4_unavailable，不自動改用 L4 或 A100。本機 `python -B -m unittest discover -s tests -v` 20 項通過，含標準 T4 選機、7.0 拒絕與 7.5 放行。
