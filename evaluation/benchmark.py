"""Versioned synthetic development evaluation. No key, provider or private data."""
from datetime import datetime, timezone
import json
import hashlib
from pathlib import Path
import re
import tempfile

from app.config import DEMO_DIR, Settings
from app.ingest import extract
from app.qa import answer, validate_answer
from app.store import Store


def contains_value(text, value):
    return bool(re.search(r'(?<![\w.,])' + re.escape(value) + r'(?![\w.,])', text))


def evaluate():
    cases = json.loads(Path(__file__).with_name('structured_cases.json').read_text(encoding='utf-8'))
    corpus = DEMO_DIR / 'investment'
    manifest = json.loads((corpus / 'manifest.json').read_text(encoding='utf-8'))
    corpus_hash = hashlib.sha256()
    corpus_hash.update((corpus / 'manifest.json').read_bytes())
    for item in manifest:
        corpus_hash.update(item['file'].encode())
        corpus_hash.update((corpus / item['file']).read_bytes())
    cases_hash = hashlib.sha256(Path(__file__).with_name('structured_cases.json').read_bytes()).hexdigest()
    rows, ranks, answer_results, citation_results, latencies = [], [], [], [], []
    with tempfile.TemporaryDirectory(prefix='docuguia-benchmark-') as directory:
        settings = Settings(root=Path(directory))
        store = Store(settings.db)
        for item in manifest:
            raw = (corpus / item['file']).read_bytes()
            chunks, warnings = extract(item['file'], raw)
            store.add(item['file'], raw, item, chunks, warnings)
        for case in cases:
            result = answer(store, settings, case['question'], 'all', case['status'], 'local', project=case['project'])
            sources, claims = result['sources'], result['claims']
            failures = []
            rank = None
            if case.get('expected_file'):
                def expected(source):
                    return (source['filename'] == case['expected_file'] and
                            all(x in source['text'] for x in case.get('evidence', [])) and
                            (not case.get('expected_value') or contains_value(source['text'], case['expected_value'])))
                rank = next((i for i, source in enumerate(sources, 1) if expected(source)), None)
                ranks.append(rank)
                if rank is None:
                    failures.append('expected_evidence_not_retrieved')
            status = case.get('expected_status', 'answered')
            if result['status'] != status:
                failures.append('status')
            if case.get('expected_value'):
                correct = bool(claims and contains_value(claims[0]['text'], case['expected_value']) and
                               any(s['source_id'] == claims[0]['source_id'] and expected(s) for s in sources))
                answer_results.append(correct)
                if not correct:
                    failures.append('exact_value_or_scope')
            if case.get('claim_values'):
                if not all(any(contains_value(c['text'], v) for c in claims) for v in case['claim_values']):
                    failures.append('conflicting_values')
            if case.get('no_claims') and claims:
                failures.append('should_abstain')
            if claims:
                verified, _ = validate_answer({'status': result['status'], 'claims': claims}, sources)
                okay = verified != 'unverified'
                cited = [s for s in sources if any(c['source_id'] == s['source_id'] for c in claims)]
                if case.get('page'):
                    okay &= all(s['page'] == case['page'] for s in cited)
                if case.get('section'):
                    okay &= all(case['section'] in s['section'] for s in cited)
                citation_results.append(bool(okay))
                if not okay:
                    failures.append('literal_citation_or_location')
            latencies.append(result['elapsed_ms'])
            rows.append({'id': case['id'], 'passed': not failures, 'status': result['status'],
                         'rank': rank, 'failures': failures, 'elapsed_ms': result['elapsed_ms'],
                         'retrieved_files': [s['filename'] for s in sources]})
        assert store.usage() == 0
    return {'generated_at': datetime.now(timezone.utc).isoformat(), 'version': '0.3.0',
            'kind': 'synthetic_development_evaluation', 'api_calls': 0,
            'corpus_sha256': corpus_hash.hexdigest(), 'cases_sha256': cases_hash,
            'passed': sum(row['passed'] for row in rows), 'total': len(rows),
            'retrieval': {'cases': len(ranks), 'recall_at_6': round(sum(r is not None for r in ranks) / len(ranks), 4),
                          'mrr_at_6': round(sum(1 / r for r in ranks if r) / len(ranks), 4)},
            'explicit_table_answers': {'cases': len(answer_results), 'correct': sum(answer_results)},
            'citation_and_location_checks': {'cases': len(citation_results), 'passed': sum(citation_results)},
            'latency_ms': {'median': sorted(latencies)[len(latencies)//2], 'max': max(latencies)},
            'limitations': 'Invented development cases, used during implementation; not held out, not a general accuracy estimate. '
                           'Checks explicit values/scope and literal provenance, not Gemini generation or semantic entailment. '
                           'DOCX page conversion and OCR are not evaluated here.', 'cases': rows}


def main():
    from app.cli import main as cli
    import sys
    sys.argv.insert(1, 'evaluate')
    cli()


if __name__ == '__main__':
    main()
