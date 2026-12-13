# 規格整理 v 1.2.0
## Codex / Claude Code 分階段開發計畫

以下各段以工作區根目錄為起點。可單獨貼入對應宿主。既有成果先驗證差異，避免重建或覆寫。

### Stage 0　建立輸入與目錄
目標為建立輸入與目錄。前提為空白工作區或已備份的技能。風險與回滾方式為名稱衝突就保留舊目錄，移除本次新增的空骨架。

**Codex Instructions**
```text
直接貼給 Codex，在工作區根目錄執行第 0 階段。前提為空白工作區或已備份的技能。
僅處理ace-music-colab/SKILL.md、ace-music-colab/schemas/skill-contract.json、ace-music-colab/skill_lifecycle.yaml、README.md、tests/。定義 generate、cover、retake 三種輸入與本機輸出。以 JSON 分版本儲存，建立初始範例、標準庫測試與格式檢查。環境不保存秘密，不需 .env 或資料庫遷移。保留無關變更，不發布、不額外啟動雲端工作。
先檢查既有差異，依序修改並驗證。LLM 對話文字支援時用 Streaming，檔案在驗證後提供。
測試採用編譯 Python 原始碼、驗證 JSON，無網路也可讀取範例。DoD 為錯誤輸入在開機前停止，無憑證及模型入庫。
以繁中列出檔案、測試結果、限制及回復點。名稱衝突就保留舊目錄，移除本次新增的空骨架。
```

**Claude Code Instructions**
```text
直接貼給 Claude Code，在工作區根目錄執行第 0 階段。前提為空白工作區或已備份的技能。
僅處理ace-music-colab/SKILL.md、ace-music-colab/schemas/skill-contract.json、ace-music-colab/skill_lifecycle.yaml、README.md、tests/。定義 generate、cover、retake 三種輸入與本機輸出。以 JSON 分版本儲存，建立初始範例、標準庫測試與格式檢查。環境不保存秘密，不需 .env 或資料庫遷移。保留無關變更，不發布、不額外啟動雲端工作。
先列出涉及的檔案與既有行為，再做最小修改。LLM 對話文字支援時用 Streaming，檔案在驗證後提供。
測試採用編譯 Python 原始碼、驗證 JSON，無網路也可讀取範例。DoD 為錯誤輸入在開機前停止，無憑證及模型入庫。
以繁中列出檔案、測試結果、限制及回復點。名稱衝突就保留舊目錄，移除本次新增的空骨架。
```


### Stage 1　跑通單曲與回存
目標為跑通單曲與回存。前提為已連接 Colab MCP，取得指定額度才做實跑。風險與回滾方式為下載中斷只補傳，保留遠端；核對後依授權清理。

**Codex Instructions**
```text
直接貼給 Codex，在工作區根目錄執行第 1 階段。前提為已連接 Colab MCP，取得指定額度才做實跑。
僅處理ace-music-colab/scripts/、ace-music-colab/references/、tests/。先檢查可用機器及 GPU，預設採用標準 L4，固定發行檔摘要。建立單一 session，逐步準備模型、產出並驗證音檔。把執行識別碼留給斷線恢復，敏感連線資訊只經隱藏輸入傳遞。保留無關變更，不發布、不額外啟動雲端工作。
先檢查既有差異，依序修改並驗證。LLM 對話文字支援時用 Streaming，檔案在驗證後提供。
測試採用模擬逾時、404、損壞音訊，獲准才試一首。DoD 為一次提交、可解碼且兩端摘要相符才交付。
以繁中列出檔案、測試結果、限制及回復點。下載中斷只補傳，保留遠端；核對後依授權清理。
```

**Claude Code Instructions**
```text
直接貼給 Claude Code，在工作區根目錄執行第 1 階段。前提為已連接 Colab MCP，取得指定額度才做實跑。
僅處理ace-music-colab/scripts/、ace-music-colab/references/、tests/。先檢查可用機器及 GPU，預設採用標準 L4，固定發行檔摘要。建立單一 session，逐步準備模型、產出並驗證音檔。把執行識別碼留給斷線恢復，敏感連線資訊只經隱藏輸入傳遞。保留無關變更，不發布、不額外啟動雲端工作。
先列出涉及的檔案與既有行為，再做最小修改。LLM 對話文字支援時用 Streaming，檔案在驗證後提供。
測試採用模擬逾時、404、損壞音訊，獲准才試一首。DoD 為一次提交、可解碼且兩端摘要相符才交付。
以繁中列出檔案、測試結果、限制及回復點。下載中斷只補傳，保留遠端；核對後依授權清理。
```


### Stage 2　加入翻唱與後段重做
目標為加入翻唱與後段重做。前提為有可回放的單曲流程。風險與回滾方式為缺少來源時停止，回到已交付版本。

**Codex Instructions**
```text
直接貼給 Codex，在工作區根目錄執行第 2 階段。前提為有可回放的單曲流程。
僅處理ace-music-colab/scripts/、ace-music-colab/SKILL.md、tests/。預覽指定錄音、檢查權利與資料去向後才上傳，核對檔案後組合 --cover。retake 只接受現存來源及曲內切點，為新版本另存。保留無關變更，不發布、不額外啟動雲端工作。
先檢查既有差異，依序修改並驗證。LLM 對話文字支援時用 Streaming，檔案在驗證後提供。
測試採用模擬拒絕上傳、曲庫遺失、切點越界與成功組參數。DoD 為拒絕時零上傳，成功時來源不變，完整說明保留範圍。
以繁中列出檔案、測試結果、限制及回復點。缺少來源時停止，回到已交付版本。
```

**Claude Code Instructions**
```text
直接貼給 Claude Code，在工作區根目錄執行第 2 階段。前提為有可回放的單曲流程。
僅處理ace-music-colab/scripts/、ace-music-colab/SKILL.md、tests/。預覽指定錄音、檢查權利與資料去向後才上傳，核對檔案後組合 --cover。retake 只接受現存來源及曲內切點，為新版本另存。保留無關變更，不發布、不額外啟動雲端工作。
先列出涉及的檔案與既有行為，再做最小修改。LLM 對話文字支援時用 Streaming，檔案在驗證後提供。
測試採用模擬拒絕上傳、曲庫遺失、切點越界與成功組參數。DoD 為拒絕時零上傳，成功時來源不變，完整說明保留範圍。
以繁中列出檔案、測試結果、限制及回復點。缺少來源時停止，回到已交付版本。
```


### Stage 3　補齊整合、回歸與邊界測試
目標為補齊整合、回歸與邊界測試。前提為所有命令路徑已定義。風險與回滾方式為失敗時停用受影響路徑，回復上一版並保留反例。

**Codex Instructions**
```text
直接貼給 Codex，在工作區根目錄執行第 3 階段。前提為所有命令路徑已定義。
僅處理tests/、ace-music-colab/assets/evals/、ace-music-colab/references/readiness_report.md。補正反觸發、授權失敗、重接、傳輸失敗與假成功案例，逐一確認錯誤對應行動。以 SkillOps create 加安全稽核。保留無關變更，不發布、不額外啟動雲端工作。
先檢查既有差異，依序修改並驗證。LLM 對話文字支援時用 Streaming，檔案在驗證後提供。
測試採用python -B -m unittest discover -s tests -v，檢查技能引用和授權邊界。DoD 為全部必要檢查通過，未實測的模型行為明列。
以繁中列出檔案、測試結果、限制及回復點。失敗時停用受影響路徑，回復上一版並保留反例。
```

**Claude Code Instructions**
```text
直接貼給 Claude Code，在工作區根目錄執行第 3 階段。前提為所有命令路徑已定義。
僅處理tests/、ace-music-colab/assets/evals/、ace-music-colab/references/readiness_report.md。補正反觸發、授權失敗、重接、傳輸失敗與假成功案例，逐一確認錯誤對應行動。以 SkillOps create 加安全稽核。保留無關變更，不發布、不額外啟動雲端工作。
先列出涉及的檔案與既有行為，再做最小修改。LLM 對話文字支援時用 Streaming，檔案在驗證後提供。
測試採用python -B -m unittest discover -s tests -v，檢查技能引用和授權邊界。DoD 為全部必要檢查通過，未實測的模型行為明列。
以繁中列出檔案、測試結果、限制及回復點。失敗時停用受影響路徑，回復上一版並保留反例。
```


### Stage 4　交付文件與使用範例
目標為交付文件與使用範例。前提為已取得測試紀錄。風險與回滾方式為若文件過期回復上版說明，暫停對外發布。

**Codex Instructions**
```text
直接貼給 Codex，在工作區根目錄執行第 4 階段。前提為已取得測試紀錄。
僅處理README.md、docs/、ace-music-colab/references/readiness_report.md。對照實際命令更新安裝、操作、回復、費用、相容性、限制和測試證據。只交付本機檔案。保留無關變更，不發布、不額外啟動雲端工作。
先檢查既有差異，依序修改並驗證。LLM 對話文字支援時用 Streaming，檔案在驗證後提供。
測試採用執行白話禁語檢查、解析 SVG、重新執行技能與本機測試。DoD 為三份規格與技能結果一致，檔案可定位且不含機密。
以繁中列出檔案、測試結果、限制及回復點。若文件過期回復上版說明，暫停對外發布。
```

**Claude Code Instructions**
```text
直接貼給 Claude Code，在工作區根目錄執行第 4 階段。前提為已取得測試紀錄。
僅處理README.md、docs/、ace-music-colab/references/readiness_report.md。對照實際命令更新安裝、操作、回復、費用、相容性、限制和測試證據。只交付本機檔案。保留無關變更，不發布、不額外啟動雲端工作。
先列出涉及的檔案與既有行為，再做最小修改。LLM 對話文字支援時用 Streaming，檔案在驗證後提供。
測試採用執行白話禁語檢查、解析 SVG、重新執行技能與本機測試。DoD 為三份規格與技能結果一致，檔案可定位且不含機密。
以繁中列出檔案、測試結果、限制及回復點。若文件過期回復上版說明，暫停對外發布。
```
