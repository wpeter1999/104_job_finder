"""104人力銀行職缺爬蟲"""

import asyncio
from typing import List, Dict, Optional
from playwright.async_api import async_playwright, Page, Browser
from bs4 import BeautifulSoup
from src.utils.logger import logger


class Job104Scraper:
    """104人力銀行爬蟲"""

    def __init__(self, base_url: str, max_retries: int = 3):
        self.base_url = base_url
        self.max_retries = max_retries
        self.browser: Optional[Browser] = None

    async def __aenter__(self):
        """非同步上下文管理器入口"""
        playwright = await async_playwright().start()
        self.browser = await playwright.chromium.launch(headless=True)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """非同步上下文管理器出口"""
        if self.browser:
            await self.browser.close()

    async def scrape_jobs(
        self,
        target_count: int = 15,
        max_count: int = 30,
        seen_job_ids: set = None
    ) -> List[Dict]:
        """
        爬取職缺資料

        Args:
            target_count: 目標職缺數量
            max_count: 最大職缺數量
            seen_job_ids: 已看過的職缺ID集合

        Returns:
            職缺列表
        """
        if seen_job_ids is None:
            seen_job_ids = set()

        jobs = []
        page_num = 1

        while len(jobs) < target_count:
            logger.info(f"正在爬取第 {page_num} 頁...")

            # 建立頁面 URL
            page_url = self._build_page_url(page_num)

            # 爬取頁面
            page_jobs = await self._scrape_page(page_url)

            if not page_jobs:
                logger.warning(f"第 {page_num} 頁無職缺資料，停止爬取")
                break

            # 過濾已看過的職缺
            new_jobs = [job for job in page_jobs if job['id'] not in seen_job_ids]

            logger.info(f"第 {page_num} 頁找到 {len(page_jobs)} 個職缺，其中 {len(new_jobs)} 個為新職缺")

            jobs.extend(new_jobs)

            # 達到最大數量則停止
            if len(jobs) >= max_count:
                logger.info(f"已達到最大職缺數量 {max_count}，停止爬取")
                jobs = jobs[:max_count]
                break

            page_num += 1

            # 避免請求過快
            await asyncio.sleep(2)

        logger.info(f"總共爬取到 {len(jobs)} 個新職缺")
        return jobs

    def _build_page_url(self, page_num: int) -> str:
        """建立分頁 URL"""
        if '?' in self.base_url:
            return f"{self.base_url}&page={page_num}"
        return f"{self.base_url}?page={page_num}"

    async def _scrape_page(self, url: str) -> List[Dict]:
        """
        爬取單一頁面

        Args:
            url: 頁面 URL

        Returns:
            職缺列表
        """
        for attempt in range(self.max_retries):
            try:
                page = await self.browser.new_page()

                # 設置 User-Agent 避免被擋
                await page.set_extra_http_headers({
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                })

                # 訪問頁面
                logger.info(f"正在訪問: {url}")
                await page.goto(url, wait_until='domcontentloaded', timeout=30000)

                # 等待職缺列表容器出現（104 使用 Vue.js 動態渲染）
                logger.info("等待職缺列表載入...")

                # 嘗試多種可能的選擇器
                selectors = [
                    'article.job-list-item',
                    '[data-job-no]',
                    'a[href*="/job/"]',
                    '.vue-recycle-scroller .item',
                ]

                element_found = False
                for selector in selectors:
                    try:
                        await page.wait_for_selector(selector, timeout=10000)
                        logger.info(f"✓ 找到職缺元素: {selector}")
                        element_found = True
                        break
                    except:
                        logger.debug(f"選擇器 {selector} 未找到")
                        continue

                if not element_found:
                    logger.warning("未找到任何職缺元素，嘗試等待更長時間...")
                    await asyncio.sleep(5)

                # 額外等待確保內容完全載入
                await asyncio.sleep(3)

                # 取得頁面內容
                content = await page.content()

                # 儲存 HTML 用於除錯（只在第一次）
                if attempt == 0:
                    with open('debug_page.html', 'w', encoding='utf-8') as f:
                        f.write(content)
                    logger.debug("已儲存頁面 HTML 到 debug_page.html")

                await page.close()

                # 解析職缺
                jobs = self._parse_jobs(content)

                if jobs:
                    return jobs
                else:
                    logger.warning("未解析到任何職缺，可能需要調整選擇器")
                    if attempt < self.max_retries - 1:
                        logger.info("重試中...")
                        await asyncio.sleep(3)
                        continue
                    else:
                        return []

            except Exception as e:
                logger.error(f"爬取頁面失敗 (嘗試 {attempt + 1}/{self.max_retries}): {str(e)}")
                if attempt == self.max_retries - 1:
                    logger.error("已達最大重試次數，返回空列表")
                    return []
                await asyncio.sleep(3)

        return []

    def _parse_jobs(self, html_content: str) -> List[Dict]:
        """
        解析職缺資料

        Args:
            html_content: HTML 內容

        Returns:
            職缺列表
        """
        soup = BeautifulSoup(html_content, 'lxml')
        jobs = []

        # 104 使用多種可能的職缺容器
        # 嘗試不同的選擇器
        job_cards = []

        # 方法1: 尋找包含 job 的 article
        job_cards = soup.find_all('article', class_=lambda x: x and 'job' in str(x).lower())

        # 方法2: 尋找帶有 data-job-no 的元素
        if not job_cards:
            job_cards = soup.find_all(attrs={'data-job-no': True})

        # 方法3: 尋找職缺連結
        if not job_cards:
            job_links = soup.find_all('a', href=lambda x: x and '/job/' in str(x))
            # 取得每個連結的父容器
            job_cards = [link.find_parent(['article', 'div', 'li']) for link in job_links if link.find_parent(['article', 'div', 'li'])]
            # 去重
            seen = set()
            unique_cards = []
            for card in job_cards:
                card_str = str(card)
                if card_str not in seen:
                    seen.add(card_str)
                    unique_cards.append(card)
            job_cards = unique_cards

        logger.info(f"找到 {len(job_cards)} 個職缺卡片")

        if not job_cards:
            logger.warning("未找到任何職缺卡片，可能是選擇器需要更新")
            logger.debug(f"HTML 內容前 500 字元: {html_content[:500]}")
            return []

        for card in job_cards:
            try:
                job = self._parse_job_card(card)
                if job:
                    jobs.append(job)
            except Exception as e:
                logger.error(f"解析職缺卡片失敗: {str(e)}")
                continue

        return jobs

    def _parse_job_card(self, card) -> Optional[Dict]:
        """
        解析單一職缺卡片

        Args:
            card: BeautifulSoup 元素

        Returns:
            職缺資料字典
        """
        job_data = {}

        # 方法1: 從 data-job-no 屬性獲取
        if card.get('data-job-no'):
            job_data['id'] = card.get('data-job-no')

        # 方法2: 從連結中提取職缺 ID
        job_link = card.find('a', href=lambda x: x and '/job/' in str(x))
        if job_link:
            href = job_link.get('href', '')

            # 提取職缺 ID
            if '/job/' in href:
                # URL 格式可能是 /job/abc123 或 /job/abc123?param=value
                job_id_part = href.split('/job/')[-1].split('?')[0].split('#')[0]
                if job_id_part:
                    job_data['id'] = job_id_part

            # 構建完整 URL
            if href.startswith('http'):
                job_data['url'] = href
            elif href.startswith('//'):
                job_data['url'] = f"https:{href}"
            elif href.startswith('/'):
                job_data['url'] = f"https://www.104.com.tw{href}"

            # 職缺名稱通常在連結文字中
            title_text = job_link.get_text(strip=True)
            if title_text and len(title_text) > 2:  # 避免抓到無意義的短文字
                job_data['title'] = title_text

        # 如果還沒有標題，嘗試從其他元素獲取
        if 'title' not in job_data:
            # 尋找標題相關的元素
            title_selectors = [
                ('h2', None),
                ('h3', None),
                ('a', lambda x: x and ('title' in x or 'job' in x)),
                ('div', lambda x: x and 'title' in str(x).lower()),
            ]

            for tag, class_filter in title_selectors:
                if class_filter:
                    title_elem = card.find(tag, class_=class_filter)
                else:
                    title_elem = card.find(tag)

                if title_elem:
                    title_text = title_elem.get_text(strip=True)
                    if title_text and len(title_text) > 2:
                        job_data['title'] = title_text
                        break

        # 公司名稱
        company_elem = card.find(['a', 'span', 'div'], class_=lambda x: x and 'company' in str(x).lower())
        if company_elem:
            job_data['company'] = company_elem.get_text(strip=True)

        # 薪資
        salary_elem = card.find(['span', 'div'], class_=lambda x: x and 'salary' in str(x).lower())
        if salary_elem:
            job_data['salary'] = salary_elem.get_text(strip=True)
        else:
            # 嘗試用文字匹配找薪資
            text = card.get_text()
            import re
            salary_match = re.search(r'(月薪|年薪|時薪)?\s*[\d,]+\s*[~-]\s*[\d,]+|待遇面議', text)
            if salary_match:
                job_data['salary'] = salary_match.group(0).strip()

        # 地點
        location_elem = card.find(['span', 'div'], class_=lambda x: x and ('location' in str(x).lower() or 'area' in str(x).lower()))
        if location_elem:
            job_data['location'] = location_elem.get_text(strip=True)

        # 經驗要求
        exp_elem = card.find(['span', 'div'], string=lambda x: x and ('年' in str(x) or '經驗' in str(x)))
        if exp_elem:
            job_data['experience'] = exp_elem.get_text(strip=True)

        # 學歷要求
        edu_elem = card.find(['span', 'div'], string=lambda x: x and ('學歷' in str(x) or '大學' in str(x) or '專科' in str(x)))
        if edu_elem:
            job_data['education'] = edu_elem.get_text(strip=True)

        # 工作時間（如果有）
        time_elem = card.find(['span', 'div'], string=lambda x: x and ('日' in str(x) or '班' in str(x) or '時段' in str(x)))
        if time_elem:
            job_data['work_hours'] = time_elem.get_text(strip=True)

        # 確保至少有 ID 和標題
        if 'id' in job_data and 'title' in job_data:
            logger.debug(f"成功解析職缺: {job_data.get('title')} (ID: {job_data.get('id')})")
            return job_data
        else:
            logger.debug(f"職缺資料不完整，跳過: {job_data}")
            return None


async def test_scraper():
    """測試爬蟲功能"""
    import os
    from dotenv import load_dotenv

    load_dotenv()

    url = os.getenv('JOB_SEARCH_URL')

    logger.info("開始測試爬蟲...")
    logger.info(f"目標 URL: {url}")

    async with Job104Scraper(url) as scraper:
        jobs = await scraper.scrape_jobs(target_count=5, max_count=10)

        logger.info(f"\n找到 {len(jobs)} 個職缺:")
        for i, job in enumerate(jobs, 1):
            logger.info(f"\n職缺 {i}:")
            for key, value in job.items():
                logger.info(f"  {key}: {value}")


if __name__ == "__main__":
    asyncio.run(test_scraper())
