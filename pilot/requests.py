"""Materialize the request bodies recorded by Claude Code, without HTTP credentials."""
import argparse
from collections import defaultdict
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path


def digest(value):
    canonical = json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return sha256(canonical.encode()).hexdigest()


def read_requests(path):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    messages, shapes, prefixes = {}, {}, {}
    assistant = defaultdict(list)
    for row in rows:
        kind = row['type']
        if kind == 'api-request-blob':
            message = row['message']
            if digest(message) != row['hash'] and isinstance(message['content'], str):
                message = {**message, 'content': [{'type': 'text', 'text': message['content']}]}
            if digest(message) != row['hash']:
                raise ValueError(f"{path.name}: hash del blocco messaggio non corrispondente")
            messages[row['hash']] = message
        elif kind == 'api-request-shape':
            shapes[row['shapeHash']] = row['shape']
        elif kind == 'user':
            message = row['message']
            messages[digest(message)] = message
            if isinstance(message['content'], str):
                block_form = {'role': 'user', 'content': [{'type': 'text', 'text': message['content']}]}
                messages[digest(block_form)] = block_form
        elif kind == 'assistant':
            message = row['message']
            assistant[message.get('id') or row.get('uuid') or len(assistant)].extend(message['content'])

    for content in assistant.values():
        message = {'role': 'assistant', 'content': content}
        messages[digest(message)] = message

    for row in rows:
        if row['type'] != 'api-request':
            continue
        prefix = prefixes[row['base']] if row.get('base') else []
        if row['keep'] > len(prefix):
            raise ValueError(f"{path.name}: prefisso incompleto")
        refs = prefix[:row['keep']] + row['tail']
        prefixes[row['id']] = refs
        recorded = {**shapes[row['shapeHash']], **row['params']}
        beta_headers = recorded.pop('betas', [])
        body = deepcopy({**recorded, 'messages': [messages[ref] for ref in refs]})
        for rule in row.get('cacheControl', []):
            node = body
            for segment in rule['path']:
                node = node[segment]
            node['cache_control'] = rule['value']
        yield {'request_id': row['id'], 'digest_log': row.get('requestDigest'),
               'anthropic_beta': beta_headers, 'body': body}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    directory = args.directory
    output = directory / 'requests'
    output.mkdir(exist_ok=True)
    sessions = sorted((directory / 'native').glob('*.jsonl'))
    if not sessions:
        parser.error('Nessuna sessione nativa trovata')
    total = 0
    for session in sessions:
        requests = list(read_requests(session))
        if not requests:
            raise ValueError(f'{session.name}: nessuna richiesta nel log')
        (output / f'{session.stem}.json').write_text(json.dumps(requests, indent=2, ensure_ascii=False))
        total += len(requests)
    print(f'{total} richieste da {len(sessions)} sessioni, ricostruite dai log locali.')


if __name__ == '__main__':
    main()
