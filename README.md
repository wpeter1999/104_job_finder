# 104 Job Finder

自動化從 104 人力銀行爬取 PHP 工程師職缺，使用 AI 評分並透過 Telegram 推送。

> ⚠️ **注意**：這是一個個人使用的小工具，許多設定（如搜尋地區、關鍵字、AI 模型等）都是直接寫死在程式碼中的。如果你想使用，需要根據自己的需求修改相關設定。

## 功能特色

- 🔍 **智能爬蟲**：自動爬取 7 個地區的 PHP 職缺（台中、新竹縣、高雄、台南、南投、桃園、嘉義）
- 🎯 **匹配度評分**：根據技能、經驗、薪資自動評分並排序
- 📱 **Telegram 推送**：每日自動推送，支援 emoji 和超連結
- 🔥 **Firebase 去重**：記錄已看過的職缺，避免重複推送
- 🤖 **AI 總結**：使用 Claude 生成職缺報告
- 📄 **多頁爬取**：自動翻頁直到找到足夠職缺

## 快速開始

### 1. 安裝依賴

```bash
pip install -r requirements.txt
```

### 2. 配置環境變數

複製 `.env.example` 為 `.env`，填入：

```bash
# OpenRouter API
OPENROUTER_API_KEY=your_api_key
OPENROUTER_BASE_URL=https://api.jiu96.com/v1

# Telegram
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id

# Firebase
FIREBASE_CREDENTIALS_PATH=./firebase-credentials.json
FIREBASE_DATABASE_ID=default
```

### 3. 執行

```bash
python main.py
```

## 搜尋條件

- **地區**：台中市、新竹縣、高雄市、台南市、南投縣、桃園市、嘉義縣
- **關鍵字**：PHP 工程師
- **最低薪資**：40,000 元
- **排除公司**：3 家

## 匹配度評分規則

| 條件 | 分數 |
|------|------|
| PHP | +25 |
| 後端職位 | +20 |
| Laravel | +15 |
| 高薪資 (>=60k) | +15 |
| 資深職位 | +10 |
| Golang | +10 |
| 遠端工作 | +5 |

職缺按匹配度排序，每個地區最多推薦 20 個。

## 部署到 Modal

### 1. 安裝 Modal

```bash
pip install modal
modal token new
```

### 2. 建立 Secret

訪問 https://modal.com/secrets，建立名為 `job-finder-secrets` 的 Secret，添加所有環境變數。

### 3. 部署

```bash
modal deploy modal_app.py
```

詳細步驟請參考 [MODAL_DEPLOY.md](MODAL_DEPLOY.md)。

## 專案結構

```
104_job_finder/
├── main.py                 # 主程式
├── modal_app.py           # Modal 部署腳本
├── config/
│   └── user_profile.py    # 用戶配置
├── src/
│   ├── scraper/          # 爬蟲模組
│   ├── ai/               # AI 匹配與總結
│   ├── notification/     # Telegram 推送
│   ├── storage/          # Firebase 儲存
│   └── utils/            # 工具函數
└── docs/                 # 文檔
```

## 客製化說明

此專案是個人使用的小工具，以下設定是寫死在程式碼中的，如需修改請直接編輯對應檔案：

### 搜尋條件
- **檔案**：[config/user_profile.py](config/user_profile.py)
- **可修改**：
  - 搜尋地區（預設：台中、新竹縣、高雄、台南、南投、桃園、嘉義）
  - 搜尋關鍵字（預設：PHP）
  - 每個地區的目標職缺數量（預設：15）

### AI 模型
- **檔案**：[src/ai/matcher.py](src/ai/matcher.py)
- **當前模型**：`claude-sonnet-4-6`
- **說明**：此模型名稱是針對特定 API 提供商（api.jiu96.com）設定的，如果你使用官方 OpenRouter，需要改為 `anthropic/claude-3.5-sonnet` 或其他支援的模型

### 排程時間
- **檔案**：[modal_app.py](modal_app.py)
- **當前設定**：每天早上 8:00（台北時間）
- **Cron 表達式**：`0 0 * * *`（UTC 0:00 = 台北 8:00）

### 匹配度權重
- **檔案**：[src/ai/matcher.py](src/ai/matcher.py)
- **當前權重**：技能 40%、薪資 30%、經驗 20%、其他 10%

## License

MIT

---

最後更新：2026-06-29
