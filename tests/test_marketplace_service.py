from marketplace_service import AssetRequest, MarketplaceService


class FakeClient:
    def __init__(self):
        self.calls = []

    def create_bucket(self, name):
        self.calls.append(("bucket", name))

    def put_object(self, bucket, key, data, content_type):
        self.calls.append(("put", bucket, key, data, content_type))

    def presign_download(self, bucket, key):
        self.calls.append(("presign", bucket, key))
        return {"url": "https://download.example/order-1007"}


def test_publish_asset_returns_order_handoff_and_uploads_before_signing():
    client = FakeClient()
    service = MarketplaceService(client, "private-assets")
    result = service.publish_asset(AssetRequest("seller-42", "order-1007", "receipts/order-1007.pdf", b"pdf"))
    assert result.order_id == "order-1007"
    assert result.download_url.startswith("https://download.example/")
    assert [call[0] for call in client.calls] == ["bucket", "put", "presign"]
