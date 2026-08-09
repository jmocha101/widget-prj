import threading
import json
from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk

from src.core.input import validate_source_text
from src.ollama_client import OllamaClient, OllamaError
from src.pets import DEFAULT_PET_TYPE, PET_OPTIONS, normalize_pet_type


BG = '#10202b'
PANEL = '#172f3d'
ACCENT = '#72e6c2'
TEXT = '#eef7f5'
MUTED = '#a7c2bd'


class FloatingPetApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title('공문 요약 펫')
        self.root.overrideredirect(True)
        self.root.attributes('-topmost', True)
        self.root.configure(bg=BG)
        self.root.geometry('88x88+80+120')
        self.root.minsize(88, 88)
        self.root.protocol('WM_DELETE_WINDOW', self.close)

        self.state = 'idle'
        self.source_text = ''
        self.result = None
        self.cancel_event = threading.Event()
        self.request_id = 0
        self.closed = False
        self.ollama_available = False
        self.drag_origin = None
        self.client = OllamaClient()
        self.model_var = tk.StringVar(value='qwen3:8b')
        self.url_var = tk.StringVar(value='http://127.0.0.1:11434')
        self.pet_var = tk.StringVar(value=DEFAULT_PET_TYPE)
        self.load_settings()
        self.length_var = tk.StringVar(value='standard')
        self.status_var = tk.StringVar(value='본문을 복사한 뒤 클릭하세요')
        self._build_collapsed()

    def _build_collapsed(self):
        for child in self.root.winfo_children(): child.destroy()
        frame = tk.Frame(self.root, bg=BG, highlightthickness=2, highlightbackground=ACCENT)
        frame.pack(fill='both', expand=True)
        pet = tk.Label(frame, text='🐿', font=('Segoe UI Emoji', 38), bg=BG, fg=ACCENT, cursor='hand2')
        pet.pack(expand=True)
        pet.bind('<Button-1>', lambda _event: self.expand())
        pet.bind('<B1-Motion>', self.drag)
        pet.bind('<ButtonPress-1>', self.start_drag)
        pet.bind('<Button-3>', self.context_menu)
        frame.bind('<Button-3>', self.context_menu)

    def expand(self):
        self.root.geometry('430x650')
        self._build_expanded()
        self.read_clipboard()

    def _build_expanded(self):
        for child in self.root.winfo_children(): child.destroy()
        outer = tk.Frame(self.root, bg=BG, padx=16, pady=14)
        outer.pack(fill='both', expand=True)
        header = tk.Frame(outer, bg=BG)
        header.pack(fill='x')
        tk.Label(header, text='공문 요약 펫', font=('Segoe UI', 15, 'bold'), bg=BG, fg=TEXT).pack(side='left')
        ttk.Button(header, text='−', command=self.collapse, width=3).pack(side='right')
        ttk.Button(header, text='설정', command=self.open_settings).pack(side='right', padx=(0, 4))

        self.status_label = tk.Label(outer, textvariable=self.status_var, anchor='w', bg=BG, fg=ACCENT)
        self.status_label.pack(fill='x', pady=(10, 6))
        tk.Label(outer, text='감지된 공문 본문', bg=BG, fg=MUTED, anchor='w').pack(fill='x')
        self.source_box = tk.Text(outer, height=8, wrap='word', bg=PANEL, fg=TEXT, insertbackground=TEXT, relief='flat', padx=10, pady=8)
        self.source_box.pack(fill='x', pady=(4, 4))
        ttk.Button(outer, text='클립보드 다시 읽기', command=self.read_clipboard).pack(anchor='e')

        options = tk.Frame(outer, bg=BG)
        options.pack(fill='x', pady=(12, 6))
        tk.Label(options, text='요약 길이', bg=BG, fg=MUTED).pack(side='left')
        for label, value in [('짧게', 'short'), ('표준', 'standard'), ('상세', 'detailed')]:
            ttk.Radiobutton(options, text=label, value=value, variable=self.length_var).pack(side='left', padx=5)
        action_bar = tk.Frame(outer, bg=BG)
        action_bar.pack(fill='x', pady=(4, 10))
        self.summarize_button = ttk.Button(action_bar, text='내용요약 실행', command=self.summarize)
        self.summarize_button.pack(side='left', fill='x', expand=True)
        self.cancel_button = ttk.Button(action_bar, text='취소', command=self.cancel)
        self.cancel_button.pack(side='left', padx=(6, 0))
        self.result_box = tk.Text(outer, height=13, wrap='word', bg=PANEL, fg=TEXT, relief='flat', padx=10, pady=8, state='disabled')
        self.result_box.pack(fill='both', expand=True)
        actions = tk.Frame(outer, bg=BG)
        actions.pack(fill='x', pady=(8, 0))
        ttk.Button(actions, text='결과 복사', command=self.copy_result).pack(side='left')
        ttk.Button(actions, text='다시 생성', command=self.summarize).pack(side='left', padx=6)
        ttk.Button(actions, text='초기화', command=self.reset).pack(side='right')
        self.update_action_state()

    def start_drag(self, event):
        self.drag_origin = (event.x_root, event.y_root, self.root.winfo_x(), self.root.winfo_y())

    def open_settings(self):
        dialog = tk.Toplevel(self.root)
        dialog.title('Ollama 설정')
        dialog.configure(bg=BG)
        dialog.transient(self.root)
        dialog.grab_set()
        content = tk.Frame(dialog, bg=BG, padx=16, pady=16)
        content.pack(fill='both', expand=True)
        tk.Label(content, text='Ollama 주소', bg=BG, fg=MUTED).pack(anchor='w')
        tk.Entry(content, textvariable=self.url_var, width=42).pack(fill='x', pady=(3, 10))
        tk.Label(content, text='모델명', bg=BG, fg=MUTED).pack(anchor='w')
        tk.Entry(content, textvariable=self.model_var, width=42).pack(fill='x', pady=(3, 10))
        tk.Label(content, text='펫 선택', bg=BG, fg=MUTED).pack(anchor='w')
        for key, label, _filename in PET_OPTIONS:
            ttk.Radiobutton(content, text=label, value=key, variable=self.pet_var,
                            command=self.apply_pet_choice).pack(anchor='w')
        message = tk.StringVar(value='연결 확인을 눌러 상태를 확인하세요.')
        tk.Label(content, textvariable=message, bg=BG, fg=ACCENT, wraplength=330, justify='left').pack(fill='x', pady=(4, 10))

        def check_connection():
            message.set('확인 중...')
            def worker():
                try:
                    ok, status = OllamaClient(self.url_var.get(), timeout=8).check(self.model_var.get())
                except OllamaError as exc:
                    ok, status = False, f'연결할 수 없습니다: {exc}'
                dialog.after(0, lambda: message.set(status))
                self.ollama_available = ok
                if ok: self.save_settings()
            threading.Thread(target=worker, daemon=True).start()

        ttk.Button(content, text='연결 확인', command=check_connection).pack(fill='x')

    def drag(self, event):
        if not self.drag_origin: return
        ox, oy, wx, wy = self.drag_origin
        self.root.geometry(f'+{wx + event.x_root - ox}+{wy + event.y_root - oy}')

    def context_menu(self, event=None):
        menu = tk.Menu(self.root, tearoff=False)
        menu.add_command(label='요약 패널 열기', command=self.expand)
        menu.add_command(label='숨기기', command=self.root.withdraw)
        menu.add_separator()
        menu.add_command(label='종료', command=self.close)
        menu.tk_popup(self.root.winfo_pointerx(), self.root.winfo_pointery())

    def read_clipboard(self):
        try: raw = self.root.clipboard_get()
        except tk.TclError: raw = ''
        result = validate_source_text(raw)
        self.source_text = result.text
        self.source_box.delete('1.0', 'end')
        self.source_box.insert('1.0', self.source_text[:4000])
        self.state = 'ready' if result.valid else 'invalid_input' if self.source_text else 'idle'
        self.status_var.set(('본문 감지됨 · ' + str(len(self.source_text)) + '자') if result.valid else '본문을 복사한 뒤 다시 읽어주세요')
        self.update_action_state()

    def update_action_state(self):
        if hasattr(self, 'summarize_button'):
            self.summarize_button.configure(state='normal' if self.state in ('ready', 'success', 'partial_success') and self.ollama_available else 'disabled')
            self.cancel_button.configure(state='normal' if self.state == 'processing' else 'disabled')

    def summarize(self):
        edited_source = self.source_box.get('1.0', 'end').strip()
        validation = validate_source_text(edited_source)
        if not validation.valid or self.state == 'processing' or not self.ollama_available: return
        self.source_text = validation.text
        self.request_id += 1
        request_id = self.request_id
        request_cancel = threading.Event()
        self.cancel_event = request_cancel
        self.state = 'processing'; self.status_var.set('Ollama에서 요약 중...'); self.update_action_state()
        threading.Thread(target=self._summarize_worker, args=(request_id, request_cancel), daemon=True).start()

    def cancel(self):
        if self.state == 'processing':
            self.cancel_event.set()
            self.request_id += 1
            self.state = 'cancelled'
            self.status_var.set('요청을 취소했습니다')
            self.update_action_state()

    def _summarize_worker(self, request_id, request_cancel):
        try:
            self.client = OllamaClient(self.url_var.get())
            response = self.client.summarize(self.source_text, self.length_var.get(), self.model_var.get(), request_cancel)
            self.safe_after(lambda: self.show_result(response, request_id))
        except Exception as exc:
            self.safe_after(lambda: self.show_error(str(exc), request_id))

    def safe_after(self, callback):
        if self.closed: return
        try:
            self.root.after(0, callback)
        except tk.TclError:
            pass

    def show_result(self, response, request_id):
        if request_id != self.request_id or self.state == 'cancelled': return
        self.result = response
        self.state = response.status
        if response.status == 'model_error': self.show_error(response.error); return
        data = response.data
        lines = [f'핵심 요지\n{data["keyPoint"]}', '', '주요 요청사항', *[f'• {x}' for x in data['requests']], '', '기한 및 일정', *[f'• {x}' for x in data['deadlines']], '', '관련 기관·담당자', *[f'• {x}' for x in data['contacts']], '', '유의사항 및 후속 조치', *[f'• {x}' for x in data['cautions']], '', '근거 문장', *[f'• {x}' for x in data['evidence']], '', 'AI 생성 결과이므로 원문 확인 필요']
        self.result_box.configure(state='normal'); self.result_box.delete('1.0', 'end'); self.result_box.insert('1.0', '\n'.join(lines)); self.result_box.configure(state='disabled')
        self.status_var.set('요약 완료' if response.status == 'success' else '부분 성공 · 확인 필요 항목을 검토하세요'); self.update_action_state()

    def show_error(self, message, request_id=None):
        if request_id is not None and request_id != self.request_id: return
        self.state = 'model_error'; self.status_var.set(f'Ollama 오류: {message}'); self.update_action_state()

    def copy_result(self):
        if not self.result_box: return
        self.root.clipboard_clear(); self.root.clipboard_append(self.result_box.get('1.0', 'end').strip()); self.status_var.set('결과를 클립보드에 복사했습니다')

    def reset(self):
        self.source_text = ''; self.result = None; self.state = 'idle'; self.source_box.delete('1.0', 'end'); self.result_box.configure(state='normal'); self.result_box.delete('1.0', 'end'); self.result_box.configure(state='disabled'); self.status_var.set('본문을 복사한 뒤 클릭하세요'); self.update_action_state()

    def save_settings(self):
        Path('settings.json').write_text(json.dumps({
            'ollama_url': self.url_var.get(),
            'model': self.model_var.get(),
            'pet_type': normalize_pet_type(self.pet_var.get()),
        }), encoding='utf-8')

    def load_settings(self):
        path = Path('settings.json')
        if not path.exists(): return
        try:
            values = json.loads(path.read_text(encoding='utf-8'))
            self.url_var.set(values.get('ollama_url', self.url_var.get()))
            self.model_var.set(values.get('model', self.model_var.get()))
            self.pet_var.set(normalize_pet_type(values.get('pet_type')))
        except (OSError, json.JSONDecodeError):
            pass

    def apply_pet_choice(self):
        self.pet_var.set(normalize_pet_type(self.pet_var.get()))
        self.save_settings()
        if self.root.winfo_width() <= 88:
            self._build_collapsed()

    def collapse(self):
        self.root.geometry('88x88'); self._build_collapsed()

    def close(self):
        self.closed = True
        self.request_id += 1
        self.cancel_event.set(); self.root.destroy()


def run():
    root = tk.Tk()
    FloatingPetApp(root)
    root.mainloop()


if __name__ == '__main__':
    run()
