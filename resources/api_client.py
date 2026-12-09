"""Keyword generik untuk kartu "Kirim permintaan API" (Tahap 1.7 A4).

Aplikasi-agnostic: method, URL, params, header, auth, body, extract semua
datang dari kartu. Memakai `requests`; nilai secret dibungkus `Secret` agar
tidak tampil di log (dibantu listener redaksi).

Modul ini adalah library Robot Framework: fungsi publik dengan '@keyword'
menjadi keyword; nama berawalan '_' diabaikan.
"""
from __future__ import annotations

from robot.api.deco import keyword
from robot.api.types import Secret

import requests


def _plain(value):
    """Buka pembungkus Secret menjadi nilai asli (untuk dipakai, bukan dicetak)."""
    if isinstance(value, Secret):
        return str(value)
    return value


def _headers_dict(headers) -> dict:
    if not headers:
        return {}
    return {str(k): _plain(v) for k, v in dict(headers).items()}


def _timeout(value) -> float:
    text = str(value or "10s").strip().lower()
    if text.endswith("ms"):
        return float(text[:-2]) / 1000.0
    if text.endswith("s"):
        text = text[:-1]
    return float(text)


@keyword("Kirim Permintaan API")
def kirim_permintaan(
    url,
    method="GET",
    timeout="10s",
    params=None,
    headers=None,
    auth="none",
    auth_token="",
    auth_user="",
    auth_password="",
    api_key_name="",
    api_key="",
    body_type="none",
    body="",
):
    """Kirim satu permintaan HTTP dan kembalikan hasil sebagai dictionary.

    Hasil: {status: int, body: str, json: object|None, headers: dict}.
    'auth': none | token | basic | apikey.
    'body_type': none | json | form | text.
    """
    method = str(method).upper()
    hdrs = _headers_dict(headers)
    req_kwargs = {"url": str(url), "timeout": _timeout(timeout)}
    if params:
        req_kwargs["params"] = {str(k): _plain(v) for k, v in dict(params).items()}

    auth_type = str(auth or "none").lower()
    if auth_type == "token":
        hdrs.setdefault("Authorization", f"Bearer {_plain(auth_token)}")
    elif auth_type == "basic":
        req_kwargs["auth"] = (str(auth_user), str(_plain(auth_password)))
    elif auth_type == "apikey" and api_key_name:
        hdrs[str(api_key_name)] = _plain(api_key)

    bt = str(body_type or "none").lower()
    data = _plain(body) if body else ""
    if bt == "json" and data:
        import json

        req_kwargs["json"] = json.loads(str(data))
    elif bt == "form":
        pairs = [p for p in str(data).split("&") if p]
        req_kwargs["data"] = dict(p.split("=", 1) for p in pairs if "=" in p)
    elif bt == "text" and data:
        req_kwargs["data"] = str(data)

    req_kwargs["headers"] = hdrs
    resp = requests.request(method, **req_kwargs)
    try:
        parsed = resp.json()
    except ValueError:
        parsed = None
    return {
        "status": resp.status_code,
        "body": resp.text,
        "json": parsed,
        "headers": {k: v for k, v in resp.headers.items()},
    }


@keyword("Ambil Dari Respons")
def ambil_dari_respons(resp, path):
    """Ambil nilai dari hasil 'Kirim Permintaan API'.

    path: 'status' | 'body' | 'header.<nama>' | 'json.a.b.c'.
    Dianggap gagal bila jalur tidak ada.
    """
    parts = str(path).split(".")
    head = parts[0]
    if head == "status":
        cur = resp["status"]
    elif head == "body":
        cur = resp["body"]
    elif head == "header":
        cur = resp["headers"]
    elif head == "json":
        cur = resp["json"]
    else:
        raise AssertionError(f"Jalur '{path}' tidak dikenal (awali status/body/header/json)")
    for p in parts[1:]:
        if isinstance(cur, dict):
            if p not in cur:
                raise AssertionError(f"Jalur '{path}' tidak ada di respons")
            cur = cur[p]
        elif isinstance(cur, list):
            cur = cur[int(p)]
        else:
            raise AssertionError(f"Jalur '{path}' tidak bisa ditelusuri")
    return cur
