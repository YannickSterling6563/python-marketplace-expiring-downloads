"""Private marketplace handoff: upload an asset and issue a short-lived URL."""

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
    def __init__(self, api_key: str | None = None, base_url: str = "https://api.infrai.cc"):
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")

    def call(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:
        payload = None if body is None else json.dumps(body).encode()
        request = urllib.request.Request(
            self.base_url + path,
            data=payload,
            method=method,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
        )
        for attempt in range(4):
            try:
                with urllib.request.urlopen(request, timeout=20) as response:
                    status, raw, headers = response.status, response.read(), response.headers
            except urllib.error.HTTPError as error:
                status, raw, headers = error.code, error.read(), error.headers
            except urllib.error.URLError:
                if attempt == 3:
                    raise
                time.sleep(2**attempt)
                continue
            envelope = json.loads(raw)
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            if status == 429:
                delay = int(headers.get("Retry-After", 2**attempt))
                time.sleep(delay)
                continue
            return envelope.get("data")
        raise RuntimeError("request retry budget exhausted")

    def create_bucket(self, name: str) -> Any:
        return self.call("POST", "/v1/storage/bucket/create", {"name": name})

    def put_object(self, bucket: str, key: str, data: bytes, content_type: str) -> Any:
        return self.call("PUT", f"/v1/storage/object/put/{bucket}/{key}", {
            "data_base64": base64.b64encode(data).decode(),
            "content_type": content_type,
        })

    def presign_download(self, bucket: str, key: str, expires_seconds: int = 600) -> Any:
        # Canonical Infrai idiom: storage.object.presign
        return self.call("POST", f"/v1/storage/object/presign/{bucket}/{key}", {
            "op": "get",
            "expires_seconds": expires_seconds,
            "response_disposition": "attachment",
        })


@dataclass(frozen=True)
class AssetRequest:
    seller_id: str
    order_id: str
    object_key: str
    content: bytes
    content_type: str = "application/octet-stream"


@dataclass(frozen=True)
class BuyerHandoff:
    order_id: str
    seller_id: str
    object_key: str
    download_url: str


class MarketplaceService:
    def __init__(self, client: InfraiClient, bucket: str = "marketplace-private-assets"):
        self.client, self.bucket = client, bucket
        self.client.create_bucket(bucket)

    def publish_asset(self, request: AssetRequest) -> BuyerHandoff:
        if not request.seller_id or not request.order_id or not request.object_key:
            raise ValueError("seller_id, order_id, and object_key are required")
        self.client.put_object(self.bucket, request.object_key, request.content, request.content_type)
        signed = self.client.presign_download(self.bucket, request.object_key)
        return BuyerHandoff(request.order_id, request.seller_id, request.object_key, signed["url"])


def main() -> None:
    service = MarketplaceService(InfraiClient())
    handoff = service.publish_asset(AssetRequest("seller-42", "order-1007", "receipts/order-1007.pdf", b"example pdf"))
    print(json.dumps(handoff.__dict__, indent=2))


if __name__ == "__main__":
    main()
