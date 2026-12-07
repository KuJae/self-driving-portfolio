"""
국민연금(NPS) 모드용 한국 거시지표를 한국은행 경제통계시스템(ECOS) Open API에서 받아
backend/data/kr_macro_latest.json에 저장합니다.

  cd backend && python scripts/fetch_kr_macro.py

수집 지표 (ECOS 통계코드):
  1. 722Y001 / 0101000 : 한국은행 기준금리 (월)
  2. 901Y009 / 0       : 소비자물가지수 총지수 (월, 2020=100) → 전년동월비(YoY %) 산출
  3. 731Y003 / 0000003 : 원/달러 환율 종가 15:30 (일)

API 키: 환경변수 ECOS_API_KEY가 있으면 사용하고, 없으면 ECOS 공개 샘플 키('sample', 요청당 10건 한도)를 씁니다.
배포 서버는 인터넷에서 받지 않고 이 스크립트가 만든 JSON만 읽습니다 (FRED 스크립트와 같은 방식).
"""

import json
import os
import urllib.request
from datetime import date, timedelta
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
OUT_JSON = BACKEND / "data" / "kr_macro_latest.json"
API_KEY = os.environ.get("ECOS_API_KEY", "sample")
URL = "https://ecos.bok.or.kr/api/StatisticSearch/{key}/json/kr/1/10/{code}/{cycle}/{start}/{end}/{item}"


def fetch_rows(code: str, cycle: str, start: str, end: str, item: str) -> list:
    url = URL.format(key=API_KEY, code=code, cycle=cycle, start=start, end=end, item=item)
    with urllib.request.urlopen(url, timeout=20) as resp:
        payload = json.load(resp)
    if "StatisticSearch" not in payload:
        raise RuntimeError(f"ECOS 응답 오류 ({code}): {payload}")
    return [(r["TIME"], float(r["DATA_VALUE"])) for r in payload["StatisticSearch"]["row"]]


def ym(d: date) -> str:
    return d.strftime("%Y%m")


def main() -> None:
    today = date.today()
    this_month = today.replace(day=1)
    months_ago = lambda n: (this_month - timedelta(days=31 * n)).replace(day=1)  # noqa: E731

    # 1) 한국은행 기준금리: 최근 6개월 중 마지막 값
    bok_time, bok = fetch_rows("722Y001", "M", ym(months_ago(5)), ym(this_month), "0101000")[-1]

    # 2) 소비자물가 YoY: 최신 월 지수 / 12개월 전 지수 - 1
    cpi_recent = fetch_rows("901Y009", "M", ym(months_ago(5)), ym(this_month), "0")
    cpi_time, cpi_now = cpi_recent[-1]
    y, m = int(cpi_time[:4]), int(cpi_time[4:])
    prev_key = f"{y - 1}{m:02d}"
    cpi_prev = fetch_rows("901Y009", "M", prev_key, prev_key, "0")[-1][1]
    cpi_yoy = round((cpi_now / cpi_prev - 1.0) * 100.0, 2)

    # 3) 원/달러 환율: 최근 9일 중 마지막 종가 (샘플 키는 요청당 10건까지라 기간을 짧게)
    fx_rows = fetch_rows(
        "731Y003", "D", (today - timedelta(days=9)).strftime("%Y%m%d"), today.strftime("%Y%m%d"), "0000003"
    )
    fx_time, krw = fx_rows[-1]

    out = {
        "source": "한국은행 경제통계시스템(ECOS) Open API",
        "fetched_at": today.isoformat(),
        "indicators": {
            "BOK_RATE": {"stat_code": "722Y001/0101000", "value": bok, "as_of": f"{bok_time[:4]}-{bok_time[4:]}"},
            "KR_CPI": {"stat_code": "901Y009/0 (YoY 산출)", "value": cpi_yoy, "as_of": f"{cpi_time[:4]}-{cpi_time[4:]}"},
            "KRW_USD": {
                "stat_code": "731Y003/0000003",
                "value": krw,
                "as_of": f"{fx_time[:4]}-{fx_time[4:6]}-{fx_time[6:]}",
            },
        },
    }
    OUT_JSON.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  저장: {OUT_JSON.relative_to(BACKEND)}")
    for k, v in out["indicators"].items():
        print(f"  {k}: {v['value']} ({v['as_of']})")


if __name__ == "__main__":
    main()
