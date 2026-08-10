import json
import unittest

from src.core.input import normalize_clipboard_text, validate_source_text
from src.core.review import build_review_prompt, parse_review_response
from src.core.state import next_state
from src.core.summary import build_summary_prompt, parse_summary_response
from src.ollama_client import validate_ollama_url


class CoreTests(unittest.TestCase):
    def test_normalizes_html_and_accepts_document_text(self):
        text = normalize_clipboard_text('<p>회의 안내</p><p>2026년 8월 10일 오후 2시</p>')
        self.assertEqual(text, '회의 안내\n2026년 8월 10일 오후 2시')
        self.assertTrue(validate_source_text(text).valid)

    def test_rejects_blank_and_short_text(self):
        self.assertFalse(validate_source_text('   ').valid)
        self.assertFalse(validate_source_text('짧음').valid)

    def test_prompt_preserves_facts_and_confirmation_marker(self):
        prompt = build_summary_prompt('회의는 8월 10일에 열립니다.', 'standard')
        self.assertIn('원문에 없는 정보', prompt)
        self.assertIn('확인 필요', prompt)
        self.assertIn('8월 10일', prompt)

    def test_parses_complete_and_partial_responses(self):
        complete = parse_summary_response(json.dumps({
            'keyPoint': '회의 개최', 'requests': ['참석'],
            'deadlines': ['2026-08-10'], 'contacts': ['기획부'],
            'cautions': ['원문 확인'], 'evidence': ['회의는 8월 10일에 열립니다.']
        }))
        self.assertEqual(complete.status, 'success')
        partial = parse_summary_response(json.dumps({'keyPoint': '회의 개최'}))
        self.assertEqual(partial.status, 'partial_success')

    def test_review_prompt_pins_verdict_values_and_source(self):
        prompt = build_review_prompt('교육은 4월 1일부터 시행합니다.')
        self.assertIn('원문에 없는 정보', prompt)
        self.assertIn('일부 보완 후 결재 권장', prompt)
        self.assertIn('4월 1일', prompt)

    def test_parses_review_sections_and_normalizes_items(self):
        complete = parse_review_response(json.dumps({
            'verdict': '일부 보완 후 결재 권장',
            'overview': '정보보안 교육 실시 안내입니다.',
            'strengths': [{'title': '목적 명확성', 'detail': '법률 근거가 제시되어 있습니다.'}],
            'improvements': ['담당자 연락처가 없습니다.'],
            'checklist': [{'detail': '수신처를 확인하세요.'}],
        }))
        self.assertEqual(complete.status, 'success')
        self.assertEqual(complete.data['verdict'], '일부 보완 후 결재 권장')
        self.assertEqual(complete.data['strengths'][0]['title'], '목적 명확성')
        self.assertEqual(complete.data['improvements'][0], {'title': '', 'detail': '담당자 연락처가 없습니다.'})
        self.assertEqual(complete.data['checklist'][0]['title'], '')

    def test_review_falls_back_on_unknown_verdict_and_missing_fields(self):
        partial = parse_review_response(json.dumps({'verdict': '그냥 통과'}))
        self.assertEqual(partial.status, 'partial_success')
        self.assertEqual(partial.data['verdict'], '확인 필요')
        self.assertEqual(partial.data['strengths'], [])
        self.assertEqual(parse_review_response('not json').status, 'model_error')

    def test_state_transitions(self):
        self.assertEqual(next_state('ready', 'summarize'), 'processing')
        self.assertEqual(next_state('processing', 'cancel'), 'cancelled')

    def test_only_loopback_ollama_urls_are_allowed(self):
        self.assertTrue(validate_ollama_url('http://127.0.0.1:11434'))
        self.assertFalse(validate_ollama_url('http://localhost:11434'))
        self.assertFalse(validate_ollama_url('https://example.com'))
        self.assertFalse(validate_ollama_url('http://192.168.0.20:11434'))


if __name__ == '__main__':
    unittest.main()
