from datetime import datetime
from zoneinfo import ZoneInfo

def main():
    print("WBGT Data Update")
    print("対象地域：福岡県みやま市")
    print("対象工事：矢部川橋床版取替工事")

    now = datetime.now(ZoneInfo("Asia/Tokyo"))
    print("実行日時：", now.strftime("%Y-%m-%d %H:%M:%S"))

    print("WBGT公式データの取得機能は未実装です")
    print("テストプログラムは正常に動作しました")

if __name__ == "__main__":
    main()
