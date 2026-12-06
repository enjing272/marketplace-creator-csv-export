import pytest

import run_export
from src.marketplace_export import InfraiError


@pytest.mark.parametrize('export_fails', [False, True])
def test_demo_cleans_up_even_when_export_fails(monkeypatch, export_fails):
    calls = []
    checks = iter([{}, InfraiError('STORAGE_BUCKET_NOT_FOUND', {}, 404)])

    class Client:
        def call(self, method, path):
            calls.append((method, path))
            if method == 'GET':
                result = next(checks)
                if isinstance(result, Exception):
                    raise result
                return result

    def export(request, client, bucket):
        assert bucket.startswith('marketplace-exports-')
        assert len(bucket) < 46
        if export_fails:
            raise ValueError('export failed')
        return {'key': 'demo', 'download_url': 'demo'}

    monkeypatch.setattr(run_export, 'InfraiClient', Client)
    monkeypatch.setattr(run_export, 'create_export', export)
    monkeypatch.setattr(run_export.time, 'sleep', lambda _: None)
    if export_fails:
        with pytest.raises(ValueError, match='export failed'):
            run_export.main()
    else:
        run_export.main()
    assert [method for method, _ in calls] == ['DELETE', 'DELETE', 'GET', 'GET']
    assert '/storage/object/delete/' in calls[0][1]
    assert '/storage/bucket/delete/' in calls[1][1]
