# 104 Job Finder

自動化從 104 人力銀行爬取 PHP 工程師職缺，使用 AI 評分並透過 Telegram 推送。

> ⚠️ **注意**：雖然大部分設定都可以透過環境變數配置，但地區代碼、URL 結構等仍需要了解 104 人力銀行的規則才能正確設定。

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

所有配置項目都可以透過環境變數設定，請參考 [.env.example](.env.example) 查看完整配置選項。

### 主要配置項目

#### 搜尋條件
- `JOB_KEYWORDS`: 搜尋關鍵字（逗號分隔，預設：`PHP,Laravel,Golang,Backend`）
- `MIN_SALARY`: 最低薪資（預設：`40000`）
- `EXCLUDE_COMPANIES`: 排除公司代碼（逗號分隔）
- `TARGET_JOBS_PER_REGION`: 每個地區的目標職缺數量（預設：`15`）
- `MAX_JOBS_PER_REGION`: 每個地區的最大職缺數量（預設：`20`）

#### AI 模型
- `AI_MODEL`: AI 模型名稱（預設：`claude-sonnet-4-6`）
- `OPENROUTER_API_KEY`: OpenRouter API Key
- `OPENROUTER_BASE_URL`: API 基礎 URL

**注意**：模型名稱需要根據你的 API 提供商調整：
- 官方 OpenRouter: `anthropic/claude-3.5-sonnet`
- 第三方轉接站: `claude-sonnet-4-6`, `claude-opus-4-8` 等

#### 排程時間
- `SCHEDULE_CRON`: Cron 表達式（預設：`0 0 * * *` = 每天 UTC 0:00 = 台北 8:00）
- `MODAL_TIMEOUT`: 執行超時時間（秒，預設：`1800`）
- `MODAL_CPU`: CPU 核心數（預設：`2`）
- `MODAL_MEMORY`: 記憶體大小（MB，預設：`2048`）

#### 匹配度權重
所有評分權重都可以透過環境變數調整，例如：
- `SCORE_PHP_SKILL`: PHP 技能評分（預設：`25`）
- `SCORE_LARAVEL_SKILL`: Laravel 框架評分（預設：`15`）
- `SCORE_BACKEND_POSITION`: 後端職位評分（預設：`20`）
- 更多權重配置請參考 [.env.example](.env.example)

#### 用戶背景
- `USER_EXPERIENCE_YEARS`: 工作經驗年數（預設：`3.5`）
- `USER_PRIMARY_SKILLS`: 主要技能（逗號分隔）
- `USER_SECONDARY_SKILLS`: 次要技能（逗號分隔）
- `USER_PREFERRED_POSITIONS`: 偏好職位（逗號分隔）

### 修改地區設定

如果要修改搜尋地區，需要編輯 [config/settings.py](config/settings.py) 中的 `REGION_CODES` 字典。地區代碼可以從 104 人力銀行的 URL 中找到。

## License

MIT

---

最後更新：2026-06-29
