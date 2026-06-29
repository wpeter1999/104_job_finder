"""職缺匹配與 AI 總結模組"""

import os
from typing import List, Dict, Any
from datetime import datetime
from openai import OpenAI
from src.utils.logger import logger
from config import settings


class JobMatcher:
    """職缺匹配度計算"""

    def calculate_match_score(self, job: Dict) -> Dict[str, Any]:
        """計算職缺匹配度"""
        score = 0
        reasons = []

        title = job.get('title', '').lower()
        company = job.get('company', '').lower()
        salary = job.get('salary', '').lower()

        # 後端職位
        if any(word in title for word in ['後端', 'backend', 'back-end', 'server', '伺服器']):
            score += settings.SCORE_BACKEND_POSITION
            reasons.append('後端職位')

        # PHP - 核心技能，權重最高
        if 'php' in title:
            score += settings.SCORE_PHP_SKILL
            reasons.append('PHP 核心技能')

        # Laravel - 重要框架
        if 'laravel' in title:
            score += settings.SCORE_LARAVEL_SKILL
            reasons.append('Laravel 框架')

        # Golang
        if any(word in title for word in ['golang', 'go ', ' go', 'go語言', 'go开发']):
            score += settings.SCORE_GOLANG_SKILL
            reasons.append('Golang 經驗')

        # 資深/Senior
        if any(word in title for word in ['資深', 'senior', 'sr.', 'sr ']):
            score += settings.SCORE_SENIOR_POSITION
            reasons.append('資深職位')

        # 遠端
        if any(word in title for word in ['遠端', 'remote', '在家']):
            score += settings.SCORE_REMOTE_WORK
            reasons.append('遠端工作')

        # 其他相關技能 (每個 +3)
        skills = ['mysql', 'redis', 'docker', 'aws', 'gcp', 'git', 'linux', 'api']
        for skill in skills:
            if skill in title:
                score += 3
                reasons.append(skill.upper())

        # 薪資評分
        if salary:
            # 提取薪資數字
            import re
            salary_numbers = re.findall(r'(\d{2,3}),?(\d{3})', salary)
            if salary_numbers:
                # 取最高薪資
                max_salary = max([int(num[0] + num[1]) for num in salary_numbers])
                if max_salary >= 70000:
                    score += settings.SCORE_SALARY_70K
                    reasons.append('高薪資')
                elif max_salary >= 60000:
                    score += settings.SCORE_SALARY_60K
                    reasons.append('優良薪資')
                elif max_salary >= 50000:
                    score += settings.SCORE_SALARY_50K
                    reasons.append('良好薪資')

        # 公司規模
        if any(word in company for word in ['股份有限公司', '集團', 'group']):
            score += settings.SCORE_LARGE_COMPANY

        reason_text = '、'.join(reasons) if reasons else '基本符合'

        return {
            'score': min(score, 100),
            'reason': reason_text,
            'details': reasons
        }


class JobSummarizer:
    """AI 職缺總結"""

    def __init__(self, api_key: str = None, base_url: str = None, model: str = None):
        self.client = OpenAI(
            api_key=api_key or settings.OPENROUTER_API_KEY,
            base_url=base_url or settings.OPENROUTER_BASE_URL
        )
        self.model = model or settings.AI_MODEL

    async def summarize_jobs_by_region(self, jobs: List[Dict], region_name: str) -> str:
        """總結地區職缺"""
        if not jobs:
            return f"📋 {region_name} - 今日無新職缺"

        # 按匹配度排序（高到低）
        sorted_jobs = sorted(jobs, key=lambda x: x.get('match_info', {}).get('score', 0), reverse=True)

        # 取前 20 個
        top_jobs = sorted_jobs[:20]

        if not top_jobs:
            return f"📋 {region_name} - 今日無新職缺"

        prompt = self._build_prompt(top_jobs, region_name)

        try:
            logger.info(f"正在使用 AI 總結 {region_name} 的 {len(top_jobs)} 個職缺...")

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是職缺分析助手，擅長整理求職資訊。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                max_tokens=2000,
            )

            summary = response.choices[0].message.content
            logger.info(f"✓ {region_name} 總結完成")

            return summary

        except Exception as e:
            logger.error(f"AI 總結失敗: {str(e)}")
            return self._fallback_summary(top_jobs, region_name)

    def _build_prompt(self, jobs: List[Dict], region_name: str) -> str:
        """構建提示詞"""
        jobs_text = ""
        for i, job in enumerate(jobs, 1):
            match_info = job.get('match_info', {})
            company = job.get('company', '待確認')
            salary = job.get('salary', '待遇面議')
            location = job.get('location', region_name)

            jobs_text += f"\n職缺{i}:\n"
            jobs_text += f"標題: {job.get('title')}\n"
            jobs_text += f"公司: {company}\n"
            jobs_text += f"薪資: {salary}\n"
            jobs_text += f"地點: {location}\n"
            jobs_text += f"匹配度: {match_info.get('score', 0)}/100\n"
            jobs_text += f"連結: {job.get('url')}\n"

        prompt = f"""為以下 {region_name} 的 {len(jobs)} 個職缺生成 Telegram 訊息（HTML 格式，使用 emoji）：

{jobs_text}

要求：
1. 使用 Telegram HTML 格式
2. 開頭：📋 {region_name} - 今日職缺 ({len(jobs)} 個)
3. 每個職缺：
   - 標題用超連結：<a href="連結">標題</a>
   - 使用 emoji：🏢公司 💰薪資 📍地點 🎯匹配度
   - **詳細說明為什麼給這個匹配度分數**
4. 職缺之間用空行分隔

範例：
📋 桃園市 - 今日職缺 (2 個)

1. <a href="https://...">PHP 工程師</a>
   🏢 公司：某科技
   💰 薪資：45,000-60,000
   📍 地點：桃園市
   🎯 匹配度：75/100
   ✨ 推薦理由：包含 PHP 和 Laravel 技能，薪資符合期望，後端開發經驗相符。

直接輸出訊息。"""

        return prompt

    def _fallback_summary(self, jobs: List[Dict], region_name: str) -> str:
        """降級方案"""
        result = f"📋 {region_name} - 今日職缺 ({len(jobs)} 個)\n\n"

        for i, job in enumerate(jobs, 1):
            match_info = job.get('match_info', {})
            title = job.get('title')
            url = job.get('url')

            result += f"{i}. <a href=\"{url}\">{title}</a>\n"
            result += f"   🏢 公司：{job.get('company', '待確認')}\n"
            result += f"   💰 薪資：{job.get('salary', '待遇面議')}\n"
            result += f"   📍 地點：{job.get('location', region_name)}\n"
            result += f"   🎯 匹配度：{match_info.get('score', 0)}/100\n"
            result += f"   ✨ 原因：{match_info.get('reason', 'N/A')}\n\n"

        return result
