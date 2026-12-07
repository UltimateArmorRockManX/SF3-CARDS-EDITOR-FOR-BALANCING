"""Embedded per-object HP controls; original Double Stone action stays native."""
import tkinter as tk
from tkinter import ttk,messagebox
from embedded_editor import EmbeddedEditor
from editor_navigation import add_card_navigation
from native_double_stone import current_values,COMPONENT

def uses_double_stone_editor(app,card):
    if app.romdata is None:return False
    entry=app.project['cards'].get(str(card),{})
    if entry.get('effect_donor',card)!=119:return False
    try:
        current_values(app.romdata,card,app.project['cards'].get(str(card),{}))
        app.component_library_pane.library.component(COMPONENT)
        return True
    except (ValueError,KeyError,AssertionError):return False

class NativeDoubleStoneEditor(EmbeddedEditor):
    def __init__(self,app):
        self.app=app;self.card_id=int(app.id_var.get());self.library=app.component_library_pane.library
        values=current_values(app.romdata,self.card_id,app.project['cards'].get(str(self.card_id),{}))
        self.hp=[tk.StringVar(value=str(v)) for v in values['hp']];self.saved_values=self.state()
        super().__init__(app);self.title('Double Stone · HP vật thể')
        outer=ttk.Frame(self.content,padding=18);outer.pack(fill='both',expand=True);add_card_navigation(outer,app,self.card_id)
        ttk.Label(outer,text='Double Stone · hai khối đá',font=('Segoe UI',12,'bold')).pack(anchor='w',pady=8)
        fields=ttk.Frame(outer);fields.pack(anchor='w',pady=10)
        for index,var in enumerate(self.hp):
            ttk.Label(fields,text=f'HP khối đá {index+1} · 1–32767').grid(row=index,column=0,sticky='w',pady=7)
            ttk.Entry(fields,textvariable=var,width=12).grid(row=index,column=1,padx=12)
        ttk.Label(outer,text='HP gốc là 300 cho mỗi khối. Hai ô theo thứ tự tạo đá của game; vị trí thực tế vẫn do nút bấm, hướng nhìn và điều kiện đặt đá quyết định. Khối không tạo được không làm dồn thông số sang khối còn lại.',wraplength=800).pack(anchor='w',pady=8)
        ttk.Label(outer,text='Đây là HP vật thể, tách khỏi damage và hiệu ứng từng hit. Game giữ hành động tung card, hoạt ảnh, kiểm tra ô đặt và cơ chế phá đá gốc. Phần chỉnh input phụ vẫn hoãn. Chỉ xem hoặc lưu form chưa đổi sẽ giữ nguyên cấu hình hiện tại.',wraplength=800).pack(anchor='w',pady=8)
        ttk.Button(outer,text='Lưu HP hai khối đá vào project',command=self.apply).pack(anchor='e',pady=15)
    def state(self):return tuple(v.get() for v in self.hp)
    def is_dirty(self):return self.state()!=self.saved_values
    def error(self,e):self.app.error(e)
    def apply(self):
        try:
            if not self.is_dirty():self.app.info('Không có thay đổi HP Double Stone.');return True
            if int(self.app.id_var.get())!=self.card_id or self.app.loaded_card_id!=self.card_id:raise ValueError('Chọn lại đúng card trước khi lưu')
            op=dict(op='double_stone',hp=[int(v.get()) for v in self.hp])
            result,_=self.library.prepare_utility_program([op],project=self.app.project,card_id=self.card_id,delay_ticks=0)
            result['cards'][str(self.card_id)].update(self.app.card_type_changes(self.card_id,self.app.project['cards'].get(str(self.card_id),{}),result['cards'][str(self.card_id)]))
            self.app.validate_source_library(result);self.app.project=result;self.app.load_card();self.app.damage_editor.refresh()
            self.saved_values=self.state();self.app.tabs.select(self);self.app.info(f'Đã lưu HP Double Stone cho ID{self.card_id}. Có thể tiếp tục sửa.');return True
        except (ValueError,KeyError) as e:self.error(e);return False
