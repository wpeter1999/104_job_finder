# 104 Job Finder

自動化從 104 人力銀行爬取 PHP 工程師職缺，使用 AI 評分並透過 Telegram 推送。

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

## License

MIT

---

最後更新：2026-06-29
