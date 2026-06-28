"""
104 Job Finder - 主程式
整合爬蟲、AI 總結、Firebase 儲存和 Telegram 推送
"""

import os
import asyncio
from datetime import datetime, timezone
from typing import Dict, List
from dotenv import load_dotenv

from src.scraper.job_scraper_undetected import Job104ScraperUndetected
from src.ai.matcher import JobMatcher, JobSummarizer
from src.storage.firebase_client import FirebaseClient
from src.notification.telegram_bot import TelegramBot
from src.utils.logger import logger
from config.user_profile import REGION_CODES, EXCLUDE_COMPANIES


class JobFinderApp:
    """104 職缺搜尋應用程式"""

    def __init__(self):
        """初始化應用程式"""
        load_dotenv()

        # 載入配置
        self.base_url = os.getenv('JOB_SEARCH_URL')
        self.target_count = int(os.getenv('TARGET_JOBS_PER_REGION', 15))
        self.max_count = int(os.getenv('MAX_JOBS_PER_REGION', 30))
        self.retry_attempts = int(os.getenv('RETRY_ATTEMPTS', 3))

        # 初始化模組
        self.matcher = JobMatcher()

        # Telegram Bot
        telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
        telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')
        self.telegram = TelegramBot(telegram_token, telegram_chat_id) if telegram_token else None

        # AI 總結器
        openrouter_key = os.getenv('OPENROUTER_API_KEY')
        openrouter_base_url = os.getenv('OPENROUTER_BASE_URL', 'https://openrouter.ai/api/v1')
        self.summarizer = JobSummarizer(openrouter_key, openrouter_base_url) if openrouter_key else None

        # Firebase
        firebase_creds = os.getenv('FIREBASE_CREDENTIALS_PATH')
        self.firebase = FirebaseClient(firebase_creds) if firebase_creds else None

        logger.info("✓ 應用程式初始化完成")

    def run(self):
        """執行完整流程"""
        try:
            logger.info("=" * 60)
            logger.info("104 Job Finder 開始執行")
            logger.info("=" * 60)

            # 1. 取得已看過的職缺 ID
            seen_job_ids = set()
            if self.firebase:
                seen_job_ids = self.firebase.get_seen_job_ids()
            else:
                logger.warning("未配置 Firebase，無法進行去重")

            # 2. 按地區分別爬取職缺
            logger.info("\n步驟 1: 按地區爬取職缺資料")
            logger.info("-" * 60)

            jobs_by_region = self._scrape_jobs_by_region(seen_job_ids)

            if all(len(jobs) == 0 for jobs in jobs_by_region.values()):
                logger.warning("未找到任何新職缺")
                if self.telegram:
                    import asyncio
                    asyncio.run(self.telegram.send_message("📭 今日無新職缺\n\n所有地區的職缺都已經看過了。"))
                return

            # 3. 計算匹配度
            logger.info(f"\n步驟 2: 計算每個職缺的匹配度")
            logger.info("-" * 60)

            jobs_by_region = self._calculate_matches_by_region(jobs_by_region)

            # 4. AI 總結
            logger.info(f"\n步驟 3: AI 總結職缺")
            logger.info("-" * 60)

            reports = self._generate_reports(jobs_by_region)  # 直接調用，不用 asyncio.run

            # 5. 推送到 Telegram
            if self.telegram:
                logger.info(f"\n步驟 5: 推送到 Telegram")
                logger.info("-" * 60)

                import asyncio
                asyncio.run(self.telegram.send_daily_reports(reports))
            else:
                logger.warning("未配置 Telegram，跳過推送")
                # 輸出到控制台
                for region, report in reports.items():
                    logger.info(f"\n{'=' * 60}")
                    logger.info(f"{region} 報告:")
                    logger.info(f"{'=' * 60}")
                    logger.info(f"\n{report}\n")

            # 6. 儲存到 Firebase
            if self.firebase:
                logger.info(f"\n步驟 4: 儲存到 Firebase")
                logger.info("-" * 60)

                # 儲存職缺資料
                for region, region_jobs in jobs_by_region.items():
                    self.firebase.save_jobs(region_jobs, region)

                # 更新已看過的職缺 ID
                all_job_ids = []
                for region_jobs in jobs_by_region.values():
                    all_job_ids.extend([job['id'] for job in region_jobs if 'id' in job])
                self.firebase.add_seen_job_ids(all_job_ids)

                # 儲存每日日誌
                today = datetime.now(timezone.utc).strftime('%Y-%m-%d')
                self.firebase.save_daily_log(today, jobs_by_region)

            logger.info("\n" + "=" * 60)
            logger.info("✓ 所有步驟完成！")
            logger.info("=" * 60)

        except Exception as e:
            logger.error(f"執行失敗: {str(e)}", exc_info=True)

            # 發送錯誤通知
            if self.telegram:
                import asyncio
                asyncio.run(self.telegram.send_error_notification(str(e)))

            # 記錄到 Firebase
            if self.firebase:
                self.firebase.save_error_log(
                    error_type="application_error",
                    error_message=str(e)
                )

            raise

    def _scrape_jobs_by_region(self, seen_job_ids: set) -> Dict[str, List[Dict]]:
        """按地區分別爬取職缺"""

        jobs_by_region = {}

        for region_code, region_name in REGION_CODES.items():
            logger.info(f"\n正在爬取 {region_name} ({region_code})...")

            # 為每個地區構建獨立的搜尋 URL
            region_url = self._build_region_url(region_code)

            try:
                with Job104ScraperUndetected(max_retries=self.retry_attempts) as scraper:
                    region_jobs = scraper.scrape_jobs(
                        base_url=region_url,
                        target_count=self.target_count,
                        max_count=self.max_count,
                        seen_job_ids=seen_job_ids
                    )

                # 為每個職缺標記地區
                for job in region_jobs:
                    job['region'] = region_name
                    job['region_code'] = region_code

                jobs_by_region[region_name] = region_jobs
                logger.info(f"✓ {region_name} 找到 {len(region_jobs)} 個新職缺")

            except Exception as e:
                logger.error(f"✗ {region_name} 爬取失敗: {str(e)}")
                jobs_by_region[region_name] = []

            # 避免請求過快
            import time
            time.sleep(3)

        total_jobs = sum(len(jobs) for jobs in jobs_by_region.values())
        logger.info(f"\n✓ 總共找到 {total_jobs} 個新職缺，分布於 {len(jobs_by_region)} 個地區")

        return jobs_by_region

    def _build_region_url(self, region_code: str) -> str:
        """為單一地區構建搜尋 URL"""

        # 從原始 URL 中提取參數
        base_params = {
            'area': region_code,  # 單一地區
            'isJobList': '1',
            'jobsource': 'joblist_search',
            'keyword': 'PHP工程師',
            'order': '15',
            'searchJobs': '1',
            'scneg': '1',
            'sctp': 'M',
            'scmin': '40000',
            'scstrict': '1',
            'excludeCompanyByCustno': ','.join(EXCLUDE_COMPANIES),
        }

        # 構建 URL
        params_str = '&'.join([f"{k}={v}" for k, v in base_params.items()])
        return f"https://www.104.com.tw/jobs/search/?{params_str}"

    def _calculate_matches_by_region(self, jobs_by_region: Dict[str, List[Dict]]) -> Dict[str, List[Dict]]:
        """計算每個地區職缺的匹配度"""

        for region_name, jobs in jobs_by_region.items():
            for job in jobs:
                match_info = self.matcher.calculate_match_score(job)
                job['match_info'] = match_info

            # 按匹配度排序
            jobs.sort(key=lambda x: x.get('match_info', {}).get('score', 0), reverse=True)

            logger.info(f"  {region_name}: 已計算 {len(jobs)} 個職缺的匹配度")

        return jobs_by_region

    def _generate_reports(self, jobs_by_region: Dict[str, List[Dict]]) -> Dict[str, str]:
        """生成地區報告"""

        reports = {}

        for region, jobs in jobs_by_region.items():
            logger.info(f"正在總結 {region} 的 {len(jobs)} 個職缺...")

            if self.summarizer:
                try:
                    # summarize_jobs_by_region 是 async
                    import asyncio
                    report = asyncio.run(self.summarizer.summarize_jobs_by_region(jobs, region))
                except Exception as e:
                    logger.error(f"{region} AI 總結失敗，使用降級方案: {str(e)}")
                    report = self._fallback_report(jobs, region)
            else:
                logger.warning("未配置 OpenRouter，使用降級方案")
                report = self._fallback_report(jobs, region)

            reports[region] = report

        logger.info(f"✓ 已生成 {len(reports)} 個地區報告")
        return reports

    def _fallback_report(self, jobs: List[Dict], region: str) -> str:
        """降級報告格式"""

        report = f"# {region} - 今日職缺總結 ({len(jobs)} 個)\n\n"
        report += f"*{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')} UTC+8*\n\n"

        for i, job in enumerate(jobs[:10], 1):  # 最多顯示前 10 個
            match_info = job.get('match_info', {})

            report += f"## {i}. [{job.get('title', 'N/A')}]({job.get('url', '#')})\n\n"
            report += f"- **公司**: {job.get('company', 'N/A')}\n"
            report += f"- **薪資**: {job.get('salary', 'N/A')}\n"
            report += f"- **地點**: {job.get('location', 'N/A')}\n"
            report += f"- **工作時間**: {job.get('work_hours', '未提供')}\n"
            report += f"- **匹配度**: {match_info.get('score', 0)}/100\n"
            report += f"- **原因**: {match_info.get('reason', 'N/A')}\n\n"

        if len(jobs) > 10:
            report += f"\n*還有 {len(jobs) - 10} 個職缺未列出*\n"

        return report


def main():
    """主函數"""
    app = JobFinderApp()
    app.run()  # 同步調用


if __name__ == "__main__":
    main()
