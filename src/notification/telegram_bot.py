"""Telegram Bot 推送模組"""

import asyncio
from typing import List, Dict
import httpx
from src.utils.logger import logger


class TelegramBot:
    """Telegram Bot 推送器"""

    def __init__(self, bot_token: str, chat_id: str):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.base_url = f"https://api.telegram.org/bot{bot_token}"

    async def send_message(self, text: str, parse_mode: str = "HTML") -> bool:
        """
        發送訊息到 Telegram

        Args:
            text: 訊息內容
            parse_mode: 解析模式 (Markdown 或 HTML)

        Returns:
            是否成功
        """
        url = f"{self.base_url}/sendMessage"

        # Telegram 單則訊息最大 4096 字元
        if len(text) > 4096:
            return await self._send_long_message(text, parse_mode)

        payload = {
            "chat_id": self.chat_id,
            "text": text,
            "parse_mode": parse_mode,
            "disable_web_page_preview": True,  # 改為 True
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json=payload, timeout=30)

                if response.status_code == 200:
                    logger.info("✓ Telegram 訊息發送成功")
                    return True
                elif response.status_code == 400:
                    # HTML 解析錯誤，嘗試不用 parse_mode
                    logger.warning("HTML 格式錯誤，改用純文字")
                    payload_plain = {
                        "chat_id": self.chat_id,
                        "text": text,
                        "disable_web_page_preview": True,
                    }
                    response = await client.post(url, json=payload_plain, timeout=30)

                    if response.status_code == 200:
                        logger.info("✓ Telegram 訊息發送成功（純文字）")
                        return True
                    else:
                        logger.error(f"Telegram 發送失敗: {response.text}")
                        return False
                else:
                    response.raise_for_status()
                    return True

        except Exception as e:
            logger.error(f"Telegram 訊息發送失敗: {str(e)}")
            return False

    async def _send_long_message(self, text: str, parse_mode: str) -> bool:
        """分割長訊息發送"""

        chunks = self._split_message(text, 4000)  # 留一些緩衝空間

        logger.info(f"訊息過長，分割為 {len(chunks)} 則發送")

        for i, chunk in enumerate(chunks, 1):
            success = await self.send_message(chunk, parse_mode)
            if not success:
                logger.error(f"第 {i}/{len(chunks)} 則訊息發送失敗")
                return False

            # 避免觸發 Telegram 限流
            if i < len(chunks):
                await asyncio.sleep(1)

        return True

    def _split_message(self, text: str, max_length: int) -> List[str]:
        """
        智能分割訊息（嘗試在段落邊界分割）

        Args:
            text: 原始文字
            max_length: 最大長度

        Returns:
            分割後的文字列表
        """
        if len(text) <= max_length:
            return [text]

        chunks = []
        lines = text.split('\n')
        current_chunk = ""

        for line in lines:
            # 如果加上這行會超過限制
            if len(current_chunk) + len(line) + 1 > max_length:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                    current_chunk = line + '\n'
                else:
                    # 單行就超過限制，強制切割
                    chunks.append(line[:max_length])
                    current_chunk = line[max_length:] + '\n'
            else:
                current_chunk += line + '\n'

        if current_chunk:
            chunks.append(current_chunk.strip())

        return chunks

    async def send_error_notification(self, error_message: str) -> bool:
        """
        發送錯誤通知

        Args:
            error_message: 錯誤訊息

        Returns:
            是否成功
        """
        text = f"⚠️ **104 Job Finder 錯誤通知**\n\n"
        text += f"```\n{error_message}\n```\n\n"
        text += f"請檢查系統日誌以取得更多資訊。"

        return await self.send_message(text)

    async def send_daily_reports(self, reports: Dict[str, str]) -> bool:
        """
        發送每日報告（按地區）

        Args:
            reports: 地區名稱 -> 報告內容的字典

        Returns:
            是否全部成功
        """
        logger.info(f"準備發送 {len(reports)} 個地區的報告...")

        all_success = True

        for region, report in reports.items():
            logger.info(f"正在發送 {region} 的報告...")

            success = await self.send_message(report)

            if not success:
                logger.error(f"✗ {region} 報告發送失敗")
                all_success = False
            else:
                logger.info(f"✓ {region} 報告發送成功")

            # 避免觸發 Telegram 限流
            await asyncio.sleep(1.5)

        if all_success:
            logger.info("✓ 所有地區報告發送完成")
        else:
            logger.warning("⚠ 部分地區報告發送失敗")

        return all_success


# 測試
async def test_telegram():
    """測試 Telegram Bot"""
    import os
    from dotenv import load_dotenv

    load_dotenv()

    bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
    chat_id = os.getenv('TELEGRAM_CHAT_ID')

    if not bot_token or not chat_id:
        print("請設置 TELEGRAM_BOT_TOKEN 和 TELEGRAM_CHAT_ID 環境變數")
        return

    bot = TelegramBot(bot_token, chat_id)

    # 測試發送簡單訊息
    test_message = """
# 測試訊息

這是一則測試訊息，用於測試 104 Job Finder 的 Telegram 推送功能。

**功能測試**：
- ✓ Markdown 格式
- ✓ 連結支援 [點我](https://www.104.com.tw)
- ✓ 表情符號 🚀

如果你看到這則訊息，代表配置成功！
"""

    success = await bot.send_message(test_message)

    if success:
        print("✓ 測試訊息發送成功！請檢查 Telegram")
    else:
        print("✗ 測試訊息發送失敗")


if __name__ == "__main__":
    asyncio.run(test_telegram())
