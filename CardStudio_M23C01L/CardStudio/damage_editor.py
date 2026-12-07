"""One table for damage editing across existing native cards."""
import tkinter as tk
from tkinter import ttk
from editor_core import editable_card_catalog
from card_details import stage_damage


class DamageEditor(ttk.Frame):
    def __init__(self,parent,app):
        super().__init__(parent);self.app=app;self.rows=[]
        self.query=tk.StringVar();self.damage=tk.StringVar()
        ttk.Label(self,text='Chọn một hoặc nhiều card (Ctrl / Shift), nhập damage rồi lưu vào project.',
            font=('Segoe UI',11,'bold')).pack(anchor='w')
        ttk.Label(self,text='Chỉnh damage cơ sở cho mọi card gốc; không cần phân tích từng hiệu ứng. Damage riêng của phần đòn đã custom vẫn được giữ.',wraplength=1000).pack(anchor='w',pady=5)
        bar=ttk.Frame(self);bar.pack(fill='x',pady=6)
        ttk.Label(bar,text='Tìm ID / tên').pack(side='left')
        ttk.Entry(bar,textvariable=self.query,width=28).pack(side='left',padx=6)
        ttk.Button(bar,text='Chọn tất cả kết quả',command=self.select_all).pack(side='left')
        ttk.Label(bar,text='Damage mới (0–65535)').pack(side='left',padx=(20,4))
        ttk.Entry(bar,textvariable=self.damage,width=9).pack(side='left')
        ttk.Button(bar,text='Lưu damage các card đã chọn',command=self.apply).pack(side='left',padx=6)
        body=ttk.Frame(self);body.pack(fill='both',expand=True)
        self.tree=ttk.Treeview(body,columns=('id','name','power','state'),show='headings',selectmode='extended')
        for key,title,width in [('id','ID',65),('name','Tên card',330),('power','Damage cơ sở',130),('state','Trạng thái',300)]:
            self.tree.heading(key,text=title);self.tree.column(key,width=width)
        scroll=ttk.Scrollbar(body,orient='vertical',command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set);scroll.pack(side='right',fill='y');self.tree.pack(fill='both',expand=True)
        self.tree.bind('<Double-1>',self.open_card);self.tree.bind('<<TreeviewSelect>>',self.selected)
        self.query.trace_add('write',lambda *_:self.fill())
        self.count=tk.StringVar();ttk.Label(self,textvariable=self.count).pack(anchor='w',pady=5)

    def refresh(self):
        self.rows=editable_card_catalog(self.app.romdata,self.app.project,
            experimental=self.app.experimental_var.get()) if self.app.romdata and getattr(self.app,'rom_editable',True) else []
        self.fill()

    def fill(self):
        self.tree.delete(*self.tree.get_children());query=self.query.get().strip().casefold()
        for row in self.rows:
            if not query or query in f'{row["id"]} {row["name"]} {row["display_name"]}'.casefold():
                self.tree.insert('','end',iid=str(row['id']),values=(row['id'],row['display_name'],row['power'],row['state']))
        self.count.set(f'{len(self.tree.get_children())} card hiển thị · {len(self.app.project["cards"])} card đã có thay đổi trong project. Nhấp đúp để mở chi tiết.')

    def select_all(self):
        enabled={str(r['id']) for r in self.rows if r['enabled']}
        self.tree.selection_set([i for i in self.tree.get_children() if i in enabled])

    def selected(self,_=None):
        selected=self.tree.selection()
        if len(selected)==1:self.damage.set(str(self.tree.item(selected[0],'values')[2]))

    def apply(self):
        try:
            selected=self.tree.selection()
            if not selected:raise ValueError('Chọn ít nhất một card')
            disabled={r['id'] for r in self.rows if not r['enabled']}
            if disabled.intersection(map(int,selected)):raise ValueError('Các ID thử nghiệm cần bật chế độ thử nghiệm và chọn mẫu hiệu ứng trước.')
            if not self.app.flush_current_card():return
            self.app.project=stage_damage(self.app.project,map(int,selected),int(self.damage.get()))
            self.app._reload_session_views()
            self.app.info(f'Đã lưu damage cho {len(selected)} card vào project. Lưu project hoặc xuất ROM để giữ kết quả.')
        except (ValueError,KeyError) as exc:self.app.error(exc)

    def open_card(self,_=None):
        selected=self.tree.selection()
        if len(selected)==1:
            self.app.id_var.set(selected[0]);self.app.load_card();self.app.tabs.select(self.app.tab_data)
