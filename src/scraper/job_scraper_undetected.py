"""
使用 undetected-chromedriver 的 104 爬蟲（替代 Playwright）
"""

import sys
import os
import time
from typing import List, Dict, Optional, Set
import undetected_chromedriver as uc

# 添加專案根目錄到路徑
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.utils.logger import logger


class Job104ScraperUndetected:
    """104 爬蟲（使用 undetected-chromedriver）"""

    def __init__(self, max_retries: int = 3):
        self.max_retries = max_retries
        self.driver = None

    def __enter__(self):
        """上下文管理器入口"""
        options = uc.ChromeOptions()

        # 檢測是否在無頭環境（如 Modal、Docker）
        if os.getenv('DISPLAY') is None:
            options.add_argument('--headless=new')
            options.add_argument('--no-sandbox')
            options.add_argument('--disable-dev-shm-usage')
            options.add_argument('--disable-gpu')

        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36')

        try:
            # 在 Modal/Docker 環境中，強制使用系統的 chromium 和 chromedriver
            if os.path.exists('/usr/bin/chromium'):
                logger.info("檢測到系統 Chromium，使用系統版本")
                self.driver = uc.Chrome(
                    options=options,
                    driver_executable_path='/usr/bin/chromedriver',
                    browser_executable_path='/usr/bin/chromium',
                    use_subprocess=True,
                    version_main=149  # 明確指定版本 149
                )
            else:
                # 本地環境，讓它自動下載
                logger.info("使用 undetected-chromedriver 自動下載")
                self.driver = uc.Chrome(options=options, use_subprocess=True)
        except Exception as e:
            logger.error(f"Chrome 啟動失敗: {str(e)}")
            raise

        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass

    def scrape_jobs(
        self,
        base_url: str,
        target_count: int = 15,
        max_count: int = 30,
        seen_job_ids: Set[str] = None
    ) -> List[Dict]:
        """
        爬取職缺

        Args:
            base_url: 104 搜尋 URL
            target_count: 目標職缺數量
            max_count: 最大職缺數量
            seen_job_ids: 已看過的職缺 ID

        Returns:
            職缺列表
        """

        if seen_job_ids is None:
            seen_job_ids = set()

        jobs = []
        page = 1
        max_pages = 5  # 最多爬 5 頁

        while len(jobs) < target_count and page <= max_pages:
            logger.info(f"正在爬取第 {page} 頁...")

            # 構建分頁 URL
            if '?' in base_url:
                url = f"{base_url}&page={page}"
            else:
                url = f"{base_url}?page={page}"

            page_jobs = self._scrape_page(url, max_count - len(jobs), seen_job_ids)

            if not page_jobs:
                logger.warning(f"第 {page} 頁無任何職缺（可能到底了），停止爬取")
                break

            # 過濾已看過的職缺
            new_jobs = [job for job in page_jobs if job['id'] not in seen_job_ids]

            if new_jobs:
                jobs.extend(new_jobs)
                logger.info(f"第 {page} 頁找到 {len(page_jobs)} 個職缺，扣除重複後新增 {len(new_jobs)} 個，累計 {len(jobs)} 個")

                # 更新 seen_job_ids
                for job in new_jobs:
                    seen_job_ids.add(job['id'])
            else:
                logger.info(f"第 {page} 頁找到 {len(page_jobs)} 個職缺，但全部已看過，繼續下一頁...")

            # 達到目標或超過最大數量
            if len(jobs) >= target_count:
                logger.info(f"已達到目標數量 {target_count}，停止爬取")
                break

            if len(jobs) >= max_count:
                logger.info(f"已達到最大數量 {max_count}，停止爬取")
                break

            page += 1
            time.sleep(2)  # 避免請求過快

        logger.info(f"總共爬取完成，收集 {len(jobs)} 個新職缺")
        return jobs[:max_count]

    def _scrape_page(self, url: str, max_jobs: int, seen_job_ids: Set[str]) -> List[Dict]:
        """爬取單一頁面"""

        try:
            self.driver.get(url)
            logger.debug(f"訪問: {url}")

            # 等待頁面載入
            time.sleep(8)

            # 滾動頁面
            for i in range(3):
                self.driver.execute_script("window.scrollBy(0, window.innerHeight)")
                time.sleep(1)

            # 使用 JavaScript 提取職缺
            jobs_data = self.driver.execute_script("""
                const jobs = [];
                const seenIds = new Set(arguments[1]);
                const links = document.querySelectorAll('a[href*="/job/"]');

                links.forEach(link => {
                    try {
                        const href = link.getAttribute('href');
                        if (!href || !href.includes('/job/')) return;

                        const match = href.match(/\\/job\\/([^\\/\\?#]+)/);
                        if (!match) return;

                        const jobId = match[1];
                        if (jobId.length < 5 || seenIds.has(jobId)) return;

                        const text = link.innerText.trim();
                        if (!text || text.length < 3) return;

                        // 跳過導航連結
                        if (text.includes('最新工作') || text.includes('附近工作') ||
                            text.includes('會員') || text.includes('公司') ||
                            (text.includes('工作') && text.length < 10)) {
                            return;
                        }

                        // ===== 重要：過濾不相關的職缺 =====
                        // 必須包含 PHP 相關關鍵字
                        const titleLower = text.toLowerCase();
                        const hasPhp = titleLower.includes('php');
                        const hasBackend = titleLower.includes('後端') || titleLower.includes('backend') || titleLower.includes('back-end');
                        const hasLaravel = titleLower.includes('laravel');
                        const hasGolang = titleLower.includes('golang') || titleLower.includes(' go ') || titleLower.includes('go語言');
                        const hasWeb = titleLower.includes('網站') || titleLower.includes('web');
                        const hasEngineer = titleLower.includes('工程師') || titleLower.includes('engineer') || titleLower.includes('developer') || titleLower.includes('程式');

                        // 至少要符合以下條件之一：
                        // 1. 包含 PHP
                        // 2. 包含 Laravel
                        // 3. (包含後端 AND 包含工程師)
                        const isRelevant = hasPhp || hasLaravel || (hasBackend && hasEngineer);

                        if (!isRelevant) {
                            return; // 跳過不相關的職缺
                        }

                        // 找父層的 job-summary div
                        let parent = link.closest('div[class*="job-summary"]');
                        if (!parent) parent = link.closest('div[class*="job"]');
                        if (!parent) parent = link.parentElement;

                        let company = '待確認';
                        let salary = '待遇面議';
                        let location = '';

                        if (parent) {
                            const parentText = parent.innerText;

                            // 方法 1：從 /company/ 連結抓取公司名稱（最準確）
                            const companyLink = parent.querySelector('a[href*="/company/"]');
                            if (companyLink && companyLink.innerText.trim()) {
                                let rawCompany = companyLink.innerText.trim();

                                // 清理公司名稱：保留到「公司」之後（包含「公司」兩字）
                                const companyMatch = rawCompany.match(/(.*?公司)/);
                                if (companyMatch) {
                                    company = companyMatch[1];
                                } else {
                                    // 如果沒有「公司」，取第一個中文片段
                                    const firstPart = rawCompany.split(/[a-zA-Z\s]/)[0];
                                    company = firstPart || rawCompany.substring(0, 30);
                                }

                                if (company.length > 50) company = company.substring(0, 50);
                            } else {
                                // 方法 2：從文字第 3 行提取
                                const lines = parentText.split('\\n');
                                if (lines.length > 2) {
                                    const line = lines[2].trim();
                                    if (line && (line.includes('公司') || line.includes('股份'))) {
                                        company = line.length > 50 ? line.substring(0, 50) : line;
                                    }
                                }
                            }

                            // 提取薪資（包含數字和"元"或"萬"）
                            const salaryMatch = parentText.match(/月薪\\s*[\\d,~]+\\s*元|年薪\\s*[\\d,~]+\\s*萬|待遇面議/);
                            if (salaryMatch) {
                                salary = salaryMatch[0];
                            }

                            // 提取地點（包含完整地址：市/縣 + 區）
                            const locationMatch = parentText.match(/[台臺桃新竹苗彰雲嘉][北中南竹園投東花蓮宜屏][市縣][\\u4e00-\\u9fa5]{2,4}區|[台臺][北中南]市[\\u4e00-\\u9fa5]{2,4}區/);
                            if (locationMatch) {
                                location = locationMatch[0];
                            } else {
                                // 如果沒找到詳細地址，至少抓市/縣
                                const cityMatch = parentText.match(/[台臺][北中南]市|[新桃竹苗彰雲嘉][竹園中投東南屏花蓮台東宜][市縣]/);
                                if (cityMatch) location = cityMatch[0];
                            }
                        }

                        let fullUrl = href;
                        if (href.startsWith('//')) {
                            fullUrl = 'https:' + href;
                        } else if (href.startsWith('/')) {
                            fullUrl = 'https://www.104.com.tw' + href;
                        }

                        jobs.push({
                            id: jobId,
                            title: text,
                            company: company,
                            salary: salary,
                            location: location,
                            url: fullUrl
                        });

                        seenIds.add(jobId);
                        if (jobs.length >= arguments[0]) return;

                    } catch (e) {
                        console.error('解析失敗:', e);
                    }
                });

                return jobs;
            """, max_jobs, list(seen_job_ids))

            return jobs_data

        except Exception as e:
            logger.error(f"爬取頁面失敗: {str(e)}")
            return []


# 測試
if __name__ == "__main__":
    print("測試 undetected-chromedriver 爬蟲...")

    with Job104ScraperUndetected() as scraper:
        url = "https://www.104.com.tw/jobs/search/?keyword=PHP"
        jobs = scraper.scrape_jobs(url, target_count=5, max_count=10)

        print(f"\n找到 {len(jobs)} 個職缺:")
        for i, job in enumerate(jobs, 1):
            print(f"{i}. {job['title']}")
            print(f"   ID: {job['id']}")
            print(f"   URL: {job['url']}")
            print()
