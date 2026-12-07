"""Select which card to edit; separate from choosing an effect template."""
import tkinter as tk
from tkinter import ttk
from embedded_editor import EmbeddedEditor
from editor_core import editable_card_catalog


class CardPicker(EmbeddedEditor):
    def __init__(self,app):
        rows=editable_card_catalog(app.romdata,app.project,experimental=bool(app.experimental_var.get()))
        super().__init__(app,scrollable=False);self.app=app;self.rows=rows;self.by_id={str(r['id']):r for r in rows}
        self.title('CardStudio — Chọn card để sửa');self.geometry('800x560');self.minsize(640,400);self.transient(app)
        body=ttk.Frame(self,padding=12);body.pack(fill='both',expand=True)
        ttk.Label(body,text='Chọn card cần chỉnh',font=('Segoe UI',12,'bold')).pack(anchor='w')
        ttk.Label(body,text='Bạn đang chọn card đích để sửa tên, chỉ số và hiệu ứng. Card mẫu được chọn riêng trong trình soạn.',wraplength=740).pack(anchor='w',pady=(4,9))
        bar=ttk.Frame(body);bar.pack(fill='x');ttk.Label(bar,text='Tên hoặc ID chính xác').pack(side='left')
        self.query=tk.StringVar();search=ttk.Entry(bar,textvariable=self.query);search.pack(side='left',fill='x',expand=True,padx=8)
        self.only_staged=tk.BooleanVar();ttk.Checkbutton(bar,text='Chỉ card đã sửa',variable=self.only_staged,command=self.fill).pack(side='left')
        container=ttk.Frame(body);container.pack(fill='both',expand=True,pady=9)
        self.tree=ttk.Treeview(container,columns=('id','name','power','state'),show='headings',selectmode='browse')
        for key,title,width in [('id','ID',60),('name','Card đang sửa',270),('power','Sát thương',100),('state','Tình trạng',260)]:
            self.tree.heading(key,text=title);self.tree.column(key,width=width,stretch=key in ('name','state'))
        scroll=ttk.Scrollbar(container,orient='vertical',command=self.tree.yview);self.tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side='right',fill='y');self.tree.pack(fill='both',expand=True);self.tree.tag_configure('disabled',foreground='#777')
        self.status=tk.StringVar();ttk.Label(body,textvariable=self.status).pack(anchor='w')
        ttk.Label(body,text='Nhấn “Lưu card vào project” hoặc “Áp dụng” trong trình soạn để giữ chỉnh sửa trước khi chuyển card.\nID407 trở lên chưa được mở rộng trong engine hiện tại.',wraplength=740).pack(anchor='w',pady=(6,8))
        footer=ttk.Frame(body);footer.pack(fill='x');ttk.Button(footer,text='Đóng',command=self.destroy).pack(side='right')
        self.choose=ttk.Button(footer,text='Chỉnh card đang chọn',command=self.open_selected);self.choose.pack(side='right',padx=7)
        self.query.trace_add('write',self.fill);self.tree.bind('<<TreeviewSelect>>',self.update_selection)
        self.tree.bind('<Double-1>',self.open_selected);self.tree.bind('<Return>',self.open_selected);search.bind('<Return>',self.open_selected)
        self.fill();current=app.id_var.get()
        if self.tree.exists(current):self.tree.selection_set(current);self.tree.see(current)
        self.update_selection();search.focus_set()

    def fill(self,*_):
        needle=self.query.get().strip().casefold();self.tree.delete(*self.tree.get_children())
        for row in self.rows:
            if self.only_staged.get() and not row['staged']:continue
            if needle and (row['id']!=int(needle) if needle.isdecimal() else needle not in f'{row["name"]} {row["display_name"]}'.casefold()):continue
            self.tree.insert('','end',iid=str(row['id']),values=(row['id'],row['display_name'],row['power'],row['state']),tags=() if row['enabled'] else ('disabled',))
        count=len(self.tree.get_children());self.status.set(f'{count} card · chọn ID bất kỳ trong danh sách để chỉnh')
        if count==1:self.tree.selection_set(self.tree.get_children()[0])
        self.update_selection()

    def update_selection(self,*_):
        selected=self.tree.selection();enabled=bool(selected) and self.by_id[selected[0]]['enabled']
        self.choose.configure(state='normal' if enabled else 'disabled')

    def open_selected(self,*_):
        selected=self.tree.selection()
        if not selected or not self.by_id[selected[0]]['enabled']:return
        self.app.id_var.set(selected[0]);self.app.load_card();self.app.tabs.select(self.app.tab_data);self.destroy()
