"""라이트 테마 패널에서 공통으로 쓰는 색상·폰트·그리기 도우미.

요약 패널과 검토 패널이 같은 시각 언어(둥근 카드, pill 탭, 헤더 아이콘)를
쓰기 때문에 여기 모아두고 양쪽에서 가져다 씁니다.
"""
import tkinter as tk
from tkinter import font as tkfont

BG = '#ffffff'
CARD = '#f4f5f7'
CARD_LINE = '#e7e9ee'
NOTICE = '#eaf1fd'
NOTICE_LINE = '#d3e2fb'
ACCENT = '#2f6fe0'
INK = '#1c1f24'
BODY = '#3d434c'
MUTED = '#8a919c'
PILL = '#eef0f4'

FONT_CANDIDATES = ('Segoe UI', 'Malgun Gothic', 'Noto Sans CJK KR', 'NanumBarunGothic', 'NanumGothic')

DISCLAIMER = '사람도, AI도 실수할 수 있습니다. 중요한 내용은 원문을 직접 확인하세요.'


def pick_family(root: tk.Misc) -> str:
    families = set(tkfont.families(root))
    for name in FONT_CANDIDATES:
        if name in families:
            return name
    return 'TkDefaultFont'


def round_rect(canvas: tk.Canvas, x1, y1, x2, y2, radius, **kwargs):
    points = [
        x1 + radius, y1, x2 - radius, y1, x2, y1, x2, y1 + radius,
        x2, y2 - radius, x2, y2, x2 - radius, y2, x1 + radius, y2,
        x1, y2, x1, y2 - radius, x1, y1 + radius, x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kwargs)


def build_fonts(family: str) -> dict:
    return {
        'title': (family, 13, 'bold'),
        'section': (family, 11, 'bold'),
        'body': (family, 9),
        'bold': (family, 9, 'bold'),
        'small': (family, 8),
    }


def style_buttons(style, fonts: dict):
    """ttk 버튼을 라이트 카드 팔레트에 맞춥니다."""
    try:
        style.theme_use('clam')
    except tk.TclError:
        pass
    style.configure('TButton', font=fonts['body'], background=PILL, foreground=INK,
                    borderwidth=0, focusthickness=0, padding=(12, 6))
    style.map('TButton', background=[('active', CARD_LINE), ('disabled', CARD)],
              foreground=[('disabled', MUTED)])
    style.configure('Accent.TButton', font=fonts['bold'], background=ACCENT, foreground='#ffffff',
                    borderwidth=0, focusthickness=0, padding=(14, 6))
    style.map('Accent.TButton', background=[('active', '#255cc0'), ('disabled', '#c3d4f2')],
              foreground=[('disabled', '#ffffff')])


class HeaderIconBar:
    """헤더 우측에 올라가는 아이콘 버튼들(설정/새로읽기/닫기 등).

    검토·요약 패널 모두 별도 버튼 줄 대신 헤더에 아이콘으로 붙여서
    패널을 더 좁고 깔끔하게 유지합니다. 비활성 상태는 command가 스스로
    무시하는 대신 여기서 클릭 자체를 막고 흐린 색으로 표시합니다.
    """

    def __init__(self, parent: tk.Widget, family: str, bg: str = BG, fg: str = MUTED):
        self.parent = parent
        self.family = family
        self.bg = bg
        self.fg = fg
        self.labels = {}
        self.enabled = {}

    def add(self, key: str, symbol: str, command, tooltip: str | None = None, size: int = 11):
        label = tk.Label(self.parent, text=symbol, bg=self.bg, fg=self.fg,
                         font=(self.family, size), cursor='hand2', padx=5)
        label.pack(side='right')

        def handler(_event):
            if self.enabled.get(key, True):
                command()

        label.bind('<Button-1>', handler)
        self.labels[key] = label
        self.enabled[key] = True
        if tooltip:
            _attach_tooltip(label, tooltip, self.family)
        return label

    def set_enabled(self, key: str, enabled: bool, active_fg: str = INK, inactive_fg: str = '#c7cbd3'):
        label = self.labels.get(key)
        if not label:
            return
        self.enabled[key] = enabled
        label.configure(fg=active_fg if enabled else inactive_fg,
                        cursor='hand2' if enabled else 'arrow')


def _attach_tooltip(widget: tk.Widget, text: str, family: str):
    tip = {'window': None}

    def show(_event):
        if tip['window']:
            return
        x = widget.winfo_rootx()
        y = widget.winfo_rooty() + widget.winfo_height() + 4
        window = tk.Toplevel(widget)
        window.wm_overrideredirect(True)
        window.wm_geometry(f'+{x}+{y}')
        tk.Label(window, text=text, bg=INK, fg='#ffffff', font=(family, 8), padx=6, pady=2).pack()
        tip['window'] = window

    def hide(_event):
        if tip['window']:
            tip['window'].destroy()
            tip['window'] = None

    widget.bind('<Enter>', show, add='+')
    widget.bind('<Leave>', hide, add='+')
