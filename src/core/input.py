from dataclasses import dataclass
import html
import re


@dataclass(frozen=True)
class ValidationResult:
    valid: bool
    reason: str | None
    text: str


def normalize_clipboard_text(value: str | None) -> str:
    text = html.unescape(str(value or ''))
    text = re.sub(r'<br\s*/?>', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'</p\s*>', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'<[^>]+>', '', text)
    return '\n'.join(line.strip() for line in text.replace('\r\n', '\n').split('\n') if line.strip())


def validate_source_text(value: str | None, min_length: int = 5, max_length: int = 24000) -> ValidationResult:
    text = normalize_clipboard_text(value)
    if not text:
        return ValidationResult(False, 'empty', text)
    if len(text) < min_length:
        return ValidationResult(False, 'too_short', text)
    if len(text) > max_length:
        return ValidationResult(False, 'too_long', text)
    return ValidationResult(True, None, text)
