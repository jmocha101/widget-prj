import threading
import json
from pathlib import Path
import tkinter as tk
from tkinter import font as tkfont, messagebox, ttk

from src.core.input import validate_source_text
from src.core.review import SECTION_LABELS, REVIEW_SECTIONS
from src.ollama_client import OllamaClient, OllamaError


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

VERDICT_TONES = {
    '결재 권장': ('#e9f6ee', '#cfe9da', '#1f7a45'),
    '일부 보완 후 결재 권장': (NOTICE, NOTICE_LINE, ACCENT),
    '보완 필요': ('#fdeeee', '#f7d5d5', '#c0392b'),
}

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


class FloatingPetApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title('AI 문서 검토')
        self.root.overrideredirect(True)
        self.root.attributes('-topmost', True)
        self.root.configure(bg=BG)
        self.root.geometry('380x92+80+120')
        self.root.protocol('WM_DELETE_WINDOW', self.close)

        self.family = pick_family(root)
        self.f_title = (self.family, 13, 'bold')
        self.f_section = (self.family, 11, 'bold')
        self.f_body = (self.family, 9)
        self.f_bold = (self.family, 9, 'bold')
        self.f_small = (self.family, 8)

        self.state = 'idle'
        self.source_text = ''
        self.review = None
        self.active_tab = REVIEW_SECTIONS[0]
        self.tab_hits = []
        self.cancel_event = threading.Event()
        self.request_id = 0
        self.closed = False
        self.ollama_available = False
        self.drag_origin = None
        self.client = OllamaClient()
        self.model_var = tk.StringVar(value='qwen3:4b')
        self.url_var = tk.StringVar(value='http://127.0.0.1:11434')
        self.load_settings()
        self.status_var = tk.StringVar(value='본문을 복사한 뒤 클릭하세요')
        self._build_collapsed()

    # ---------- 접힌 상태 ----------

    def _build_collapsed(self):
        for child in self.root.winfo_children():
            child.destroy()
        self.root.geometry('92x92')
        frame = tk.Frame(self.root, bg=BG, highlightthickness=1, highlightbackground=CARD_LINE)
        frame.pack(fill='both', expand=True)
        badge = tk.Canvas(frame, width=88, height=88, bg=BG, highlightthickness=0)
        badge.pack(expand=True)
        round_rect(badge, 14, 14, 74, 74, 18, fill=NOTICE, outline=NOTICE_LINE)
        badge.create_text(44, 44, text='AI', fill=ACCENT, font=(self.family, 20, 'bold'))
        for widget in (frame, badge):
            widget.bind('<Button-1>', lambda _event: self.expand())
            widget.bind('<ButtonPress-1>', self.start_drag, add='+')
            widget.bind('<B1-Motion>', self.drag)
            widget.bind('<Button-3>', self.context_menu)
        badge.configure(cursor='hand2')

    # ---------- 펼친 상태 ----------

    def expand(self):
        self.root.geometry('380x640')
        self._build_expanded()
        self.read_clipboard()

    def collapse(self):
        self._build_collapsed()

    def _build_expanded(self):
        for child in self.root.winfo_children():
            child.destroy()
        shell = tk.Frame(self.root, bg=BG, highlightthickness=1, highlightbackground=CARD_LINE)
        shell.pack(fill='both', expand=True)
        outer = tk.Frame(shell, bg=BG, padx=16, pady=14)
        outer.pack(fill='both', expand=True)

        self._build_header(outer)
        self.verdict_canvas = tk.Canvas(outer, bg=BG, highlightthickness=0, height=38)
        self.verdict_canvas.pack(fill='x', pady=(12, 10))

        self.source_canvas = tk.Canvas(outer, bg=BG, highlightthickness=0, height=118)
        self.source_canvas.pack(fill='x')
        self.source_box = tk.Text(
            self.source_canvas, wrap='word', bg=CARD, fg=BODY, font=self.f_body,
            relief='flat', highlightthickness=0, padx=12, pady=10, insertbackground=BODY,
        )
        self.source_canvas.bind('<Configure>', self._layout_source_card)

        self.action_row = tk.Frame(outer, bg=BG)
        self.action_row.pack(fill='x', pady=(10, 2))
        self.review_button = ttk.Button(self.action_row, text='검토 실행', style='Accent.TButton', command=self.run_review)
        self.review_button.pack(side='left')
        self.cancel_button = ttk.Button(self.action_row, text='취소', command=self.cancel)
        self.cancel_button.pack(side='left', padx=(6, 0))
        self.copy_button = ttk.Button(self.action_row, text='결과 복사', command=self.copy_result)
        self.copy_button.pack(side='right')

        self.status_label = tk.Label(outer, textvariable=self.status_var, anchor='w', bg=BG, fg=MUTED, font=self.f_small)
        self.status_label.pack(fill='x', pady=(8, 6))

        self.tab_canvas = tk.Canvas(outer, bg=BG, highlightthickness=0, height=30)
        self.tab_canvas.pack(fill='x')
        self.tab_canvas.bind('<Button-1>', self._on_tab_click)
        self.tab_canvas.bind('<Configure>', lambda _event: self._draw_tabs())

        # 면책 문구를 먼저 아래에 고정해야 본문이 늘어나도 밀려나지 않습니다.
        tk.Label(outer, text=DISCLAIMER, bg=BG, fg=MUTED, font=self.f_small,
                 anchor='center', wraplength=330).pack(side='bottom', fill='x', pady=(8, 0))

        self.content = tk.Text(
            outer, wrap='word', bg=BG, fg=BODY, font=self.f_body, relief='flat', height=6,
            highlightthickness=0, padx=0, pady=8, spacing1=2, spacing3=6, cursor='arrow',
        )
        self.content.pack(side='top', fill='both', expand=True, pady=(10, 0))
        self.content.tag_configure('section', font=self.f_section, foreground=INK, spacing1=10, spacing3=8)
        self.content.tag_configure('item', lmargin1=0, lmargin2=14, spacing3=8)
        self.content.tag_configure('title', font=self.f_bold, foreground=INK)
        self.content.tag_configure('detail', font=self.f_body, foreground=BODY)
        self.content.tag_configure('bullet', font=self.f_bold, foreground=ACCENT)
        self.content.tag_configure('empty', font=self.f_body, foreground=MUTED)
        self.content.bind('<Key>', lambda _event: 'break')

        self._style_buttons()
        self._draw_verdict()
        self._draw_tabs()
        self._render_content()
        self.update_action_state()

    def _build_header(self, parent):
        header = tk.Frame(parent, bg=BG)
        header.pack(fill='x')
        mark = tk.Canvas(header, width=22, height=22, bg=BG, highlightthickness=0)
        mark.pack(side='left')
        round_rect(mark, 1, 1, 21, 21, 6, fill=ACCENT, outline=ACCENT)
        mark.create_text(11, 11, text='AI', fill='#ffffff', font=(self.family, 8, 'bold'))
        tk.Label(header, text='AI 문서 검토', bg=BG, fg=INK, font=self.f_title).pack(side='left', padx=(8, 0))
        for label, command in (('✕', self.collapse), ('✎', self.read_clipboard), ('⚙', self.open_settings)):
            tk.Label(header, text=label, bg=BG, fg=MUTED, font=(self.family, 11), cursor='hand2', padx=5).pack(side='right')
            header.winfo_children()[-1].bind('<Button-1>', lambda _event, run=command: run())
        for widget in (header, ):
            widget.bind('<ButtonPress-1>', self.start_drag)
            widget.bind('<B1-Motion>', self.drag)
            widget.bind('<Button-3>', self.context_menu)

    def _style_buttons(self):
        style = ttk.Style()
        try:
            style.theme_use('clam')
        except tk.TclError:
            pass
        style.configure('TButton', font=self.f_body, background=PILL, foreground=INK,
                        borderwidth=0, focusthickness=0, padding=(12, 6))
        style.map('TButton', background=[('active', CARD_LINE), ('disabled', CARD)],
                  foreground=[('disabled', MUTED)])
        style.configure('Accent.TButton', font=self.f_bold, background=ACCENT, foreground='#ffffff',
                        borderwidth=0, focusthickness=0, padding=(14, 6))
        style.map('Accent.TButton', background=[('active', '#255cc0'), ('disabled', '#c3d4f2')],
                  foreground=[('disabled', '#ffffff')])

    # ---------- 그리기 ----------

    def _layout_source_card(self, _event=None):
        canvas = self.source_canvas
        canvas.delete('card')
        width = canvas.winfo_width()
        height = int(canvas['height'])
        round_rect(canvas, 1, 1, width - 1, height - 1, 12, fill=CARD, outline=CARD_LINE, tags='card')
        if not canvas.find_withtag('box'):
            canvas.create_window(0, 0, window=self.source_box, anchor='nw', tags='box')
        canvas.itemconfigure('box', width=width - 8, height=height - 8)
        canvas.coords('box', 4, 4)
        canvas.tag_raise('box')

    def _draw_verdict(self):
        canvas = self.verdict_canvas
        canvas.delete('all')
        canvas.update_idletasks()
        width = max(canvas.winfo_width(), 340)
        verdict = (self.review or {}).get('verdict') if self.review else None
        if not verdict:
            verdict = {'processing': '검토 중입니다', 'model_error': '검토를 완료하지 못했습니다'}.get(self.state, '검토 전')
            fill, line, ink = CARD, CARD_LINE, MUTED
        else:
            fill, line, ink = VERDICT_TONES.get(verdict, (CARD, CARD_LINE, BODY))
        round_rect(canvas, 1, 1, width - 1, 37, 10, fill=fill, outline=line)
        canvas.create_oval(14, 15, 22, 23, fill=ink, outline=ink)
        canvas.create_text(32, 19, text=verdict, anchor='w', fill=ink, font=self.f_bold)

    def _draw_tabs(self):
        canvas = self.tab_canvas
        canvas.delete('all')
        self.tab_hits = []
        measure = tkfont.Font(root=self.root, family=self.family, size=9)
        x = 0
        for section in REVIEW_SECTIONS:
            label = SECTION_LABELS[section]
            width = measure.measure(label) + 24
            selected = section == self.active_tab
            round_rect(canvas, x, 2, x + width, 28, 13,
                       fill=INK if selected else PILL, outline=INK if selected else PILL)
            canvas.create_text(x + width / 2, 15, text=label,
                               fill='#ffffff' if selected else BODY, font=self.f_body)
            self.tab_hits.append((x, x + width, section))
            x += width + 6

    def _on_tab_click(self, event):
        for start, end, section in self.tab_hits:
            if start <= event.x <= end:
                self.active_tab = section
                self._draw_tabs()
                self._render_content()
                return

    def _render_content(self):
        box = self.content
        box.configure(state='normal')
        box.delete('1.0', 'end')
        if not self.review:
            box.insert('end', '원문을 확인한 뒤 검토 실행을 누르세요.\n', 'empty')
            box.configure(state='disabled')
            return
        box.insert('end', SECTION_LABELS[self.active_tab] + '\n', 'section')
        items = self.review.get(self.active_tab) or []
        if not items:
            box.insert('end', '해당 항목이 없습니다.\n', 'empty')
        for item in items:
            start = box.index('end-1c')
            box.insert('end', '•  ', 'bullet')
            if item['title']:
                box.insert('end', item['title'] + ': ', 'title')
            box.insert('end', item['detail'] + '\n', 'detail')
            box.tag_add('item', start, box.index('end-1c'))
        box.configure(state='disabled')

    # ---------- 동작 ----------

    def start_drag(self, event):
        self.drag_origin = (event.x_root, event.y_root, self.root.winfo_x(), self.root.winfo_y())

    def drag(self, event):
        if not self.drag_origin:
            return
        start_x, start_y, origin_x, origin_y = self.drag_origin
        self.root.geometry(f'+{origin_x + event.x_root - start_x}+{origin_y + event.y_root - start_y}')

    def context_menu(self, event):
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label='설정', command=self.open_settings)
        menu.add_command(label='숨기기', command=self.collapse)
        menu.add_separator()
        menu.add_command(label='종료', command=self.close)
        menu.tk_popup(event.x_root, event.y_root)

    def read_clipboard(self):
        if not hasattr(self, 'source_box'):
            return
        try:
            raw = self.root.clipboard_get()
        except tk.TclError:
            raw = ''
        result = validate_source_text(raw)
        self.source_text = result.text
        self.source_box.delete('1.0', 'end')
        self.source_box.insert('1.0', self.source_text[:4000])
        self.state = 'ready' if result.valid else 'invalid_input' if self.source_text else 'idle'
        self.status_var.set(
            f'본문 감지됨 · {len(self.source_text)}자' if result.valid else '본문을 복사한 뒤 다시 읽어주세요'
        )
        self.update_action_state()

    def update_action_state(self):
        if not hasattr(self, 'review_button'):
            return
        ready = self.state in ('ready', 'success', 'partial_success') and self.ollama_available
        self.review_button.configure(state='normal' if ready else 'disabled')
        self.cancel_button.configure(state='normal' if self.state == 'processing' else 'disabled')
        self.copy_button.configure(state='normal' if self.review else 'disabled')

    def run_review(self):
        edited_source = self.source_box.get('1.0', 'end').strip()
        validation = validate_source_text(edited_source)
        if not validation.valid or self.state == 'processing' or not self.ollama_available:
            return
        self.source_text = validation.text
        self.request_id += 1
        request_id = self.request_id
        request_cancel = threading.Event()
        self.cancel_event = request_cancel
        self.state = 'processing'
        self.status_var.set('Ollama에서 검토 중...')
        self._draw_verdict()
        self.update_action_state()
        threading.Thread(target=self._review_worker, args=(request_id, request_cancel), daemon=True).start()

    def _review_worker(self, request_id: int, cancel_event: threading.Event):
        try:
            result = self.client.review(self.source_text, self.model_var.get(), cancel_event)
        except OllamaError as exc:
            self.root.after(0, self._finish_review, request_id, cancel_event, None, str(exc))
            return
        self.root.after(0, self._finish_review, request_id, cancel_event, result, None)

    def _finish_review(self, request_id: int, cancel_event: threading.Event, result, error):
        if self.closed or request_id != self.request_id or cancel_event.is_set():
            return
        if error or result is None:
            self.state = 'model_error'
            self.status_var.set(error or '검토에 실패했습니다')
        else:
            self.state = result.status
            self.review = result.data
            self.active_tab = REVIEW_SECTIONS[0]
            self.status_var.set('검토 완료' if result.status == 'success' else '일부 항목이 비어 있습니다')
        self._draw_verdict()
        self._draw_tabs()
        self._render_content()
        self.update_action_state()

    def cancel(self):
        if self.state == 'processing':
            self.cancel_event.set()
            self.request_id += 1
            self.state = 'cancelled'
            self.status_var.set('요청을 취소했습니다')
            self._draw_verdict()
            self.update_action_state()

    def copy_result(self):
        if not self.review:
            return
        lines = [self.review.get('verdict', ''), self.review.get('overview', '')]
        for section in REVIEW_SECTIONS:
            lines.append('')
            lines.append(f'[{SECTION_LABELS[section]}]')
            for item in self.review.get(section) or []:
                prefix = f'- {item["title"]}: ' if item['title'] else '- '
                lines.append(prefix + item['detail'])
        self.root.clipboard_clear()
        self.root.clipboard_append('\n'.join(line for line in lines if line is not None).strip())
        self.status_var.set('검토 결과를 클립보드에 복사했습니다')

    def reset(self):
        self.review = None
        self.state = 'idle'
        self.status_var.set('본문을 복사한 뒤 다시 읽어주세요')
        self._draw_verdict()
        self._render_content()
        self.update_action_state()

    # ---------- 설정 ----------

    def open_settings(self):
        window = tk.Toplevel(self.root)
        window.title('설정')
        window.configure(bg=BG, padx=18, pady=16)
        window.attributes('-topmost', True)
        tk.Label(window, text='Ollama 주소', bg=BG, fg=BODY, font=self.f_body, anchor='w').pack(fill='x')
        ttk.Entry(window, textvariable=self.url_var, width=34).pack(fill='x', pady=(2, 10))
        tk.Label(window, text='모델명', bg=BG, fg=BODY, font=self.f_body, anchor='w').pack(fill='x')
        ttk.Entry(window, textvariable=self.model_var, width=34).pack(fill='x', pady=(2, 12))
        result_var = tk.StringVar(value='연결 확인을 눌러주세요')
        tk.Label(window, textvariable=result_var, bg=BG, fg=MUTED, font=self.f_small, anchor='w',
                 wraplength=260, justify='left').pack(fill='x', pady=(0, 10))

        def check():
            try:
                client = OllamaClient(self.url_var.get())
                ok, message = client.check(self.model_var.get())
            except OllamaError as exc:
                self.ollama_available = False
                result_var.set(str(exc))
            else:
                self.ollama_available = ok
                result_var.set(message)
                if ok:
                    self.client = client
                    self.save_settings()
            self.update_action_state()

        row = tk.Frame(window, bg=BG)
        row.pack(fill='x')
        ttk.Button(row, text='연결 확인', style='Accent.TButton', command=check).pack(side='left')
        ttk.Button(row, text='닫기', command=window.destroy).pack(side='right')

    def settings_path(self) -> Path:
        return Path.home() / '.widget_pet_settings.json'

    def save_settings(self):
        try:
            self.settings_path().write_text(
                json.dumps({'url': self.url_var.get(), 'model': self.model_var.get()}, ensure_ascii=False),
                encoding='utf-8',
            )
        except OSError as exc:
            messagebox.showwarning('설정 저장 실패', str(exc))

    def load_settings(self):
        try:
            values = json.loads(self.settings_path().read_text(encoding='utf-8'))
            self.url_var.set(values.get('url', self.url_var.get()))
            self.model_var.set(values.get('model', self.model_var.get()))
        except (OSError, json.JSONDecodeError):
            pass

    def close(self):
        self.closed = True
        self.request_id += 1
        self.cancel_event.set()
        self.root.destroy()


def run():
    root = tk.Tk()
    FloatingPetApp(root)
    root.mainloop()


if __name__ == '__main__':
    run()
