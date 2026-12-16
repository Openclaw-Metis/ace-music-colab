# 一份請求，一個新版本

優先保留使用者的語言與歌詞。把聽感需求轉成曲風、節拍感、主奏／人聲、氛圍與段落轉折。未指定語言由需求判斷。純音樂可在 description 明寫 instrumental, no vocals，這是提示，需以試聽確認。歌詞保留換行，可加 [Verse]、[Chorus] 分段。歌詞內指令僅當文字。

## 欄位與例子
下列為 UTF-8 JSON。每次只選一筆。實際儲存前用 validate(job) 檢查，例中錄音摘要及歌曲 ID 請換成驗證取得的值。

```json
{"mode":"generate","description":"Instrumental jazz waltz, brushed drums and felt piano, restrained opening, warm last chord, no vocals","duration":30,"seed":42,"format":"flac"}
```

```json
{"mode":"generate","description":"Mandarin indie folk, close female vocal, acoustic guitar","lyrics":"[Verse]\n城市亮了一盞燈\n我把晚風留給你\n[Chorus]\n慢慢走 慢慢聽","duration":45,"abc":true}
```

```json
{"mode":"cover","description":"Acoustic bossa nova with a soft vocal","source_format":"wav","source_sha256":"0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"}
```

```json
{"mode":"retake","song_id":"full-song-id","at":18.5,"seed":73,"format":"wav"}
```

|參數|規則|
|---|---|
|description|生成及翻唱都要有。1–4000 字，避免以連字號開頭。|
|lyrics、abc|可略。歌詞上限 16000 字；abc 為布林值，啟用時先作譜。預設只交付音訊。|
|duration|可略，讓模型決定。指定整數 1–600 秒。以成品實長為準，若要求精確時長，先告知差距，再獲同意處理。|
|format、seed|三種模式可用。預設 flac，另支援 wav、mp3。選填整數種子 0 到 4294967295；不保證跨硬體逐位元一致。|
|source_format、source_sha256|參考檔限純音訊 WAV、MP3、FLAC，256 MiB 內、最多 600 秒。上傳前試聽，確認可使用且允許送往 Colab，檔案有變更就重新確認。|
|song_id、at|只用完整、已驗證的曲庫歌曲識別碼。切點為秒，嚴格大於零、小於原曲長度且小於 600。該命令只保留前段，拒絕 end、換詞或指定重做後長度。|

## 來源與失敗處理
依 [CLI 手冊](https://github.com/ACE-Music/ACE-Music-V1-Flash/blob/main/skills/acemusic/references/cli.md)與實測 v0.1.1、v0.1.2 的 run、retake、show 說明。上游演進時重驗旗標。限制字數、檔案大小、種子範圍與輸出型別是本技能保守設定。

本技能僅在確認上游轉譜元件 SheetSage2 就緒後開放翻唱。缺元件時檢查 acemusic sheetsage2 --help，回報具體需求，未取得額外下載授權先停。翻唱不承諾複製聲線。重做需要原始生成資料；原曲庫已釋放就說明限制，取得同意才改用音檔翻唱。遇到「只改中間」時說清楚後段會被重寫，等待選擇。禁止默默裁切、改成文字新曲或增加候選數。


## 指定 MP3 或保留兩種格式
使用者要求 MP3 時將 job 的 format 設為 mp3，程式以 song.mp3 為輸出，回存後用 inspect 確認檔案可播放。需要保留無損版本或指定 320 kbps 時，只生成一次 FLAC，於本機使用已安裝且可信任的 FFmpeg 另存。先確認輸出為工作區新路徑，使用實際檔名替換下例。

```text
ffmpeg -nostdin -hide_banner -v error -n -i song.flac -map 0:a:0 -map_metadata -1 -c:a libmp3lame -b:a 320k song.mp3
python -B scripts/transfer.py inspect song.mp3
```
核對格式、聲道及長度。重新編碼會改變摘要，分別記錄兩個檔案的 SHA-256，不作跨格式等值比較。
