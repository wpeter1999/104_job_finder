"""
分析 104 API 並創建新的爬蟲
透過直接調用 API 來獲取職缺數據
"""

import asyncio
import sys
import os
import httpx
from typing import List, Dict, Optional

# 添加專案根目錄到路徑
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.utils.logger import logger


class Job104APIClient:
    """104 API 客戶端（直接調用 API）"""

    def __init__(self, max_retries: int = 3):
        self.max_retries = max_retries
        # 嘗試不同的 API 端點
        self.api_endpoints = [
            "https://www.104.com.tw/jobs/search/api/search",
            "https://www.104.com.tw/api/jobs/search",
            "https://www.104.com.tw/jobs/api/search",
        ]

    async def search_jobs(
        self,
        keyword: str = "PHP",
        area: str = "6001008000",
        salary_min: int = 40000,
        page: int = 1
    ) -> Dict:
        """
        搜尋職缺

        Args:
            keyword: 關鍵字
            area: 地區代碼
            salary_min: 最低薪資
            page: 頁碼

        Returns:
            API 回應數據
        """

        params = {
            "ro": "0",
            "keyword": keyword,
            "area": area,
            "order": "15",
            "asc": "0",
            "page": str(page),
            "mode": "s",
            "jobsource": "index_s",
            "scmin": str(salary_min),
            "sctp": "M",
        }

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://www.104.com.tw/jobs/search/",
            "Accept": "application/json, text/plain, */*",
        }

        # 嘗試不同的 API 端點
        for endpoint in self.api_endpoints:
            logger.info(f"嘗試端點: {endpoint}")
            try:
                async with httpx.AsyncClient(follow_redirects=False) as client:
                    response = await client.get(
                        endpoint,
                        params=params,
                        headers=headers,
                        timeout=30.0
                    )

                    if response.status_code == 200:
                        data = response.json()
                        logger.info("API 請求成功")
                        return data
                    else:
                        logger.warning(f"端點 {endpoint} 返回狀態碼: {response.status_code}")

            except Exception as e:
                logger.debug(f"端點 {endpoint} 失敗: {str(e)}")
                continue

        # 所有端點都失敗，返回空字典
        logger.error("所有 API 端點都失敗")
        return {}

    def parse_job_data(self, api_data: Dict) -> List[Dict]:
        """
        解析 API 返回的職缺數據

        Args:
            api_data: API 回應數據

        Returns:
            職缺列表
        """
        jobs = []

        # 從 API 回應中提取職缺列表
        job_list = api_data.get("data", {}).get("list", [])

        if not job_list:
            logger.warning("API 回應中沒有職缺數據")
            logger.debug(f"API 回應: {api_data}")
            return []

        logger.info(f"從 API 獲取到 {len(job_list)} 個職缺")

        for item in job_list:
            try:
                job = self._parse_single_job(item)
                if job:
                    jobs.append(job)
            except Exception as e:
                logger.error(f"解析職缺失敗: {str(e)}")
                continue

        return jobs

    def _parse_single_job(self, item: Dict) -> Optional[Dict]:
        """解析單一職缺"""

        job_data = {}

        # 職缺 ID
        job_data['id'] = str(item.get('jobNo', ''))

        # 職缺名稱
        job_data['title'] = item.get('jobName', '')

        # 公司名稱
        custName = item.get('custName', '')
        job_data['company'] = custName

        # 職缺連結
        link = item.get('link', {})
        job_url = link.get('job', '')
        if job_url:
            if job_url.startswith('//'):
                job_data['url'] = f"https:{job_url}"
            elif job_url.startswith('/'):
                job_data['url'] = f"https://www.104.com.tw{job_url}"
            else:
                job_data['url'] = job_url

        # 薪資
        salary = item.get('salary', {})
        salary_low = salary.get('salaryLow', 0)
        salary_high = salary.get('salaryHigh', 0)

        if salary_low and salary_high:
            job_data['salary'] = f"月薪 {salary_low:,} ~ {salary_high:,} 元"
        elif salary_low:
            job_data['salary'] = f"月薪 {salary_low:,} 元以上"
        else:
            job_data['salary'] = item.get('salaryDesc', '面議')

        # 地點
        job_addr = item.get('jobAddrNoDesc', '') or item.get('jobAddress', '')
        job_data['location'] = job_addr

        # 經驗要求
        exp = item.get('experience', '')
        job_data['experience'] = exp

        # 學歷要求
        edu = item.get('edu', '')
        job_data['education'] = edu

        # 工作時間
        period = item.get('period', '')
        job_data['work_hours'] = period

        # 職缺描述（如果有）
        desc = item.get('description', '')
        if desc:
            job_data['description'] = desc

        # 確保有基本欄位
        if job_data.get('id') and job_data.get('title'):
            return job_data

        return None


async def test_api_client():
    """測試 API 客戶端"""

    print("=" * 70)
    print("測試 104 API 客戶端")
    print("=" * 70)
    print()

    client = Job104APIClient()

    # 測試搜尋
    print("搜尋關鍵字: PHP")
    print("地區: 台北市 (6001008000)")
    print("最低薪資: 40000")
    print()

    try:
        # 請求 API
        api_data = await client.search_jobs(
            keyword="PHP",
            area="6001008000",
            salary_min=40000,
            page=1
        )

        # 解析職缺
        jobs = client.parse_job_data(api_data)

        print()
        print("=" * 70)
        print(f"結果: 找到 {len(jobs)} 個職缺")
        print("=" * 70)

        if jobs:
            # 顯示前 5 個
            for i, job in enumerate(jobs[:5], 1):
                print(f"\n職缺 {i}:")
                print(f"  ID: {job.get('id')}")
                print(f"  標題: {job.get('title')}")
                print(f"  公司: {job.get('company')}")
                print(f"  薪資: {job.get('salary')}")
                print(f"  地點: {job.get('location')}")
                print(f"  經驗: {job.get('experience')}")
                print(f"  連結: {job.get('url')}")
        else:
            print("\n未找到職缺")

    except Exception as e:
        print(f"\n錯誤: {str(e)}")


if __name__ == "__main__":
    asyncio.run(test_api_client())
