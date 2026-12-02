"""Conservative, extractive table answers. No LLM, hidden totals or guessed pages."""
import re
from .retrieval import normalize, query_terms, stem

QUANTITY = {'cantidad', 'unidades', 'numero', 'total', 'existencias', 'stock'}
TIME = {'plazo', 'dias', 'duracion', 'retencion', 'conservacion'}
MONEY = {'valor', 'costo', 'precio', 'monto', 'presupuesto'}


def extract_table_answer(question, sources):
    q = normalize(question)
    if re.search(r'\b(suma|sumar|sumatoria|promedio|diferencia)\b', q):
        return None
    requested = {stem(t) for t in query_terms(question)}
    # Interrogatives are intent, not evidence anchors.
    count = bool(re.search(r'\b(cuant[oa]s?|cantidad|numero|unidades|existencias|stock)\b', q))
    time = bool(re.search(r'\b(plazo|dias|duracion|retencion|conserva|conservan)\b', q))
    money = bool(re.search(r'\b(valor|costo|precio|monto|presupuesto|cuesta)\b', q))
    field_roots = {stem(x) for x in (MONEY if money else TIME if time else QUANTITY)}
    specific = requested - field_roots - {'equipo', 'dispositivo', 'total'}
    specific -= {'tiempo', 'cuesta', 'conserva', 'conservan'}
    if not (count or time or money) or not specific:
        return None
    eligible = []
    for source in sources:
        if source.get('kind') != 'table' or not source.get('fields'):
            continue
        fields = source['fields']
        value_tokens = {stem(t) for f in fields for t in query_terms(f['value'])}
        # Every entity qualifier must appear in the row: a global total cannot
        # answer a regional question. Partial matches remain plain evidence.
        if not specific.issubset(value_tokens):
            continue
        targets = [f for f in fields if field_roots & {stem(t) for t in query_terms(f['label'])}
                   and re.search(r'\d', f['value'])]
        if len(targets) != 1:
            continue
        target = targets[0]
        context = [f"{f['label']}: {f['value']}" for f in fields if f is not target][:3]
        text = f"{target['label']}: {target['value']}" + (' — ' + '; '.join(context) if context else '') + '.'
        if source['status'] == 'draft':
            text = 'En el borrador, ' + text[0].lower() + text[1:]
        quote = source['text']
        if not 20 <= len(quote) <= 600:
            continue
        eligible.append((source, {'text': text, 'source_id': source['source_id'], 'quote': quote}, target['value'], tuple(context)))
    if not eligible:
        return None
    # Do not choose between distinct rows/items or sum a partial result set.
    identities = {item[3] for item in eligible}
    if len(identities) > 1:
        totals = [item for item in eligible if any(normalize(f['value']) in {'total', 'total equipos', 'total dispositivos'}
                  for f in item[0]['fields'])]
        if not totals or len({item[3] for item in totals}) != 1:
            return None
        eligible = totals
    values = {item[2] for item in eligible}
    if len(values) > 1:
        if len({item[0]['document_id'] for item in eligible}) < 2:
            return None
        return {'status': 'conflict', 'claims': [item[1] for item in eligible[:6]]}
    return {'status': 'answered', 'claims': [eligible[0][1]]}
