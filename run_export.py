import json
import time
import uuid

from src.marketplace_export import ExportRequest, InfraiClient, InfraiError, OrderHandoff, SellerAsset, create_export


def main() -> None:
    request = ExportRequest(
        seller_id="studio-17",
        order=OrderHandoff("order-2048", "buyer-9", ("video-pack",)),
        assets=(SellerAsset("video-pack", "Creator video pack", 2400),),
    )
    client = InfraiClient()
    bucket = "marketplace-exports-" + uuid.uuid4().hex[:12]
    key = f"{request.seller_id}/{request.order.order_id}.csv"
    try:
        print(json.dumps(create_export(request, client, bucket), indent=2))
    finally:
        try:
            client.call("DELETE", f"/v1/storage/object/delete/{bucket}/{key}")
        except InfraiError as exc:
            if exc.status != 404:
                raise
        try:
            client.call("DELETE", f"/v1/storage/bucket/delete/{bucket}")
        except InfraiError as exc:
            if exc.status != 404:
                raise
        for attempt in range(5):
            try:
                client.call("GET", f"/v1/storage/object/list/{bucket}")
            except InfraiError as exc:
                if exc.status != 404:
                    raise
                break
            time.sleep(2)
        else:
            raise RuntimeError(f"Bucket still exists after cleanup: {bucket}")


if __name__ == "__main__":
    main()

