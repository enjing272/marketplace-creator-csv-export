from src.marketplace_export import ExportRequest, OrderHandoff, SellerAsset, render_csv


def test_export_contains_only_assets_handed_to_buyer():
    request = ExportRequest(
        "seller-1",
        OrderHandoff("order-1", "buyer-1", ("keep",)),
        (SellerAsset("keep", "Soundtrack", 500), SellerAsset("skip", "Draft", 100)),
    )
    csv = render_csv(request)
    assert "keep,Soundtrack,500,buyer-1,order-1" in csv
    assert "skip," not in csv

