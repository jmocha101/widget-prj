import threading
import json
from pathlib import Path
import tkinter as tk
from tkinter import font as tkfont, messagebox, ttk

from src.core.input import validate_source_text
from src.core.summary import FIELD_LABELS, LENGTHS, SUMMARY_GROUPS
from src.ollama_client import OllamaClient, OllamaError
from src.ui_kit import (
    ACCENT, BG, BODY, CARD, CARD_LINE, DISCLAIMER, HeaderIconBar, INK, MUTED,
    NOTICE, NOTICE_LINE, PILL, build_fonts, pick_family, round_rect, style_buttons,
)

STATUS_TONES = {
    'idle': (CARD, CARD_LINE, MUTED, '요약 전'),
    'invalid_input': (CARD, CARD_LINE, MUTED, '본문을 확인해주세요'),
    'ready': (CARD, CARD_LINE, MUTED, '요약 전'),
    'processing': (NOTICE, NOTICE_LINE, ACCENT, '요약 중입니다'),
    'success': ('#e9f6ee', '#cfe9da', '#1f7a45', '요약 완료'),
    'partial_success': (NOTICE, NOTICE_LINE, ACCENT, '일부 항목 확인 필요'),
    'model_error': ('#fdeeee', '#f7d5d5', '#c0392b', '요약 실패'),
    'cancelled': (CARD, CARD_LINE, MUTED, '요청을 취소했습니다'),
}


class FloatingPetApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title('공문 요약')
        self.root.overrideredirect(True)
        self.root.attributes('-topmost', True)
        self.root.configure(bg=BG)
        self.root.geometry('380x92+80+120')
        self.root.protocol('WM_DELETE_WINDOW', self.close)

        self.family = pick_family(root)
        self.fonts = build_fonts(self.family)

        self.state = 'idle'
        self.source_text = ''
        self.summary = None
        self.active_tab = SUMMARY_GROUPS[0][0]
        self.tab_hits = []
        self.cancel_event = threading.Event()
        self.request_id = 0
        self.closed = False
        self.ollama_available = False
        self.drag_origin = None
        self.client = OllamaClient()
        self.model_var = tk.StringVar(value='qwen3:4b')
        self.url_var = tk.StringVar(value='http://127.0.0.1:11434')
        self.length_var = tk.StringVar(value='standard')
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
        self.root.geometry('380x680')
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

        self.status_canvas = tk.Canvas(outer, bg=BG, highlightthickness=0, height=38)
        self.status_canvas.pack(fill='x', pady=(12, 10))

        self.keypoint_canvas = tk.Canvas(outer, bg=BG, highlightthickness=0, height=54)
        self.keypoint_canvas.pack(fill='x')
        self.keypoint_label = tk.Label(
            self.keypoint_canvas, bg=NOTICE, fg=INK, font=self.fonts['bold'],
            justify='left', anchor='nw', wraplength=330,
        )
        self.keypoint_canvas.bind('<Configure>', self._layout_keypoint_card)

        length_row = tk.Frame(outer, bg=BG)
        length_row.pack(fill='x', pady=(10, 0))
        tk.Label(length_row, text='요약 길이', bg=BG, fg=MUTED, font=self.fonts['small']).pack(side='left')
        self.length_canvas = tk.Canvas(length_row, bg=BG, highlightthickness=0, height=26, width=180)
        self.length_canvas.pack(side='left', padx=(8, 0))
        self.length_canvas.bind('<Button-1>', self._on_length_click)
        self.length_hits = []

        self.source_canvas = tk.Canvas(outer, bg=BG, highlightthickness=0, height=78)
        self.source_canvas.pack(fill='x', pady=(10, 0))
        self.source_box = tk.Text(
            self.source_canvas, wrap='word', bg=CARD, fg=BODY, font=self.fonts['body'],
            relief='flat', highlightthickness=0, padx=12, pady=10, insertbackground=BODY,
        )
        self.source_canvas.bind('<Configure>', self._layout_source_card)

        self.run_button = ttk.Button(outer, text='요약 실행', style='Accent.TButton', command=self.run_summary)
        self.run_button.pack(fill='x', pady=(10, 2))

        self.status_label = tk.Label(outer, textvariable=self.status_var, anchor='w', bg=BG, fg=MUTED, font=self.fonts['small'])
        self.status_label.pack(fill='x', pady=(6, 6))

        self.tab_canvas = tk.Canvas(outer, bg=BG, highlightthickness=0, height=30)
        self.tab_canvas.pack(fill='x')
        self.tab_canvas.bind('<Button-1>', self._on_tab_click)
        self.tab_canvas.bind('<Configure>', lambda _event: self._draw_tabs())

        # 면책 문구를 먼저 아래에 고정해야 본문이 늘어나도 밀려나지 않습니다.
        tk.Label(outer, text=DISCLAIMER, bg=BG, fg=MUTED, font=self.fonts['small'],
                 anchor='center', wraplength=330).pack(side='bottom', fill='x', pady=(8, 0))

        self.content = tk.Text(
            outer, wrap='word', bg=BG, fg=BODY, font=self.fonts['body'], relief='flat', height=6,
            highlightthickness=0, padx=0, pady=8, spacing1=2, spacing3=6, cursor='arrow',
        )
        self.content.pack(side='top', fill='both', expand=True, pady=(10, 0))
        self.content.tag_configure('section', font=self.fonts['section'], foreground=INK, spacing1=10, spacing3=8)
        self.content.tag_configure('subhead', font=self.fonts['bold'], foreground=MUTED, spacing1=8, spacing3=2)
        self.content.tag_configure('item', lmargin1=0, lmargin2=14, spacing3=6)
        self.content.tag_configure('detail', font=self.fonts['body'], foreground=BODY)
        self.content.tag_configure('bullet', font=self.fonts['bold'], foreground=ACCENT)
        self.content.tag_configure('empty', font=self.fonts['body'], foreground=MUTED)
        self.content.bind('<Key>', lambda _event: 'break')

        style_buttons(ttk.Style(), self.fonts)
        self._draw_status()
        self._layout_keypoint_card()
        self._draw_length_pills()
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
        tk.Label(header, text='공문 요약', bg=BG, fg=INK, font=self.fonts['title']).pack(side='left', padx=(8, 0))

        self.icons = HeaderIconBar(header, self.family)
        self.icons.add('close', '✕', self.collapse, tooltip='접기')
        self.icons.add('settings', '⚙', self.open_settings, tooltip='Ollama 설정')
        self.icons.add('copy', '⧉', self.copy_result, tooltip='결과 복사')
        self.icons.add('refresh', '✎', self.read_clipboard, tooltip='클립보드 다시 읽기')

        header.bind('<ButtonPress-1>', self.start_drag)
        header.bind('<B1-Motion>', self.drag)
        header.bind('<Button-3>', self.context_menu)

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

    def _layout_keypoint_card(self, _event=None):
        canvas = self.keypoint_canvas
        canvas.delete('card')
        width = canvas.winfo_width() or 340
        height = int(canvas['height'])
        round_rect(canvas, 1, 1, width - 1, height - 1, 12, fill=NOTICE, outline=NOTICE_LINE, tags='card')
        self.keypoint_label.configure(wraplength=width - 28)
        if not canvas.find_withtag('label'):
            canvas.create_window(0, 0, window=self.keypoint_label, anchor='nw', tags='label')
        canvas.itemconfigure('label', width=width - 24)
        canvas.coords('label', 12, 10)
        canvas.tag_raise('label')
        keypoint = (self.summary or {}).get('keyPoint') if self.summary else None
        self.keypoint_label.configure(text=keypoint or '요약 실행을 누르면 핵심 내용이 여기에 표시됩니다.')

    def _draw_status(self):
        canvas = self.status_canvas
        canvas.delete('all')
        canvas.update_idletasks()
        width = max(canvas.winfo_width(), 340)
        fill, line, ink, label = STATUS_TONES.get(self.state, STATUS_TONES['idle'])
        round_rect(canvas, 1, 1, width - 1, 37, 10, fill=fill, outline=line)
        canvas.create_oval(14, 15, 22, 23, fill=ink, outline=ink)
        canvas.create_text(32, 19, text=label, anchor='w', fill=ink, font=self.fonts['bold'])

    def _draw_length_pills(self):
        canvas = self.length_canvas
        canvas.delete('all')
        self.length_hits = []
        measure = tkfont.Font(root=self.root, family=self.family, size=8)
        x = 0
        for value, label in LENGTHS:
            width = measure.measure(label) + 18
            selected = value == self.length_var.get()
            round_rect(canvas, x, 1, x + width, 25, 12,
                       fill=INK if selected else PILL, outline=INK if selected else PILL)
            canvas.create_text(x + width / 2, 13, text=label,
                               fill='#ffffff' if selected else BODY, font=self.fonts['small'])
            self.length_hits.append((x, x + width, value))
            x += width + 4
        canvas.configure(width=x)

    def _on_length_click(self, event):
        for start, end, value in self.length_hits:
            if start <= event.x <= end:
                self.length_var.set(value)
                self._draw_length_pills()
                return

    def _draw_tabs(self):
        canvas = self.tab_canvas
        canvas.delete('all')
        self.tab_hits = []
        measure = tkfont.Font(root=self.root, family=self.family, size=9)
        x = 0
        for key, label, _fields in SUMMARY_GROUPS:
            width = measure.measure(label) + 24
            selected = key == self.active_tab
            round_rect(canvas, x, 2, x + width, 28, 13,
                       fill=INK if selected else PILL, outline=INK if selected else PILL)
            canvas.create_text(x + width / 2, 15, text=label,
                               fill='#ffffff' if selected else BODY, font=self.fonts['body'])
            self.tab_hits.append((x, x + width, key))
            x += width + 6

    def _on_tab_click(self, event):
        for start, end, key in self.tab_hits:
            if start <= event.x <= end:
                self.active_tab = key
                self._draw_tabs()
                self._render_content()
                return

    def _render_content(self):
        box = self.content
        box.configure(state='normal')
        box.delete('1.0', 'end')
        if not self.summary:
            box.insert('end', '원문을 확인한 뒤 요약 실행을 누르세요.\n', 'empty')
            box.configure(state='disabled')
            return
        group = next(g for g in SUMMARY_GROUPS if g[0] == self.active_tab)
        _key, label, fields = group
        box.insert('end', label + '\n', 'section')
        any_item = False
        for field in fields:
            items = self.summary.get(field) or []
            if not items:
                continue
            any_item = True
            box.insert('end', FIELD_LABELS[field] + '\n', 'subhead')
            for item in items:
                start = box.index('end-1c')
                box.insert('end', '•  ', 'bullet')
                box.insert('end', str(item) + '\n', 'detail')
                box.tag_add('item', start, box.index('end-1c'))
        if not any_item:
            box.insert('end', '해당 항목이 없습니다.\n', 'empty')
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
        self._draw_status()
        self.update_action_state()

    def update_action_state(self):
        if not hasattr(self, 'run_button'):
            return
        if self.state == 'processing':
            self.run_button.configure(text='취소', style='TButton', command=self.cancel, state='normal')
        else:
            # model_error/cancelled 이후에도 유효한 본문이 남아 있으면 재시도할 수 있어야 합니다.
            ready = self.state != 'invalid_input' and self.ollama_available and bool(self.source_text)
            label = '다시 요약' if self.summary else '요약 실행'
            self.run_button.configure(text=label, style='Accent.TButton', command=self.run_summary,
                                      state='normal' if ready else 'disabled')
        if hasattr(self, 'icons'):
            self.icons.set_enabled('copy', bool(self.summary))

    def run_summary(self):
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
        self.status_var.set('Ollama에서 요약 중...')
        self._draw_status()
        self.update_action_state()
        length = self.length_var.get()
        threading.Thread(target=self._summarize_worker, args=(request_id, request_cancel, length), daemon=True).start()

    def _summarize_worker(self, request_id: int, cancel_event: threading.Event, length: str):
        try:
            result = self.client.summarize(self.source_text, length, self.model_var.get(), cancel_event)
        except OllamaError as exc:
            self.root.after(0, self._finish_summary, request_id, cancel_event, None, str(exc))
            return
        self.root.after(0, self._finish_summary, request_id, cancel_event, result, None)

    def _finish_summary(self, request_id: int, cancel_event: threading.Event, result, error):
        if self.closed or request_id != self.request_id or cancel_event.is_set():
            return
        if error or result is None:
            self.state = 'model_error'
            self.status_var.set(error or '요약에 실패했습니다')
        else:
            self.state = result.status
            self.summary = result.data
            self.active_tab = SUMMARY_GROUPS[0][0]
            self.status_var.set('요약 완료' if result.status == 'success' else '일부 항목이 비어 있습니다')
        self._draw_status()
        self._layout_keypoint_card()
        self._draw_tabs()
        self._render_content()
        self.update_action_state()

    def cancel(self):
        if self.state == 'processing':
            self.cancel_event.set()
            self.request_id += 1
            self.state = 'cancelled'
            self.status_var.set('요청을 취소했습니다')
            self._draw_status()
            self.update_action_state()

    def copy_result(self):
        if not self.summary:
            return
        lines = [self.summary.get('keyPoint', '')]
        for _key, label, fields in SUMMARY_GROUPS:
            for field in fields:
                items = self.summary.get(field) or []
                if not items:
                    continue
                lines.append('')
                lines.append(f'[{FIELD_LABELS[field]}]')
                lines.extend(f'- {item}' for item in items)
        self.root.clipboard_clear()
        self.root.clipboard_append('\n'.join(lines).strip())
        self.status_var.set('요약 결과를 클립보드에 복사했습니다')

    def reset(self):
        self.summary = None
        self.state = 'idle'
        self.status_var.set('본문을 복사한 뒤 다시 읽어주세요')
        self._draw_status()
        self._layout_keypoint_card()
        self._render_content()
        self.update_action_state()

    # ---------- 설정 ----------

    def open_settings(self):
        window = tk.Toplevel(self.root)
        window.title('설정')
        window.configure(bg=BG, padx=18, pady=16)
        window.attributes('-topmost', True)
        tk.Label(window, text='Ollama 주소', bg=BG, fg=BODY, font=self.fonts['body'], anchor='w').pack(fill='x')
        ttk.Entry(window, textvariable=self.url_var, width=34).pack(fill='x', pady=(2, 10))
        tk.Label(window, text='모델명', bg=BG, fg=BODY, font=self.fonts['body'], anchor='w').pack(fill='x')
        ttk.Entry(window, textvariable=self.model_var, width=34).pack(fill='x', pady=(2, 12))
        result_var = tk.StringVar(value='연결 확인을 눌러주세요')
        tk.Label(window, textvariable=result_var, bg=BG, fg=MUTED, font=self.fonts['small'], anchor='w',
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
