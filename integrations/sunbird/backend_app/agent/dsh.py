"""Only the managing Harness process chooses a provider and handles credentials."""
import http.client
import json
import os
import re
from contextvars import ContextVar

from .structured_runner import load_json_object

_selection = ContextVar('dsh_selection', default=None)
ANSWER = {'type': 'object', 'required': ['answer'], 'properties': {'answer': {'type': 'string'}}}


def last_model():
    return _selection.get() or {}


def _request(prompt):
    address = re.fullmatch(r'http://127\.0\.0\.1:(\d{1,5})/', os.getenv('SUNBIRD_DSH_URL', ''))
    token = os.getenv('SUNBIRD_DSH_TOKEN')
    if not address or not token:
        raise RuntimeError('未连接 DeepSeek Harness，请从 Harness 重新启动集成工作台。')
    connection = http.client.HTTPConnection('127.0.0.1', int(address[1]), timeout=290)
    try:
        connection.request('POST', '/', json.dumps({'prompt': prompt}, ensure_ascii=False).encode(),
                           {'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'})
        response = connection.getresponse()
        if response.status == 429:
            raise RuntimeError('DeepSeek Harness 正忙，请稍后重试。')
        if response.status != 200:
            raise RuntimeError('DeepSeek Harness 调用失败，请检查默认模型与授权。')
        return json.loads(response.read())
    except (OSError, ValueError, http.client.HTTPException):
        raise RuntimeError('DeepSeek Harness 连接中断或超时，请重试。') from None
    finally:
        connection.close()


def _valid(value, schema):
    kind = schema.get('type')
    if kind == 'object':
        return (isinstance(value, dict) and all(k in value for k in schema.get('required', []))
                and all(_valid(value[k], sub) for k, sub in schema.get('properties', {}).items() if k in value))
    if kind == 'array':
        return isinstance(value, list) and all(_valid(v, schema.get('items', {})) for v in value)
    if 'enum' in schema and value not in schema['enum']:
        return False
    types = {'string': (str,), 'number': (int, float), 'integer': (int,), 'boolean': (bool,)}
    return not isinstance(kind, str) or kind not in types or type(value) in types[kind]


def run_structured(task_name, prompt, schema):
    _selection.set(None)
    body = json.dumps({'task': task_name, 'schema': schema, 'input': prompt}, ensure_ascii=False)
    result = _request(body)
    try:
        data = load_json_object(result.get('text'))
        if not isinstance(data, dict) or not _valid(data, schema):
            raise ValueError
    except (ValueError, TypeError, AttributeError):
        raise RuntimeError('DeepSeek Harness 未返回所需结构，请重试。') from None
    _selection.set({'id': 'dsh', 'name': 'DeepSeek Harness', 'provider': result.get('provider'), 'model': result.get('model')})
    return data
