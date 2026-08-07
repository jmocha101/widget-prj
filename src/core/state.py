TRANSITIONS = {
    'summarize': {'ready': 'processing'},
    'cancel': {'processing': 'cancelled'},
    'success': {'processing': 'success'},
    'partial_success': {'processing': 'partial_success'},
    'error': {'processing': 'model_error'},
    'reset': {'*': 'idle'},
}


def next_state(current: str, event: str) -> str:
    return TRANSITIONS.get(event, {}).get(current, TRANSITIONS.get(event, {}).get('*', current))
