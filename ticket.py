import time
import requests
from datetime import datetime, timezone, timedelta

TOKEN = "YOUR_TOKEN_HERE"
BASE = "https://form.qun100.com"

FORM_ID = "1923647393767849984"
TZ = timezone(timedelta(hours=8))
START = datetime(2026, 12, 20, 10, 30, tzinfo=TZ)
DEADLINE = START + timedelta(seconds=10)
PROFILE_TIME = START - timedelta(seconds=5)

NAME = "李华"
GRADE = "高三"
CLASS_NUMBER = "13"

HEADERS = {
    "Authorization": TOKEN,
    "Content-Type": "application/json",
    "Client-Form-Id": FORM_ID,
    "Client-App-Id": "wxfc4ef6d539d03373",
    "ver": "3.85.0",
    "User-Agent": (
        "Mozilla/5.0 (iPhone; CPU iPhone OS 27_3 like Mac OS X) "
        "AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148 "
        "MicroMessenger/8.0.81(0x1800512e) NetType/WIFI Language/zh_CN"
    ),
    "Referer": "https://servicewechat.com/wxfc4ef6d539d03373/362/page-frame.html",
}
SUBMIT_HEADERS = {
    "X-Source-Platform": "ios",
    "X-Source-System": "iOS 27.3",
    "X-Source-Brand": "iPhone",
    "X-Source-Platform-Type": "MOBILE_WECHAT",
}


def build_payload(version):
    catalogs = [
        {"cid": "1923647394854174721", "type": "WORD", "value": NAME},
        {"cid": "1923647394858369025", "type": "WORD", "value": GRADE},
        {"cid": "1923673046115762177", "type": "WORD", "value": CLASS_NUMBER},
        {
            "cid": "1923673046115762179",
            "type": "CHOICE",
            "value": [{"cid": "1923673046115762181", "customValue": ""}],  # 参加
        },
    ]
    return {
        "fid": "",
        "subscribe": {
            "qgPso1tQCJF6E-jChXfP9bvtWFqKvN5wvMDFjCop400": 0,
            "vj0_jH-hZaQ3pSSN_icqYZt5NEZz64vlA8Q3dTfQJ68": 0,
            "9frpvZ2b6QJAUgG83Xkg8uq9g0JqjqqKJ7B7I33G7jE": 0,
        },
        "catalogs": catalogs,
        "showQuestions": [q["cid"] for q in catalogs],
        "examUsedTime": None,
        "formVersion": version,
        "userCommonInfo": {"userName": NAME},
    }


def wait_until(target):
    while True:
        remaining = (target - datetime.now(TZ)).total_seconds()
        if remaining <= 0:
            return
        time.sleep(min(remaining, 1))


def fetch_payload(session, timeout):
    profile = session.get(f"{BASE}/v1/form/{FORM_ID}/profile", timeout=timeout, allow_redirects=False)
    profile.raise_for_status()
    result = profile.json()
    if not isinstance(result, dict) or result.get("code") != 0:
        raise ValueError("Profile request failed")
    data = result.get("data")
    if not isinstance(data, dict) or data.get("formId") != FORM_ID:
        raise ValueError("Unexpected form ID")
    version = data.get("version")
    if type(version) is not int or version < 1:
        raise ValueError("Invalid form version")

    return build_payload(version)


def submit(session):
    session.headers.update(HEADERS)
    payload = None
    while True:
        remaining = (DEADLINE - datetime.now(TZ)).total_seconds()
        if remaining <= 0:
            return False
        timeout = min(2, remaining)
        try:
            if payload is None:
                payload = fetch_payload(session, timeout)
                wait_until(START)
                continue
            response, result = post_form(session, payload, timeout)
            code = result.get("code")
            if response.status_code == 200 and type(code) is int and code == 0:
                return True
        except (requests.RequestException, ValueError) as error:
            print("UNKNOWN:", error)


def post_form(session, payload, timeout):
    response = session.post(
        f"{BASE}/v1/{FORM_ID}/form_data",
        headers=SUBMIT_HEADERS,
        json=payload,
        timeout=timeout,
        allow_redirects=False,
    )
    result = response.json()
    if not isinstance(result, dict):
        raise ValueError("Invalid submission response")
    print(result)
    return response, result


def main():
    if datetime.now(TZ) >= DEADLINE:
        raise SystemExit("Submission window has closed")

    print("First attempt:", START.isoformat())
    wait_until(PROFILE_TIME)

    try:
        with requests.Session() as session:
            accepted = submit(session)
    except (requests.RequestException, ValueError) as e:
        print("UNKNOWN:", e)
        return 2

    print("SUCCESS" if accepted else "DEADLINE REACHED WITHOUT CONFIRMATION")
    return 0 if accepted else 1


if __name__ == "__main__":
    raise SystemExit(main())