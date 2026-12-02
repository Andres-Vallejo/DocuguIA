"""Candidate ranking shared by local storage backends. Never calls a provider."""
from collections import Counter
import math
import re
import unicodedata

STOP = set('a al algo ante como con cual cuales cuando de del desde donde el ella en entre es esa ese esta este esto fue ha hay la las le lo los me mi para por que quien se si sin sobre su sus te tiene un una uno unos unas y o u documento documentos favor segun dice decir necesito saber dime muestra mostrar cuantos cuantas cuanto cuanta pide piden solicita solicitan requiere requieren pliego condiciones informacion'.split())
ALIASES = {
    'equipos': ('equipo', 'dispositivo'), 'dispositivos': ('dispositivo', 'equipo'),
    'cantidad': ('unidades', 'total'), 'unidades': ('cantidad',),
    'plazo': ('dias', 'duracion'), 'duracion': ('plazo',),
    'respaldo': ('copias', 'seguridad'), 'backup': ('copias', 'respaldo'),
    'conservar': ('retencion', 'conservacion'), 'guardan': ('retencion', 'conservan'),
    'entregables': ('entrega', 'documentacion'), 'suministrar': ('equipo', 'cantidad'),
}


def normalize(text):
    return ''.join(c for c in unicodedata.normalize('NFKD', text.casefold()) if not unicodedata.combining(c))


def stem(word):
    if len(word) > 5 and word.endswith('es'):
        return word[:-2]
    if len(word) > 4 and word.endswith('s'):
        return word[:-1]
    return word


def query_terms(text):
    return list(dict.fromkeys(t for t in re.findall(r'[a-z0-9]+', normalize(text))
                             if t not in STOP and len(t) > 1))[:24]


def expanded_terms(question):
    terms = query_terms(question)
    result = list(terms)
    for word in terms:
        result.extend(ALIASES.get(word, ()))
        root = stem(word)
        if root != word and len(root) >= 4:
            result.append(root)
    return list(dict.fromkeys(result))[:48]


def table_fields(text):
    """Recover labeled cells, keeping the exact row as the authoritative quote.

    Only fields separated by the extractor's explicit ` | ` separator are used.
    No numbers are inferred from unlabelled prose.
    """
    fields = []
    for value in text.split(' | '):
        if ': ' not in value:
            continue
        label, value = value.split(': ', 1)
        # Captions may precede the first cell, on the same normalized line.
        label = re.sub(r'^Tabla\s+\d+\s+', '', label, flags=re.I)
        if 0 < len(label) <= 160 and value.strip():
            fields.append({'label': label.strip(), 'value': value.strip()})
    return fields


def rank_candidates(question, candidates, limit=6):
    """Rank body evidence ahead of repeated title matches and diversify locations."""
    terms = query_terms(question)
    roots = {stem(x) for x in terms}
    aliases = {stem(x) for x in expanded_terms(question)} - roots
    bodies = [{stem(t) for t in re.findall(r'[a-z0-9]+', normalize(c['text']))} for c in candidates]
    frequency = Counter(t for body in bodies for t in body)
    numeric = bool(re.search(r'\b(cuant[oa]s?|cantidad|total|numero|unidades)\b', normalize(question)))
    ranked = []
    for c, body in zip(candidates, bodies):
        direct = roots & body
        score = sum(1.0 + math.log(1 + len(candidates) / (1 + frequency[t])) for t in direct)
        score += 0.35 * len(aliases & body)
        title = {stem(t) for t in query_terms(c['title'])}
        score += 0.1 * len(roots & title)
        if roots:
            score += 2.5 * len(direct) / len(roots)
        if numeric and c['kind'] == 'table' and direct:
            score += 0.65
        item = dict(c)
        item['retrieval_score'] = round(score, 4)
        item['matched_terms'] = sorted(direct)
        ranked.append(item)
    ranked.sort(key=lambda c: (-c['retrieval_score'], c.get('rank', 0), c['chunk_id']))
    # Overlapping parts from one location must not hide another relevant row.
    result, deferred, seen = [], [], set()
    for item in ranked:
        key = (item['document_id'], item['location'], item['kind'])
        if key in seen:
            deferred.append(item)
        else:
            seen.add(key)
            result.append(item)
    return (result + deferred)[:limit]
