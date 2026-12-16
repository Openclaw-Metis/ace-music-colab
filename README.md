# ACE Music × Google Colab MCP

在 Codex 對話中用 [ACE Music](https://acemusic.ai) V1 Flash 製作配樂或歌曲。技能透過 Google Colab MCP 在 **NVIDIA T4** 上執行推論，把音檔下載到本機，再核對 SHA-256 並完整解碼。

這是獨立的社群專案，搭配 [ACE Music V1 Flash](https://github.com/ACE-Music/ACE-Music-V1-Flash) `v0.1.2` 使用。模型、CLI 與雲端算力均由使用者自己的環境提供。

## 試聽範例

**Taipei Rain · 29.96 秒 · 48 kHz 雙聲道**

[下載 MP3 · 320 kbps](https://github.com/Openclaw-Metis/ace-music-colab/raw/refs/heads/main/Taipei-Rain.mp3)　｜　[下載 FLAC · 無損原檔](https://github.com/Openclaw-Metis/ace-music-colab/raw/refs/heads/main/Taipei-Rain.flac)

以午夜台北的雨街、鋼琴、低音提琴和鼓刷為提示，在 L4 生成一首 AI 配樂。MP3 由同一份 FLAC 在本機轉出。兩個檔案都已通過解碼及格式檢查。

## 快速開始

1. 在本機準備 Python 3.11 以上、FFmpeg 與 ffprobe，確認可從終端執行。
2. 在 Codex 連接 Google Colab MCP。宿主需能管理 runtime 與 session、執行 Python、取得短效連線資訊，並支援隱藏輸入及 HTTPS 傳檔。
3. 下載專案並在 Codex 開啟專案根目錄。可直接引用 [SKILL.md](ace-music-colab/SKILL.md)，無須全域安裝。

```sh
git clone https://github.com/Openclaw-Metis/ace-music-colab.git
cd ace-music-colab
```

把這段話貼給 Codex 即可開始。

```text
請讀取並使用 ./ace-music-colab/SKILL.md，透過 Google Colab MCP 製作一首
30 秒的雨夜鋼琴配樂，無人聲。保留 FLAC，再轉出 320 kbps MP3。
先確認標準 T4 是否可用，等我同意使用額度再開機。回存並驗證後，
請刪除這次專為製歌建立的機器。
```

**費用與保留期限**　T4 可能消耗 Colab 運算點數。標準 T4 不可用時，技能會停止選機，不自動改用 L4 或 A100。刪除機器後，遠端曲庫也會消失。若打算接著重做同一首曲子，請事先指定保留原機，並留意持續使用的成本。

## 支援範圍

| 需求 | 怎麼說 | 驗證與限制 |
|---|---|---|
| 文字配樂 | 「做一首 30 秒的爵士華爾滋。」 | 已在標準 T4（2026-12-16）與 L4 完成生成及遠端驗音；L4 另完成下載回本機 |
| 歌詞演唱 | 「用我附的繁中歌詞，木吉他伴奏，輸出 MP3。」 | 歌詞以 UTF-8 傳入。已測試組參數，未實測演唱 |
| 參考翻唱 | 「把錄音改編成爵士，先讓我試聽來源。」 | 上傳前核對授權、摘要及轉譜環境。需自行備妥 SheetSage2、MERT-v2-FullSong 與相應的 Python 環境 |
| 重做後段 | 「保留前 18 秒，從該處重寫至結尾。」 | 需要同機曲庫、完整歌曲 ID。會重寫至曲尾，無法只改中間一小段 |
| 中斷取回 | 「延續上次工作，只重試下載。」 | 需要原工作紀錄及仍存在的雲端音檔 |

ACE Music 從 v0.1.2 起在算力版本低於 8.0 的 GPU 上自動改用 FP16，標準 T4（算力 7.5）因此可以暖機並生成。2026-12-16 實測一首 30 秒配樂，服務首次啟動約 15 分鐘，生成約 43 秒。FP16 與 BF16 的聽感差異尚未比較。詳見[實測紀錄](ace-music-colab/references/readiness_report.md)。

## 安全與測試

只上傳有權使用、同意送往 Colab 的素材。工作紀錄、歌詞、錄音及代理權杖請保留在私人環境。技能透過 Colab 官方代理取回檔案，無須公開網址或掛載 Google Drive。

以下命令在專案根目錄執行，均不建立雲端機器。完整離線測試需要 FFmpeg 和 ffprobe。

```sh
python -B -m unittest discover -s tests -v
python -B ace-music-colab/scripts/transfer.py inspect Taipei-Rain.mp3
```

## 文件

- [製歌參數與輸入範例](ace-music-colab/references/music.md) · [MCP 執行與恢復手冊](ace-music-colab/references/mcp.md)
- [技術規格](docs/01-technical.md) · [白話說明](docs/02-guide.md) · [分階段開發計畫](docs/03-stages.md)
- [驗證摘要與音檔校驗值](docs/verification.json)

## 上游與授權

本倉庫只提供技能、輔助程式、文件、測試和示範音檔。上游 [ACE Music](https://acemusic.ai) 的[程式碼授權](https://github.com/ACE-Music/ACE-Music-V1-Flash/blob/main/LICENSE)與[模型社群授權](https://huggingface.co/ACE-Music/ACE-Music-V1-Flash/blob/main/LICENSE)分別適用於各自的內容。使用或部署前請查閱相關條款。
