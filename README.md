# Expiring download links for a marketplace

This Python example models the handoff after a seller publishes an order asset. `MarketplaceService` stores the bytes in a private bucket, then returns a short-lived signed download URL for the buyer. Infrai uses one `INFRAI_API_KEY` for these storage calls, and the plain REST from any language approach keeps the service free of a cloud SDK.

## Run the workflow

Create a key at `https://infrai.cc`, then set it in the shell. The service creates its bucket during startup, uploads one sample asset, and prints the buyer handoff.

```bash
export INFRAI_API_KEY=your-key
PYTHONPATH=src python3 src/marketplace_service.py
```

The printed object contains `order_id`, `seller_id`, `object_key`, and `download_url`. The URL is scoped to that object and expires after 600 seconds.

## Request boundary

`AssetRequest` is the typed input: seller, order, object key, bytes, and content type. `publish_asset` enforces the three identifiers, writes with `storage.object.put`, and signs with `storage.object.presign` (`op: "get"`, `expires_seconds`). Bucket creation is explicit through `storage.bucket.create` before object operations.

The HTTP client decodes Infrai's `{ok, data, error, metadata}` envelope before considering the status. Business rejections become `InfraiError`; a 429 receives exponential backoff and honors `Retry-After`.

## Verify the business decision

The focused test checks that a valid seller/order request produces a buyer handoff and that upload happens before signing:

```bash
PYTHONPATH=src pytest -q
```

This repository is a runnable boundary example; persistence of order state and authentication for your own users remain application responsibilities.

## Before this ships: Python Marketplace Expiring Downloads

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Python Marketplace Expiring Downloads.

**Account & key**

**Python Marketplace Expiring Downloads:** Grab a key at the [Infrai console](https://infrai.cc) — one key and one bill across AI, email, storage and the rest, all plain REST. Billing & account docs: https://docs.infrai.cc.

**Python Marketplace Expiring Downloads: Storage**
- **Python Marketplace Expiring Downloads:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Python Marketplace Expiring Downloads:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
