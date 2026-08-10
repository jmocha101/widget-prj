import json

REVIEW_SECTIONS = ('strengths', 'improvements', 'checklist')
REVIEW_FIELDS = ('verdict', 'overview') + REVIEW_SECTIONS

VERDICTS = ('결재 권장', '일부 보완 후 결재 권장', '보완 필요')

SECTION_LABELS = {
    'strengths': '잘 작성된 부분',
    'improvements': '보완이 필요한 부분',
    'checklist': '결재 전 확인사항',
}


def build_review_prompt(source_text: str) -> str:
    return (
        '당신은 전자결재 공문 검토 보조자입니다.\n'
        '원문에 없는 정보, 날짜, 기관명, 인물을 추정하지 마세요. 불명확한 값은 "확인 필요"로 표시하세요.\n'
        f'verdict는 다음 중 하나만 사용하세요: {" / ".join(VERDICTS)}.\n'
        'overview에는 공문 내용을 두세 문장으로 정리하세요.\n'
        'strengths, improvements, checklist는 각각 객체 배열이며 title과 detail을 가집니다.\n'
        'title은 10자 이내의 짧은 항목명, detail은 원문에 근거한 한두 문장입니다.\n'
        '다음 JSON 필드를 빠짐없이 작성하세요: verdict, overview, strengths, improvements, checklist.\n\n'
        f'원문:\n{source_text}'
    )


class ReviewResult:
    def __init__(self, status: str, data: dict | None = None, error: str | None = None):
        self.status = status
        self.data = data
        self.error = error


def _coerce_items(value) -> list[dict]:
    if isinstance(value, dict):
        value = [value]
    if not isinstance(value, list):
        value = [value] if value else []
    items = []
    for entry in value:
        if isinstance(entry, dict):
            title = str(entry.get('title', '') or '').strip()
            detail = str(entry.get('detail', '') or '').strip()
        else:
            title, detail = '', str(entry or '').strip()
        if title or detail:
            items.append({'title': title, 'detail': detail})
    return items


def parse_review_response(raw: str | dict) -> ReviewResult:
    try:
        value = json.loads(raw) if isinstance(raw, str) else raw
    except (TypeError, json.JSONDecodeError):
        return ReviewResult('model_error', error='응답 JSON을 해석할 수 없습니다.')
    if not isinstance(value, dict):
        return ReviewResult('model_error', error='응답 형식이 올바르지 않습니다.')
    verdict = str(value.get('verdict', '') or '').strip()
    data = {
        'verdict': verdict if verdict in VERDICTS else '확인 필요',
        'overview': str(value.get('overview', '') or '').strip(),
        **{section: _coerce_items(value.get(section)) for section in REVIEW_SECTIONS},
    }
    status = 'success' if all(field in value for field in REVIEW_FIELDS) else 'partial_success'
    return ReviewResult(status, data=data)
