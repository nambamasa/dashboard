from datetime import datetime
from zoneinfo import ZoneInfo
import json
from pathlib import Path

OUTPUT = Path("wbgt.json")

def main():
    now = datetime.now(ZoneInfo("Asia/Tokyo"))

    # 2026年度の環境省WBGT情報提供期間
    start = datetime(2026, 4, 22).date()
    end = datetime(2026, 10, 21).date()

    if start <= now.date() <= end:
        status = "not_configured"
        message = "WBGT公式データの取得設定中"
    else:
        status = "out_of_season"
        message = "公式WBGT情報の提供期間外"

    result = {
        "status": status,
        "wbgt": None,
        "level": None,
        "location": "福岡県みやま市周辺",
        "observation_time": None,
        "updated_at": now.isoformat(),
        "message": message
    }

    OUTPUT.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("WBGTデータ処理完了")
    print(message)

if __name__ == "__main__":
    main()
