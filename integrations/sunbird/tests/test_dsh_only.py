def test_dsh_only():
    import sau_backend as app
    assert not any(route.rule.startswith(("/settings/hermes", "/settings/agent-models")) for route in app.app.url_map.iter_rules())
    assert app.run_structured.__module__ == "backend_app.agent.dsh"

import unittest
from unittest.mock import patch
import os

class DshTests(unittest.TestCase):
    def test_missing_host(self):
        from backend_app.agent import dsh
        with patch.dict(os.environ, {}, clear=True), self.assertRaisesRegex(RuntimeError, 'Harness'):
            dsh.run_structured('x', 'p', {})

    def test_invalid_response(self):
        from backend_app.agent import dsh
        for text in ('[]', 'not JSON', '{}', '{"answer":123}'):
            with patch.object(dsh, '_request', return_value={'text':text}), self.assertRaises(RuntimeError):
                dsh.run_structured('q', 'test', dsh.ANSWER)

    def test_response(self):
        from backend_app.agent import dsh
        with patch.object(dsh, '_request', return_value={'text':'{"answer":"ok"}', 'model':'test', 'provider':'dsh'}):
            self.assertEqual(dsh.run_structured('q','test',dsh.ANSWER), {'answer':'ok'})
            self.assertEqual(dsh.last_model()['model'], 'test')

    def test_local_channel(self):
        from backend_app.agent import dsh
        with patch.dict(os.environ, {'SUNBIRD_DSH_URL':'http://127.0.0.1:5555/', 'SUNBIRD_DSH_TOKEN':'fixture'}), patch.object(dsh.http.client, 'HTTPConnection') as client:
            response = client.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = b'{"text":"{}"}'
            self.assertEqual(dsh.run_structured('task', 'text', {}), {})
            for status in (403, 429, 502):
                response.status = status
                with self.assertRaises(RuntimeError):
                    dsh.run_structured('task', 'text', {})
            client.return_value.request.side_effect = TimeoutError('private')
            with self.assertRaisesRegex(RuntimeError, '超时'):
                dsh.run_structured('task', 'text', {})

    def test_question_scope(self):
        import sau_backend as app
        route = '/benchmark/douyin/question/analysis'
        with app.app.test_request_context(route, method='POST', json={}):
            self.assertEqual(app.benchmark_question()[1], 400)
        with app.app.test_request_context(route, method='POST', json={'accountId':1,'question':'测试'}), \
                patch.object(app.benchmark_repository, 'list_accounts', return_value=[{'id':1,'nickname':'test'}]), \
                patch.object(app.benchmark_repository, 'list_videos', return_value=[{'title':'sample','cookie':'private'}]), \
                patch.object(app, 'run_structured', return_value={'answer':'ok'}) as generate:
            self.assertEqual(app.benchmark_question()['data']['answer'], 'ok')
            self.assertIn('sample', generate.call_args.args[1])
            self.assertNotIn('private', generate.call_args.args[1])

if __name__ == '__main__':
    unittest.main()
