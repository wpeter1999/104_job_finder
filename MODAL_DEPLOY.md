# 🚀 Modal 部署指南 - 快速版

## 一、安裝並登入 Modal

```bash
# 1. 安裝 Modal
pip install modal

# 2. 登入（會開啟瀏覽器）
modal token new
```

---

## 二、在 Modal Dashboard 建立 Secret

1. 訪問：https://modal.com/secrets
2. 點擊 **"New secret"** → 選擇 **"Custom"**
3. Secret 名稱：`job-finder-secrets`
4. 添加以下 6 個環境變數：

| Key | Value | 從哪裡取得 |
|-----|-------|-----------|
| `OPENROUTER_API_KEY` | `sk-8b6b...` | 你的 `.env` 檔案 |
| `OPENROUTER_BASE_URL` | `https://api.jiu96.com/v1` | 你的 `.env` 檔案 |
| `TELEGRAM_BOT_TOKEN` | `8661338371:...` | 你的 `.env` 檔案 |
| `TELEGRAM_CHAT_ID` | `5315318506` | 你的 `.env` 檔案 |
| `FIREBASE_CREDENTIALS_JSON` | `{"type":"service_account",...}` | **整個** `firebase-credentials.json` 內容 |
| `FIREBASE_DATABASE_ID` | `default` | 你的 `.env` 檔案 |

**重要**：`FIREBASE_CREDENTIALS_JSON` 要複製整個 JSON 檔案的內容（包含最外層的 `{` 和 `}`）

5. 點擊 **"Create"** 儲存

---

## 三、部署到 Modal

```bash
cd e:/web_project/104_job_finder
modal deploy modal_app.py
```

你會看到：
```
✓ Initialized. View run at https://modal.com/apps/...
✓ Created function scheduled_job_finder
✓ App deployed! 🎉
```

---

## 四、驗證部署

### 方法 1：查看 Modal Dashboard

訪問：https://modal.com/apps

你應該看到：
- **應用名稱**：`104-job-finder`
- **排程**：`0 0 * * *`（每天 UTC 0:00 = 台灣 8:00）
- **狀態**：Active ✅

### 方法 2：手動測試執行

```bash
modal run modal_app.py
```

或在 Modal Dashboard 點擊 **"Run"** 按鈕。

如果成功，你會在 Telegram 收到職缺推送！

---

## 五、時間設定說明

**重要**：Modal 使用 UTC 時間

| 台灣時間 (UTC+8) | UTC 時間 | Cron 表達式 |
|-----------------|---------|------------|
| 早上 8:00 | 0:00 | `0 0 * * *` ✅ (預設) |
| 早上 9:00 | 1:00 | `0 1 * * *` |
| 晚上 8:00 | 12:00 | `0 12 * * *` |

**目前設定**：每天台灣時間早上 8:00 執行

---

## 六、修改執行時間（可選）

編輯 `modal_app.py` 第 20 行：

```python
schedule=modal.Cron("0 0 * * *"),  # 改這裡
```

然後重新部署：
```bash
modal deploy modal_app.py
```

---

## 🎉 完成！

部署完成後：
- ✅ 每天早上 8:00 自動執行
- ✅ 自動爬取 5 個地區的職缺
- ✅ 自動推送到你的 Telegram
- ✅ 完全雲端運行，不需要本地電腦開機

**第二天早上 8:00 檢查 Telegram 是否收到推送！** 📱

---

## 📊 監控與管理

### 查看執行日誌
https://modal.com/apps → 點擊應用 → **"Runs"**

### 暫停自動執行
Dashboard → 應用 → **"Pause schedule"**

### 恢復自動執行
Dashboard → 應用 → **"Resume schedule"**

---

## ❓ 常見問題

**Q: 如何確認已經部署成功？**
A: 在 Modal Dashboard 看到應用狀態為 "Active"，且有 schedule 設定。

**Q: 如何測試是否正常運作？**
A: 執行 `modal run modal_app.py` 手動觸發，檢查 Telegram 是否收到訊息。

**Q: Firebase 憑證要怎麼複製？**
A: 用文字編輯器打開 `firebase-credentials.json`，全選複製整個內容（包含 `{` 和 `}`）。

**Q: 需要付費嗎？**
A: Modal 有免費額度，每月約 30 小時運行時間。每天執行 5 分鐘 = 每月 2.5 小時，在免費額度內。

---

最後更新：2026-06-28
