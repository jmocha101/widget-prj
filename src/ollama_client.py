import json
import threading
import urllib.error
import urllib.request
from urllib.parse import urlparse

from src.core.summary import build_summary_prompt, parse_summary_response


class OllamaError(Exception):
    pass


def validate_ollama_url(base_url: str) -> bool:
    parsed = urlparse(base_url)
    return parsed.scheme == 'http' and parsed.hostname == '127.0.0.1' and parsed.port is not None


class OllamaClient:
    def __init__(self, base_url: str = 'http://127.0.0.1:11434', timeout: int = 300):
        if not validate_ollama_url(base_url):
            raise OllamaError('Ollama 주소는 localhost 또는 127.0.0.1의 HTTP 주소만 사용할 수 있습니다.')
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout

    def _request(self, path: str, payload: dict | None = None) -> dict:
        data = None if payload is None else json.dumps(payload).encode('utf-8')
        request = urllib.request.Request(
            f'{self.base_url}{path}', data=data,
            headers={'Content-Type': 'application/json'} if data else {},
            method='POST' if data else 'GET',
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return json.loads(response.read().decode('utf-8'))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise OllamaError(str(exc)) from exc

    def list_models(self) -> list[str]:
        result = self._request('/api/tags')
        return [item.get('name', '') for item in result.get('models', []) if item.get('name')]

    def check(self, model: str) -> tuple[bool, str]:
        models = self.list_models()
        if model not in models:
            return False, f'모델을 찾을 수 없습니다: {model}'
        return True, f'Ollama 연결됨 · {model}'

    def summarize(self, source_text: str, length: str, model: str, cancel_event: threading.Event | None = None):
        if cancel_event and cancel_event.is_set():
            raise OllamaError('요청이 취소되었습니다.')
        result = self._request('/api/chat', {
            'model': model,
            'messages': [{'role': 'user', 'content': build_summary_prompt(source_text, length)}],
            'stream': False,
            'format': 'json',
            'think': False,
            'options': {'num_predict': 512, 'temperature': 0.1},
        })
        if cancel_event and cancel_event.is_set():
            raise OllamaError('요청이 취소되었습니다.')
        message = result.get('message', {}).get('content', '')
        return parse_summary_response(message)
