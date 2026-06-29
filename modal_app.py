"""
Modal 部署腳本 - 使用配置文件設定排程時間
"""

import modal
import os

# 從環境變數讀取配置（或使用預設值）
SCHEDULE_CRON = os.getenv('SCHEDULE_CRON', '0 0 * * *')  # 預設：每天 UTC 0:00 = 台北 8:00
MODAL_TIMEOUT = int(os.getenv('MODAL_TIMEOUT', '1800'))  # 30 分鐘
MODAL_CPU = int(os.getenv('MODAL_CPU', '2'))
MODAL_MEMORY = int(os.getenv('MODAL_MEMORY', '2048'))

app = modal.App("104-job-finder")

# 掛載 Secret（在 Modal Dashboard 建立）
secrets = [modal.Secret.from_name("job-finder-secrets")]

# 定義 Image（包含所有依賴 + 專案檔案）
image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("chromium", "chromium-driver", "fonts-noto-cjk")  # Chrome + 中文字體
    .pip_install_from_requirements("requirements.txt")
    .run_commands(
        # 設置環境變數，告訴 undetected-chromedriver 使用系統的 chromedriver
        "ln -sf /usr/bin/chromedriver /usr/local/bin/chromedriver || true"
    )
    .add_local_dir("src", remote_path="/root/src")  # 添加 src/ 目錄
    .add_local_file("main.py", remote_path="/root/main.py")  # 添加 main.py
    .add_local_dir("config", remote_path="/root/config")  # 添加 config/ 目錄
)

# 定義定時任務（從配置讀取 Cron 表達式）
@app.function(
    image=image,
    secrets=secrets,
    schedule=modal.Cron(SCHEDULE_CRON),
    timeout=MODAL_TIMEOUT,
    cpu=MODAL_CPU,
    memory=MODAL_MEMORY,
)
def scheduled_job_finder():
    """每天早上 8 點執行職缺爬取並推送到 Telegram"""
    import os
    import sys
    import json

    # 添加 /root 到 Python 路徑
    sys.path.insert(0, '/root')

    # 將 Firebase JSON 憑證寫入臨時檔案
    firebase_json = os.getenv('FIREBASE_CREDENTIALS_JSON')
    if firebase_json:
        with open('/tmp/firebase-credentials.json', 'w') as f:
            f.write(firebase_json)
        os.environ['FIREBASE_CREDENTIALS_PATH'] = '/tmp/firebase-credentials.json'

    # 執行主程式
    from main import JobFinderApp

    print("=" * 70)
    print("開始執行 104 Job Finder - Modal 定時任務")
    print("=" * 70)

    try:
        app = JobFinderApp()
        app.run()
        print("\n✓ 執行完成！")
    except Exception as e:
        print(f"\n✗ 執行失敗: {str(e)}")
        raise


# 手動執行入口（用於測試）
@app.local_entrypoint()
def main():
    """手動觸發執行（用於測試）"""
    scheduled_job_finder.remote()
