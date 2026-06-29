"""
系統配置文件 - 統一管理所有可配置項目
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ============================================================
# 搜尋條件配置
# ============================================================

# 地區代碼對應（已 100% 驗證正確）
REGION_CODES = {
    '6001008000': '台中市',
    '6001006000': '新竹縣',
    '6001016000': '高雄市',
    '6001014000': '台南市',
    '6001011000': '南投縣',
    '6001005000': '桃園市',
    '6001013000': '嘉義縣',
}

# 搜尋關鍵字
KEYWORDS = os.getenv('JOB_KEYWORDS', 'PHP,Laravel,Golang,Backend').split(',')

# 最低薪資
MIN_SALARY = int(os.getenv('MIN_SALARY', '40000'))

# 排除公司（用逗號分隔）
EXCLUDE_COMPANIES = os.getenv('EXCLUDE_COMPANIES', '1a2x6bkvgc,1a2x6bl6l6,7soj14w').split(',')

# 每個地區的目標職缺數量
TARGET_JOBS_PER_REGION = int(os.getenv('TARGET_JOBS_PER_REGION', '15'))
MAX_JOBS_PER_REGION = int(os.getenv('MAX_JOBS_PER_REGION', '20'))

# 最大重試次數
MAX_RETRY_ATTEMPTS = int(os.getenv('RETRY_ATTEMPTS', '3'))

# ============================================================
# AI 配置
# ============================================================

# AI 模型名稱
AI_MODEL = os.getenv('AI_MODEL', 'claude-sonnet-4-6')

# AI API 配置
OPENROUTER_API_KEY = os.getenv('OPENROUTER_API_KEY')
OPENROUTER_BASE_URL = os.getenv('OPENROUTER_BASE_URL', 'https://openrouter.ai/api/v1')

# ============================================================
# 匹配度評分權重配置
# ============================================================

# 職位類型權重
SCORE_BACKEND_POSITION = int(os.getenv('SCORE_BACKEND_POSITION', '20'))
SCORE_PHP_SKILL = int(os.getenv('SCORE_PHP_SKILL', '25'))
SCORE_LARAVEL_SKILL = int(os.getenv('SCORE_LARAVEL_SKILL', '15'))
SCORE_GOLANG_SKILL = int(os.getenv('SCORE_GOLANG_SKILL', '10'))
SCORE_SENIOR_POSITION = int(os.getenv('SCORE_SENIOR_POSITION', '10'))
SCORE_REMOTE_WORK = int(os.getenv('SCORE_REMOTE_WORK', '5'))

# 薪資評分權重
SCORE_SALARY_50K = int(os.getenv('SCORE_SALARY_50K', '10'))
SCORE_SALARY_60K = int(os.getenv('SCORE_SALARY_60K', '15'))
SCORE_SALARY_70K = int(os.getenv('SCORE_SALARY_70K', '20'))

# 公司規模評分
SCORE_LARGE_COMPANY = int(os.getenv('SCORE_LARGE_COMPANY', '5'))

# ============================================================
# Modal 排程配置
# ============================================================

# Cron 表達式（預設：每天 UTC 0:00 = 台北 8:00）
SCHEDULE_CRON = os.getenv('SCHEDULE_CRON', '0 0 * * *')

# Modal 資源配置
MODAL_TIMEOUT = int(os.getenv('MODAL_TIMEOUT', '1800'))  # 秒
MODAL_CPU = int(os.getenv('MODAL_CPU', '2'))
MODAL_MEMORY = int(os.getenv('MODAL_MEMORY', '2048'))  # MB

# ============================================================
# 用戶背景配置
# ============================================================

USER_PROFILE = {
    'years_of_experience': float(os.getenv('USER_EXPERIENCE_YEARS', '3.5')),
    'primary_skills': os.getenv('USER_PRIMARY_SKILLS', 'PHP,Laravel,MySQL,Git').split(','),
    'secondary_skills': os.getenv('USER_SECONDARY_SKILLS', 'Golang,Docker,AWS,GCP,Redis').split(','),
    'preferred_positions': os.getenv('USER_PREFERRED_POSITIONS', '後端工程師,PHP 工程師,Backend Engineer').split(','),
    'min_salary': MIN_SALARY,
}

# ============================================================
# Firebase 配置
# ============================================================

FIREBASE_CREDENTIALS_PATH = os.getenv('FIREBASE_CREDENTIALS_PATH', './firebase-credentials.json')
FIREBASE_DATABASE_ID = os.getenv('FIREBASE_DATABASE_ID', 'default')

# ============================================================
# Telegram 配置
# ============================================================

TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')

# ============================================================
# 104 人力銀行配置
# ============================================================

JOB_SEARCH_URL = os.getenv('JOB_SEARCH_URL', 'https://www.104.com.tw/jobs/search/')
