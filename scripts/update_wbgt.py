import json
import urllib.request
import urllib.parse
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

OUTPUT = Path("wbgt.json")
JST = ZoneInfo("Asia/Tokyo")
POINT = 82306
LOCATION = "久留米"

BASE_URL = "https://www.wbgt.env.go.jp/api/v1/"


def get_api(endpoint, params):
    url = BASE_URL + endpoint + "?" + urllib.parse.urlencode(params)

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "WBGT-Dashboard/1.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def main():
    now = datetime.now(JST)

    result = {
        "status": "not_configured",
        "wbgt": None,
        "level": None,
        "location": LOCATION,
        "point": POINT,
        "observation_time": None,
        "forecast": [],
        "updated_at": now.isoformat(),
        "message": ""
    }

    # 提供期間外は数値を表示しない
    start = datetime(now.year, 4, 22).date()
    end = datetime(now.year, 10, 21).date()

    if not start <= now.date() <= end:
        result["status"] = "out_of_season"
        result["message"] = "公式WBGT情報の提供期間外"

    else:
        try:
            # 予測値の取得
            params = {
                "location_type": 1,
                "date_search_type": 1,
                "wbgt_nos": POINT,
                "range_date_from": (
                    now - timedelta(hours=6)
                ).strftime("%Y%m%d%H%M%S"),
                "range_date_to": now.strftime("%Y%m%d%H%M%S")
            }

            data = get_api("getForecastData", params)

            if data.get("status") != "success":
                raise ValueError("公式APIからデータを取得できません")

            result["message"] = "予測データ取得済み"

            # 取得した予測値を保存
            for item in data.get("data", []):
                if str(item.get("wbgt_no")) != str(POINT):
                    continue

                try:
                    forecast_time = datetime.strptime(
                        item["forecast_time"],
                        "%Y/%m/%d %H:%M:%S"
                    ).replace(tzinfo=JST)

                    value = float(item["forecast_val"]) / 10

                    if forecast_time >= now:
                        result["forecast"].append({
                            "time": forecast_time.isoformat(),
                            "wbgt": value
                        })

                except (ValueError, KeyError, TypeError):
                    continue

            result["forecast"].sort(key=lambda x: x["time"])

            if result["forecast"]:
                result["status"] = "forecast_only"
                result["message"] = "WBGT予測値を取得しました"
            else:
                result["status"] = "unavailable"
                result["message"] = "有効な予測データがありません"

        except Exception as error:
            result["status"] = "error"
            result["message"] = str(error)

    OUTPUT.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(result["message"])


if __name__ == "__main__":
    main()
