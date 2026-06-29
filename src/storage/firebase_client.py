"""Firebase 資料存取模組"""

import json
import os
from typing import List, Dict, Set, Optional
from datetime import datetime, timezone
from firebase_admin import credentials, firestore, initialize_app
from src.utils.logger import logger
from config import settings


class FirebaseClient:
    """Firebase Firestore 客戶端"""

    def __init__(self, credentials_path: str = None):
        """
        初始化 Firebase

        Args:
            credentials_path: Firebase 憑證檔案路徑（可選，預設從 settings 讀取）
        """
        self.db = None
        self.enabled = False

        try:
            cred_path = credentials_path or settings.FIREBASE_CREDENTIALS_PATH
            cred = credentials.Certificate(cred_path)

            # 检查是否已经初始化
            try:
                import firebase_admin
                firebase_admin.get_app()
            except ValueError:
                # 还没初始化，进行初始化
                initialize_app(cred)

            # 尝试使用 database_id 参数
            database_id = settings.FIREBASE_DATABASE_ID
            try:
                self.db = firestore.client(database_id=database_id)
                logger.info(f"✓ Firebase 初始化成功（資料庫：{database_id}）")
            except TypeError:
                # 不支持 database_id 参数，使用默认方式
                self.db = firestore.client()
                logger.info("✓ Firebase 初始化成功")

            # 測試連接
            test_ref = self.db.collection('_test').document('_connection')
            test_ref.get()

            self.enabled = True
        except Exception as e:
            logger.warning(f"Firebase 初始化失敗: {str(e)}")
            logger.warning("系統將在沒有 Firebase 的情況下運行（無去重功能）")
            self.enabled = False

    def get_seen_job_ids(self) -> Set[str]:
        """
        取得已看過的職缺 ID

        Returns:
            職缺 ID 集合
        """
        if not self.enabled:
            return set()

        try:
            doc_ref = self.db.collection('job_history').document('seen_jobs')
            doc = doc_ref.get()

            if doc.exists:
                data = doc.to_dict()
                seen_ids = set(data.get('job_ids', []))
                logger.info(f"從 Firebase 載入 {len(seen_ids)} 個已看過的職缺 ID")
                return seen_ids
            else:
                logger.info("尚無已看過的職缺記錄")
                return set()

        except Exception as e:
            logger.error(f"讀取已看過的職缺 ID 失敗: {str(e)}")
            return set()

    def add_seen_job_ids(self, job_ids: List[str]) -> bool:
        """
        新增已看過的職缺 ID

        Args:
            job_ids: 職缺 ID 列表

        Returns:
            是否成功
        """
        if not self.enabled:
            return False

        if not job_ids:
            return True

        try:
            doc_ref = self.db.collection('job_history').document('seen_jobs')
            doc = doc_ref.get()

            if doc.exists:
                existing_ids = set(doc.to_dict().get('job_ids', []))
            else:
                existing_ids = set()

            # 合併新舊 ID
            all_ids = existing_ids.union(set(job_ids))

            # 更新到 Firebase
            doc_ref.set({
                'job_ids': list(all_ids),
                'last_updated': datetime.now(timezone.utc).isoformat(),
                'total_count': len(all_ids)
            })

            logger.info(f"✓ 已新增 {len(job_ids)} 個職缺 ID 到歷史記錄")
            return True

        except Exception as e:
            logger.error(f"新增已看過的職缺 ID 失敗: {str(e)}")
            return False

    def save_daily_log(
        self,
        date: str,
        jobs_by_region: Dict[str, List[Dict]],
        summary: Optional[str] = None
    ) -> bool:
        """
        儲存每日爬取日誌

        Args:
            date: 日期 (YYYY-MM-DD)
            jobs_by_region: 按地區分類的職缺
            summary: 總結資訊

        Returns:
            是否成功
        """
        if not self.enabled:
            return False

        try:
            # 統計資訊
            total_jobs = sum(len(jobs) for jobs in jobs_by_region.values())

            log_data = {
                'date': date,
                'timestamp': datetime.now(timezone.utc).isoformat(),
                'total_jobs': total_jobs,
                'regions': {
                    region: len(jobs)
                    for region, jobs in jobs_by_region.items()
                },
                'summary': summary or '',
            }

            # 儲存到 daily_logs 集合
            doc_ref = self.db.collection('daily_logs').document(date)
            doc_ref.set(log_data)

            logger.info(f"✓ 已儲存 {date} 的每日日誌 (共 {total_jobs} 個職缺)")
            return True

        except Exception as e:
            logger.error(f"儲存每日日誌失敗: {str(e)}")
            return False

    def save_jobs(self, jobs: List[Dict], region: str) -> bool:
        """
        儲存職缺資料

        Args:
            jobs: 職缺列表
            region: 地區名稱

        Returns:
            是否成功
        """
        if not self.enabled:
            return False

        if not jobs:
            return True

        try:
            batch = self.db.batch()
            today = datetime.now(timezone.utc).strftime('%Y-%m-%d')

            for job in jobs:
                job_id = job.get('id')
                if not job_id:
                    continue

                # 使用 region_date_jobid 作為文檔 ID
                doc_id = f"{region}_{today}_{job_id}"
                doc_ref = self.db.collection('jobs').document(doc_id)

                job_data = {
                    **job,
                    'region': region,
                    'scraped_date': today,
                    'scraped_timestamp': datetime.now(timezone.utc).isoformat(),
                }

                batch.set(doc_ref, job_data)

            batch.commit()
            logger.info(f"✓ 已儲存 {len(jobs)} 個 {region} 的職缺資料")
            return True

        except Exception as e:
            logger.error(f"儲存職缺資料失敗: {str(e)}")
            return False

    def save_error_log(self, error_type: str, error_message: str, details: Optional[Dict] = None) -> bool:
        """
        儲存錯誤日誌

        Args:
            error_type: 錯誤類型
            error_message: 錯誤訊息
            details: 詳細資訊

        Returns:
            是否成功
        """
        if not self.enabled:
            return False

        try:
            error_data = {
                'error_type': error_type,
                'error_message': error_message,
                'details': details or {},
                'timestamp': datetime.now(timezone.utc).isoformat(),
            }

            self.db.collection('error_logs').add(error_data)
            logger.info(f"✓ 已儲存錯誤日誌: {error_type}")
            return True

        except Exception as e:
            logger.error(f"儲存錯誤日誌失敗: {str(e)}")
            return False

    def get_statistics(self, days: int = 7) -> Dict:
        """
        取得統計資訊

        Args:
            days: 查詢天數

        Returns:
            統計資訊字典
        """
        if not self.enabled:
            return {}

        try:
            # 查詢最近 N 天的日誌
            logs_ref = self.db.collection('daily_logs').order_by(
                'date', direction=firestore.Query.DESCENDING
            ).limit(days)

            logs = logs_ref.stream()

            stats = {
                'total_days': 0,
                'total_jobs': 0,
                'avg_jobs_per_day': 0,
                'by_region': {},
            }

            for log in logs:
                log_data = log.to_dict()
                stats['total_days'] += 1
                stats['total_jobs'] += log_data.get('total_jobs', 0)

                # 按地區統計
                for region, count in log_data.get('regions', {}).items():
                    if region not in stats['by_region']:
                        stats['by_region'][region] = 0
                    stats['by_region'][region] += count

            if stats['total_days'] > 0:
                stats['avg_jobs_per_day'] = stats['total_jobs'] / stats['total_days']

            return stats

        except Exception as e:
            logger.error(f"取得統計資訊失敗: {str(e)}")
            return {}


# 測試（需要 Firebase 憑證）
if __name__ == "__main__":
    import os
    from dotenv import load_dotenv

    load_dotenv()

    creds_path = os.getenv('FIREBASE_CREDENTIALS_PATH')

    if not creds_path:
        print("請設置 FIREBASE_CREDENTIALS_PATH 環境變數")
    else:
        try:
            client = FirebaseClient(creds_path)

            # 測試取得已看過的職缺
            seen_ids = client.get_seen_job_ids()
            print(f"已看過的職缺數量: {len(seen_ids)}")

            # 測試取得統計
            stats = client.get_statistics(7)
            print(f"\n近 7 天統計:")
            print(json.dumps(stats, indent=2, ensure_ascii=False))

        except Exception as e:
            print(f"測試失敗: {str(e)}")
