import json

SUMMARY_FIELDS = ('keyPoint', 'requests', 'deadlines', 'contacts', 'cautions', 'evidence')

FIELD_LABELS = {
    'keyPoint': '핵심 내용',
    'requests': '요청사항',
    'deadlines': '기한',
    'contacts': '담당·문의',
    'cautions': '주의사항',
    'evidence': '원문 근거',
}

# keyPoint는 상단 배너에 따로 표시하므로 탭에서 제외합니다.
SUMMARY_GROUPS = (
    ('action', '요청·기한', ('requests', 'deadlines')),
    ('contact', '담당·주의', ('contacts', 'cautions')),
    ('evidence', '근거 문장', ('evidence',)),
)

LENGTHS = (('short', '짧게'), ('standard', '표준'), ('detailed', '상세'))


def build_summary_prompt(source_text: str, length: str) -> str:
    return (
        f'당신은 공문 요약 보조자입니다. 요약 길이는 {length}입니다.\n'
        '원문에 없는 정보, 날짜, 기관명, 인물을 추정하지 마세요. 불명확한 값은 "확인 필요"로 표시하세요.\n'
        '다음 JSON 필드를 빠짐없이 작성하세요: keyPoint, requests, deadlines, contacts, cautions, evidence.\n'
        '원문에 근거한 내용만 작성하고, 각 항목의 근거 문장을 evidence에 넣으세요.\n\n'
        f'원문:\n{source_text}'
    )


class SummaryResult:
    def __init__(self, status: str, data: dict | None = None, error: str | None = None):
        self.status = status
        self.data = data
        self.error = error


def parse_summary_response(raw: str | dict) -> SummaryResult:
    try:
        value = json.loads(raw) if isinstance(raw, str) else raw
    except (TypeError, json.JSONDecodeError):
        return SummaryResult('model_error', error='응답 JSON을 해석할 수 없습니다.')
    if not isinstance(value, dict):
        return SummaryResult('model_error', error='응답 형식이 올바르지 않습니다.')
    data = {field: value.get(field, []) for field in SUMMARY_FIELDS}
    data['keyPoint'] = str(data['keyPoint'] or '확인 필요')
    for field in SUMMARY_FIELDS[1:]:
        if not isinstance(data[field], list):
            data[field] = [str(data[field])]
    status = 'success' if all(field in value for field in SUMMARY_FIELDS) else 'partial_success'
    return SummaryResult(status, data=data)
