import json


def send_feishu_text(webhook_url: str, text: str, timeout: int = 10) -> tuple[int, str]:
    """Send a text message to a Feishu (Lark) bot webhook.

    Returns (status_code, response_text).
    Tries `requests` if available, falls back to `urllib`.
    """
    payload = {"msg_type": "text", "content": {"text": text}}

    try:
        import requests  # type: ignore

        resp = requests.post(webhook_url, json=payload, timeout=timeout)
        return resp.status_code, resp.text
    except ModuleNotFoundError:
        import urllib.request

        req = urllib.request.Request(
            webhook_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as r:  # nosec B310
            return r.getcode(), r.read().decode("utf-8")

