"""Behavioral checks for scope, numerical grounding, versions and async I/O."""
import asyncio
import json

from fastapi.testclient import TestClient
import httpx
import pytest

from app.config import Settings
from app.main import create_app
from app.qa import ProviderError, answer, call_gemini_async, validate_answer
from app.tableqa import extract_table_answer
from evaluation.benchmark import evaluate


@pytest.fixture
def client(tmp_path, monkeypatch):
    for name in ('GEMINI_API_KEY', 'GEMINI_MODEL', 'GEMINI_FREE_TIER_CONFIRMED'):
        monkeypatch.delenv(name, raising=False)
    return TestClient(create_app(Settings(root=tmp_path), converter=None))


def upload(client, text, *, project='A', **metadata):
    data = {'title': 'Inventario', 'status': 'current', 'project': project, **metadata}
    r = client.post('/api/documents', files={'file': ('inventario.csv', text.encode())}, data=data)
    r.raise_for_status()
    return r.json()['id']


def ask(client, question, **scope):
    r = client.post('/api/ask', json={'question': question, **scope})
    r.raise_for_status()
    return r.json()


def test_project_and_document_filters_apply_before_generation(client):
    a = upload(client, 'Sede,Equipo,Cantidad\nAmazonía,Switches,9')
    b = upload(client, 'Sede,Equipo,Cantidad\nAmazonía,Switches,99', project='B')
    for scope, expected, value in [({'project': 'A'}, a, '9'), ({'document_ids': [b]}, b, '99')]:
        r = ask(client, '¿Cuántos switches hay en Amazonía?', **scope)
        assert r['status'] == 'answered'
        assert r['claims'][0]['text'].startswith('Cantidad: ' + value + ' ')
        assert {s['document_id'] for s in r['sources']} == {expected}
        assert not r['api_called']
    r = ask(client, '¿Cuántos switches hay en Amazonía?', project='A', document_ids=[b])
    assert r['status'] == 'filtered' and not r['claims']


def test_explicit_total_is_used_and_partial_rows_are_never_summed(client):
    upload(client, 'Sede,Equipo,Cantidad,Unidad\nLitoral,Switches,8,unidades\nLitoral,Puntos de acceso,13,unidades')
    r = ask(client, '¿Cuántos equipos hay en Litoral?', project='A')
    assert r['status'] == 'matches' and not r['claims']
    upload(client, 'Sede,Equipo,Cantidad,Unidad\nLitoral,Total equipos,21,unidades', version='2')
    r = ask(client, '¿Cuántos equipos hay en Litoral?', project='A')
    assert r['status'] == 'answered' and r['claims'][0]['text'].startswith('Cantidad: 21')
    assert 'Total equipos' in r['claims'][0]['quote']
    assert not ask(client, 'Suma todos los equipos de Litoral', project='A')['claims']


def test_national_total_cannot_answer_a_regional_question(client):
    upload(client, 'Sede,Equipo,Cantidad\nNacional,Impresoras,40')
    r = ask(client, '¿Cuántas impresoras tiene Amazonía?', project='A')
    assert r['status'] == 'matches' and not r['claims']


def test_same_entity_conflict_preserves_both_versions_and_draft_label(client):
    upload(client, 'Sede,Equipo,Cantidad\nLitoral,Switches,8', family='red')
    upload(client, 'Sede,Equipo,Cantidad\nLitoral,Switches,10', family='red', version='2', status='draft')
    r = ask(client, '¿Cuántos switches hay en Litoral?', project='A')
    assert r['status'] == 'conflict' and len(r['claims']) == 2
    assert any(c['text'].startswith('En el borrador') for c in r['claims'])
    assert ask(client, '¿Cuántos switches hay en Litoral?', project='A', status='current')['status'] == 'answered'


def test_failed_metadata_validation_never_changes_cloud_permission(client):
    docid = upload(client, 'Sede,Equipo,Cantidad\nLitoral,Switches,8')
    r = client.patch('/api/documents/' + docid, json={'status': 'historical', 'allow_cloud': True, 'project': 'mal\ntexto'})
    assert r.status_code == 400
    doc = client.get('/api/documents').json()['documents'][0]
    assert not doc['allow_cloud'] and doc['status'] == 'current' and doc['project'] == 'A'


def test_extraction_inspection_and_privacy_safe_diagnostics(client):
    docid = upload(client, 'Sede,Equipo,Cantidad\nLitoral,Switches,8')
    chunks = client.get(f'/api/documents/{docid}/chunks?limit=1').json()['chunks']
    assert len(chunks) == 1 and chunks[0]['kind'] == 'table'
    assert client.get(f'/api/documents/{docid}/chunks?limit=101').status_code == 400
    assert client.get('/api/documents/' + '0'*32 + '/chunks').status_code == 404
    assert client.get('/healthz').json()['status'] == 'ok'
    assert client.get('/api/diagnostics').json()['table_chunks'] == 1
    ask(client, '¿Cuántos switches hay en Litoral?', project='A')
    store = client.app.state.store
    with store.connect() as db:
        trace = dict(db.execute('SELECT * FROM traces').fetchone())
    assert trace['status'] == 'answered' and len(trace['query_hash']) == 64
    assert 'Litoral' not in json.dumps(trace) and 'text' not in trace


@pytest.mark.parametrize('claim,quote,expected', [
    ('Cantidad: 50 equipos.', 'El inventario registra 5.0 equipos para la prueba ficticia.', 'unverified'),
    ('Cantidad: 9 equipos.', 'El inventario registra 10 equipos para la sede del Litoral.', 'unverified'),
    ('Cantidad: 10 equipos.', 'El inventario registra 10 equipos para la sede del Litoral.', 'answered'),
    ('Saldo: -50 COP.', 'El saldo registrado de la cuenta es 50 COP en el ejemplo.', 'unverified'),
])
def test_real_quote_does_not_authorize_invented_numbers(claim, quote, expected):
    source = {'source_id': 'S1', 'document_id': 'a', 'text': quote}
    status, _ = validate_answer({'status': 'answered', 'claims': [{'text': claim, 'quote': quote, 'source_id': 'S1'}]}, [source])
    assert status == expected


def test_project_filter_keeps_private_documents_out_of_provider(client, tmp_path):
    docid = upload(client, 'Componente,Cantidad\nMarcadorPrivado,37')
    store = client.app.state.store
    result = answer(store, Settings(root=tmp_path), 'MarcadorPrivado', 'all', 'active', 'gemini',
                    provider=lambda *_: pytest.fail('Private document reached provider'), project='A')
    assert result['status'] == 'cloud_permission_required' and store.usage() == 0


def test_fictional_investment_example_is_separate_and_idempotent(client):
    assert client.post('/api/demo/investment').json()['added'] == 9
    assert client.post('/api/demo/investment').json()['added'] == 0
    r = ask(client, '¿Cuántos equipos hay en Amazonía?', project='Aurora · ficticio', status='current')
    assert r['claims'][0]['text'].startswith('Cantidad: 23')
    cited = next(s for s in r['sources'] if s['source_id'] == r['claims'][0]['source_id'])
    assert cited['page'] == 2 and cited['section'] == '2. Cantidades por sede'
    assert client.get(cited['preview_url']).content.startswith(b'%PDF')
    assert client.app.state.store.usage() == 0


@pytest.mark.parametrize('response', [None, {'candidates': []}, {'candidates': [None]}, {'candidates': [{'finishReason': 'MAX_TOKENS'}]}])
def test_async_provider_handles_malformed_responses_without_secret(monkeypatch, response):
    original = httpx.AsyncClient
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json=response))
    monkeypatch.setattr('app.qa.httpx.AsyncClient', lambda **kw: original(transport=transport, **kw))
    with pytest.raises(ProviderError) as exc:
        asyncio.run(call_gemini_async({'model': 'test-model', 'api_key': 'FAKE_SECRET'}, 'test', []))
    assert 'FAKE_SECRET' not in str(exc.value)


def test_async_provider_quota_is_not_retried(monkeypatch):
    original, requests = httpx.AsyncClient, []
    def transport(request):
        requests.append(request)
        return httpx.Response(429, json={'error': {'message': 'FAKE_SECRET'}})
    monkeypatch.setattr('app.qa.httpx.AsyncClient', lambda **kw: original(transport=httpx.MockTransport(transport), **kw))
    with pytest.raises(ProviderError, match='cuota'):
        asyncio.run(call_gemini_async({'model': 'test-model', 'api_key': 'FAKE_SECRET'}, 'test', []))
    assert len(requests) == 1


def test_async_api_generation_and_cache_share_permission_checks(client, tmp_path, monkeypatch):
    tmp_path.joinpath('.env').write_text('GEMINI_API_KEY=FAKE_ONLY\nGEMINI_FREE_TIER_CONFIRMED=true\n', encoding='utf-8')
    allowed = upload(client, 'Sede,Equipo,Cantidad\nLitoral,Switches,8', allow_cloud='true')
    upload(client, 'Sede,Equipo,Cantidad\nLitoral,Switches,99', project='Private', allow_cloud='false')
    original, requests = httpx.AsyncClient, []
    def transport(request):
        body = json.loads(request.content)
        sources = json.loads(body['contents'][0]['parts'][0]['text'])['sources']
        assert all('99' not in s['text'] for s in sources)
        assert request.headers['x-goog-api-key'] == 'FAKE_ONLY'
        requests.append(request)
        payload = {'status': 'answered', 'claims': [{'source_id': sources[0]['source_id'],
                   'text': 'Cantidad: 8 equipos.', 'quote': sources[0]['text']}]}
        return httpx.Response(200, json={'candidates': [{'finishReason': 'STOP', 'content': {'parts': [{'text': json.dumps(payload)}]}}]})
    monkeypatch.setattr('app.qa.httpx.AsyncClient', lambda **kw: original(transport=httpx.MockTransport(transport), **kw))
    first = ask(client, '¿Cuántos switches hay en Litoral?', mode='gemini', project='A')
    second = ask(client, '¿Cuántos switches hay en Litoral?', mode='gemini', project='A')
    assert first['api_called'] and first['status'] == 'answered'
    assert second['cached'] and not second['api_called']
    assert first['request_id'] != second['request_id'] and len(requests) == 1
    assert client.app.state.store.usage() == 1
    assert {s['document_id'] for s in first['sources']} == {allowed}


def test_blocking_provider_does_not_block_health_endpoint(tmp_path):
    settings = Settings(root=tmp_path)
    tmp_path.joinpath('.env').write_text('GEMINI_API_KEY=FAKE_ONLY\nGEMINI_FREE_TIER_CONFIRMED=true\n', encoding='utf-8')
    import threading
    entered, release = threading.Event(), threading.Event()
    def provider(config, question, sources):
        entered.set()
        assert release.wait(5)
        return {'status': 'insufficient', 'claims': []}, {}
    app = create_app(settings, provider=provider, converter=None)
    with TestClient(app) as client:
        upload(client, 'Sede,Equipo,Cantidad\nLitoral,Switches,8', allow_cloud='true')
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(ask, client, 'Switches Litoral', mode='gemini')
            assert entered.wait(5)
            try:
                assert client.get('/healthz').status_code == 200
            finally:
                release.set()
            assert future.result()['api_called']


def test_structured_development_evaluation_is_reproducible():
    report = evaluate()
    assert report['passed'] == report['total'] == 40 and report['api_calls'] == 0
    assert report['explicit_table_answers'] == {'cases': 32, 'correct': 32}


def test_repeated_title_matches_cannot_hide_a_relevant_table_row(tmp_path):
    from app.store import Store
    store = Store(tmp_path / 'test.sqlite3')
    chunks = [{'location': f'Párrafo {i}', 'text': f'Administración y contexto general del inventario número {i}.', 'kind': 'text'} for i in range(240)]
    chunks.append({'location': 'Tabla 1 · fila 2', 'text': 'Sede: Litoral | Equipo: Switches | Cantidad: 8', 'kind': 'table'})
    meta = dict(title='Switches Litoral', family='inventario', version='1', document_date='', block='general', status='current', allow_cloud=False)
    store.add('inventario.txt', b'fixture repeated titles', meta, chunks, [])
    result = store.retrieve('¿Cuántos switches hay en Litoral?')
    assert result[0]['kind'] == 'table' and 'Cantidad: 8' in result[0]['text']
