import json
from pathlib import Path
import tempfile
import unittest

from requests import digest, read_requests


class RequestReconstructionTest(unittest.TestCase):
    def test_shared_prefix_tool_result_and_cache_are_reconstructed(self):
        written = {'role': 'user', 'content': 'Ciao'}
        first = {'role': 'user', 'content': [{'type': 'text', 'text': 'Ciao'}]}
        call = {'type': 'tool_use', 'id': 'toolu_1', 'name': 'scarab', 'input': {}}
        assistant = {'role': 'assistant', 'content': [call]}
        result = {'role': 'user', 'content': [
            {'type': 'tool_result', 'tool_use_id': 'toolu_1', 'content': '{"stimulus":null}'},
        ]}
        shape = {'system': [{'type': 'text', 'text': 'Sistema'}], 'tools': []}
        shape_ref = digest(shape)
        rows = [
            {'type': 'user', 'message': written},
            {'type': 'api-request-shape', 'shapeHash': shape_ref, 'shape': shape},
            {'type': 'api-request', 'id': 'a', 'shapeHash': shape_ref, 'params': {'model': 'test'},
             'keep': 0, 'tail': [digest(first)]},
            {'type': 'assistant', 'message': {'id': 'msg_1', **assistant}},
            {'type': 'user', 'message': result},
            {'type': 'api-request', 'id': 'b', 'base': 'a', 'shapeHash': shape_ref,
             'params': {'model': 'test', 'betas': ['beta']},
             'keep': 1, 'tail': [digest(assistant), digest(result)],
             'cacheControl': [{'path': ['messages', 2, 'content', 0], 'value': {'type': 'ephemeral'}}]},
        ]
        with tempfile.TemporaryDirectory() as dirname:
            path = Path(dirname) / 'session.jsonl'
            path.write_text(''.join(json.dumps(row) + '\n' for row in rows))
            a, b = list(read_requests(path))
        self.assertEqual(a['body']['messages'], [first])
        self.assertEqual(b['anthropic_beta'], ['beta'])
        self.assertEqual(b['body']['messages'][:2], [first, assistant])
        self.assertEqual(b['body']['messages'][2]['content'][0],
                         {**result['content'][0], 'cache_control': {'type': 'ephemeral'}})


    def test_forked_system_blob_can_be_stored_as_text(self):
        stored = {'role': 'system', 'content': 'Contesto ripreso', 'output_config': {'effort': 'medium'}}
        expanded = {**stored, 'content': [{'type': 'text', 'text': stored['content']}]}
        shape = {'system': [], 'tools': []}
        rows = [
            {'type': 'api-request-blob', 'hash': digest(expanded), 'message': stored},
            {'type': 'api-request-shape', 'shapeHash': digest(shape), 'shape': shape},
            {'type': 'api-request', 'id': 'a', 'shapeHash': digest(shape), 'params': {'model': 'test'},
             'keep': 0, 'tail': [digest(expanded)]},
        ]
        with tempfile.TemporaryDirectory() as dirname:
            path = Path(dirname) / 'fork.jsonl'
            path.write_text(''.join(json.dumps(row) + '\n' for row in rows))
            request, = read_requests(path)
        self.assertEqual(request['body']['messages'], [expanded])


    def test_replayed_assistant_text_without_network_message_id(self):
        response = {'role': 'assistant', 'content': [{'type': 'text', 'text': 'Testo invariato'}]}
        shape = {'system': [], 'tools': []}
        rows = [
            {'type': 'assistant', 'uuid': 'logged-message-id', 'message': response},
            {'type': 'api-request-shape', 'shapeHash': digest(shape), 'shape': shape},
            {'type': 'api-request', 'id': 'a', 'shapeHash': digest(shape), 'params': {'model': 'test'},
             'keep': 0, 'tail': [digest(response)]},
        ]
        with tempfile.TemporaryDirectory() as dirname:
            path = Path(dirname) / 'fork.jsonl'
            path.write_text(''.join(json.dumps(row) + '\n' for row in rows))
            request, = read_requests(path)
        self.assertEqual(request['body']['messages'], [response])


if __name__ == '__main__':
    unittest.main()
