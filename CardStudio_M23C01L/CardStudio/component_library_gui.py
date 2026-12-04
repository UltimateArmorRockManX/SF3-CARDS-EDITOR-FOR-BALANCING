"""Search the actual component registry without loading or editing a ROM."""
import json
import tkinter as tk
from tkinter import ttk

from component_library import ComponentLibrary, LAYERS, LEVELS


class ComponentLibraryPane(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent)
        self.library = None
        self.query_var = tk.StringVar()
        self.card_var = tk.StringVar()
        self.variant_var = tk.StringVar(value='BA')
        self.layer_var = tk.StringVar(value='interaction')
        self.level_var = tk.StringVar(value='all')
        self.backend_var = tk.BooleanVar(value=False)
        self.summary_var = tk.StringVar()
        self.result_var = tk.StringVar()
        ttk.Label(self, text='Thư viện hành động / object / hit / hiệu ứng / tương tác / tài nguyên').pack(anchor='w')
        ttk.Label(self, textvariable=self.summary_var, wraplength=1050).pack(anchor='w', pady=4)
        bar = ttk.Frame(self)
        bar.pack(fill='x', pady=5)
        ttk.Label(bar, text='Tìm').pack(side='left')
        search = ttk.Entry(bar, textvariable=self.query_var, width=24)
        search.pack(side='left', fill='x', expand=True, padx=4)
        search.bind('<Return>', lambda _: self.refresh())
        ttk.Label(bar, text='Card ID').pack(side='left')
        card = ttk.Entry(bar, textvariable=self.card_var, width=6)
        card.pack(side='left', padx=4)
        card.bind('<Return>', lambda _: self.refresh())
        for variable, values, width in [(self.variant_var, ('BA', 'RJ'), 4),
                                        (self.layer_var, ('all', *LAYERS), 13),
                                        (self.level_var, ('all', *LEVELS), 23)]:
            box = ttk.Combobox(bar, textvariable=variable, values=values, state='readonly', width=width)
            box.pack(side='left', padx=3)
            box.bind('<<ComboboxSelected>>', lambda _: self.refresh())
        ttk.Button(bar, text='Lọc', command=self.refresh).pack(side='left', padx=3)
        ttk.Checkbutton(self, text='Chỉ mục có backend thử nghiệm hiện hữu', variable=self.backend_var,
                        command=self.refresh).pack(anchor='w')
        ttk.Label(self, textvariable=self.result_var, foreground='#345').pack(anchor='w', pady=4)
        split = ttk.Panedwindow(self, orient='vertical')
        split.pack(fill='both', expand=True)
        rows = ttk.Frame(split)
        self.tree = ttk.Treeview(rows, columns=('label', 'layer', 'level', 'backend'), show='headings', height=11)
        for key, title, width in [('label', 'Thành phần', 400), ('layer', 'Lớp', 100),
                                  ('level', 'Mức bằng chứng', 190), ('backend', 'Backend', 165)]:
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width)
        scroll = ttk.Scrollbar(rows, orient='vertical', command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side='left', fill='both', expand=True)
        scroll.pack(side='right', fill='y')
        self.tree.bind('<<TreeviewSelect>>', self.show_selected)
        self.detail = tk.Text(split, height=13, wrap='word', font=('Consolas', 9), state='disabled')
        from ui_i18n import report_text
        report_text(self.detail)
        split.add(rows, weight=1)
        split.add(self.detail, weight=1)
        try:
            self.library = ComponentLibrary.load()
            summary = self.library.summary
            self.summary_var.set(
                f'397 card BA + 397 card RJ; {summary["component_count"]} mục, gồm '
                f'{summary["asset_entries_without_inferred_card_ownership"]} tài nguyên chưa gán card. '
                f'{summary["existing_backend_components"]} mục nối backend thử nghiệm; phân loại toàn bộ còn mở.')
            self.refresh()
        except (OSError, ValueError, KeyError) as exc:
            self.summary_var.set('Không nạp được thư viện: '+str(exc))

    def _detail(self, text):
        self.detail.configure(state='normal')
        self.detail.delete('1.0', 'end')
        self.detail.insert('1.0', text)
        self.detail.configure(state='disabled')

    def refresh(self):
        if self.library is None:
            return
        try:
            value = self.card_var.get().strip()
            card_id = int(value) if value else None
            rows = self.library.search(text=self.query_var.get(), card_id=card_id,
                variant=self.variant_var.get(), layer=None if self.layer_var.get() == 'all' else self.layer_var.get(),
                level=None if self.level_var.get() == 'all' else self.level_var.get(), backend_only=self.backend_var.get())
            self.tree.delete(*self.tree.get_children())
            for row in rows:
                self.tree.insert('', 'end', iid=row['id'], values=(row['label'], row['layer'], row['level'],
                    row['backend']['adapter'] if row['backend'] else 'Chưa có'))
            self.result_var.set(f'{len(rows)} mục phù hợp. Chọn để xem contract, tham số và bằng chứng.')
            self._detail('')
            if rows:
                self.tree.selection_set(rows[0]['id'])
                self.show_selected()
        except (ValueError, KeyError) as exc:
            self.result_var.set(str(exc))

    def show_selected(self, _event=None):
        selected = self.tree.selection()
        if not selected:
            return
        component = self.library.component(selected[0])
        parameters = None
        value = self.card_var.get().strip()
        if value:
            try:
                parameters = self.library.card(int(value), self.variant_var.get())
            except ValueError:
                pass
        text = component['label']+'\n'+component['level']+'\n\n'
        text += ('Có backend thử nghiệm trong đúng phạm vi contract.' if component['backend']
                 else 'Mục tra cứu/nghiên cứu; chưa có adapter xuất ROM cho thành phần này.')
        text += '\n\n'+json.dumps(component, ensure_ascii=False, indent=2)
        if parameters:
            text += '\n\nPARAMETER RIÊNG CỦA CARD\n'+json.dumps(parameters, ensure_ascii=False, indent=2)
        self._detail(text)
