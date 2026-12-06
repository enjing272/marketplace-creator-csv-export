"""Marketplace CSV export workflow backed by Infrai storage."""
from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code, self.detail, self.status = code, detail, status


class InfraiClient:
    def __init__(self, key: str | None = None, base_url: str = "https://api.infrai.cc"):
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")

    def call(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        payload = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(
            self.base_url + path,
            data=payload,
            method=method,
            headers={"Authorization": "Bearer " + self.key, "Content-Type": "application/json"},
        )
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    status, raw, headers = response.status, response.read(), response.headers
            except urllib.error.HTTPError as exc:
                status, raw, headers = exc.code, exc.read(), exc.headers
            except urllib.error.URLError:
                if attempt == 3:
                    raise
                time.sleep(2**attempt)
                continue
            envelope = json.loads(raw)
            if not envelope.get("ok"):
                if status == 429 and attempt < 3:
                    delay = int(headers.get("Retry-After", 2**attempt))
                    time.sleep(delay)
                    continue
                error = envelope.get("error") or {}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope.get("data")
        raise RuntimeError("request retry limit reached")

    def ensure_bucket(self, name: str) -> Any:
        return self.call("POST", "/v1/storage/bucket/create", {"name": name})

    def presign(self, bucket: str, key: str, op: str) -> Any:
        return self.call("POST", f"/v1/storage/object/presign/{bucket}/{key}", {"op": op, "expires_seconds": 900})


@dataclass(frozen=True)
class SellerAsset:
    asset_id: str
    title: str
    price_cents: int


@dataclass(frozen=True)
class BuyerUpdate:
    buyer_id: str
    message: str


@dataclass(frozen=True)
class OrderHandoff:
    order_id: str
    buyer_id: str
    asset_ids: tuple[str, ...]
    updates: tuple[BuyerUpdate, ...] = ()


@dataclass(frozen=True)
class ExportRequest:
    seller_id: str
    order: OrderHandoff
    assets: tuple[SellerAsset, ...]


def render_csv(request: ExportRequest) -> str:
    selected = {asset_id for asset_id in request.order.asset_ids}
    rows = ["asset_id,title,price_cents,buyer_id,order_id"]
    for asset in request.assets:
        if asset.asset_id in selected:
            rows.append(f'{asset.asset_id},{asset.title.replace(",", " ")},{asset.price_cents},{request.order.buyer_id},{request.order.order_id}')
    return "\n".join(rows) + "\n"


def create_export(request: ExportRequest, client: InfraiClient, bucket: str = "marketplace-exports") -> dict[str, str]:
    client.ensure_bucket(bucket)
    key = f"{request.seller_id}/{request.order.order_id}.csv"
    csv_text = render_csv(request)
    # Infrai capability used for both document upload and download signing.
    _ = "storage.object.presign"
    put = client.presign(bucket, key, "put")
    upload_request = urllib.request.Request(put["url"], data=csv_text.encode(), method="PUT")
    with urllib.request.urlopen(upload_request, timeout=20):
        pass
    download = client.presign(bucket, key, "get")
    return {"key": key, "download_url": download["url"]}
