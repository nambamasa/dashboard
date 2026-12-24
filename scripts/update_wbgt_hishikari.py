import json
import urllib.request
import urllib.parse
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

OUTPUT = Path("wbgt_hishikari.json")
JST = ZoneInfo("Asia/Tokyo")

POINT = 88081
LOCATION = "大口"

BASE_URL = "https://www.wbgt.env.go.jp/api/v1/"


def get_api(endpoint, params):
    url = BASE_URL + endpoint + "?" + urllib.parse.urlencode(params)

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "WBGT-Dashboard/1.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def parse_time(value):
    return datetime.strptime(
        value, "%Y/%m/%d %H:%M:%S"
    ).replace(tzinfo=JST)


def main():
    now = datetime.now(JST)

    result = {
        "status": "unavailable",
        "wbgt": None,
        "level": None,
        "location": LOCATION,
        "point": POINT,
        "observation_time": None,
        "forecast": [],
        "updated_at": now.isoformat(),
        "message": ""
    }

    # 提供期間外
    # 2026年度の日付を使用。次年度は公式発表に合わせて更新する
    if not (
        datetime(2026, 4, 22).date()
        <= now.date()
        <= datetime(2026, 10, 21).date()
    ):
        result["status"] = "out_of_season"
        result["message"] = "公式WBGT情報の提供期間外"

    else:
        # 実況推定値
        try:
            params = {
                "location_type": 1,
                "date_search_type": 1,
                "wbgt_nos": POINT,
                "data_type": 0,
                "range_date_from": (
                    now - timedelta(hours=6)
                ).strftime("%Y%m%d%H%M%S"),
                "range_date_to": now.strftime("%Y%m%d%H%M%S")
            }

            data = get_api("getSurveyData", params)

            if data.get("status") != "success":
                raise ValueError("実況データ取得失敗")

            observations = []

            for item in data.get("data", []):
                if str(item.get("wbgt_no")) != str(POINT):
                    continue

                try:
                    observation_time = parse_time(
                        item["observation_time"]
                    )

                    wbgt = float(item["wbgt_WO"])

                    if (
                        0 <= (now - observation_time).total_seconds()
                        <= 3 * 3600
                    ):
                        observations.append(
                            (observation_time, wbgt)
                        )

                except (KeyError, ValueError, TypeError):
                    continue

            if observations:
                latest = max(observations, key=lambda x: x[0])

                result["wbgt"] = latest[1]
                result["observation_time"] = latest[0].isoformat()
                result["status"] = "ok"

        except Exception as error:
            print("実況取得エラー:", error)

        # 予測値
        try:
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
                raise ValueError("予測データ取得失敗")

            forecasts = []

            for item in data.get("data", []):
                if str(item.get("wbgt_no")) != str(POINT):
                    continue

                try:
                    forecast_time = parse_time(
                        item["forecast_time"]
                    )

                    value = float(item["forecast_val"]) / 10

                    if forecast_time >= now:
                        forecasts.append({
                            "time": forecast_time.isoformat(),
                            "wbgt": value
                        })

                except (KeyError, ValueError, TypeError):
                    continue

            forecasts.sort(key=lambda x: x["time"])

            result["forecast"] = forecasts

            if result["status"] != "ok" and forecasts:
                result["status"] = "forecast_only"

        except Exception as error:
            print("予測取得エラー:", error)

        if result["status"] == "ok":
            result["message"] = "実況値・予測値を更新しました"
        elif result["status"] == "forecast_only":
            result["message"] = "予測値のみ取得しました"
        else:
            result["message"] = "有効なWBGTデータを取得できません"

    OUTPUT.write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(result["message"])


if __name__ == "__main__":
    main()
