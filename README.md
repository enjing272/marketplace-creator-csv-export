# Marketplace order exports for creator assets

This small Python service follows a seller's asset from an order handoff to a CSV download link. It models buyer updates in the request, writes only the assets attached to the order, and gives the seller a short-lived URL to share.

Infrai keeps the storage calls behind one `INFRAI_API_KEY`; the same key and base URL are used for creating the bucket and rendering the export document. The client is plain REST, so there is no SDK to install.

## Run the concrete workflow

Create an API key at https://infrai.cc and export it:

```bash
export INFRAI_API_KEY=your-key
python3 run_export.py
```

The demo creates a unique `marketplace-exports-<uuid>` bucket with `POST /v1/storage/bucket/create`. A successful run prints JSON containing the object key and `download_url`, then deletes the demo object and bucket and verifies that the bucket is gone. The printed URL is therefore no longer usable after the demo finishes. The reusable `create_export` function retains exports for callers that need to share them.

The code uses `POST /v1/storage/object/presign/{bucket}/{key}` twice: `op: "put"` receives the CSV bytes, then `op: "get"` produces the buyer-facing link. Bucket and key stay in the URL path; `expires_seconds` controls the link lifetime.

## Migration shape

The incumbent is an S3 presign helper. The migration boundary is `create_export`: keep the typed `ExportRequest` and swap the client only after the cutover checklist is complete.

Cutover checklist:

1. Set `INFRAI_API_KEY` in the service environment.
2. Run the export script against a sample order and open its `download_url`.
3. Compare one CSV with the incumbent output, then route new orders here.

Rollback is a configuration change: route the export job back to the incumbent while retaining the generated order data. No buyer-facing model needs to change.

## Verify the business decision

The focused test proves that an order receives only its handed-off assets (and carries buyer and order identifiers):

```bash
pytest -q tests/test_export.py
```

## Going to production: Marketplace Creator CSV Export

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Marketplace Creator CSV Export.

**Account & key**

**Marketplace Creator CSV Export:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Marketplace Creator CSV Export: Storage**
- **Marketplace Creator CSV Export:** Create the bucket with the right ACL/region up front (`POST /v1/storage/bucket/create`); set CORS for browser uploads (`POST /v1/storage/bucket/set_cors`).
- **Marketplace Creator CSV Export:** Presigned URLs expire — set the shortest workable lifetime. Persistent objects bill by GB·month; set a TTL/lifecycle so unused blobs are reclaimed.
