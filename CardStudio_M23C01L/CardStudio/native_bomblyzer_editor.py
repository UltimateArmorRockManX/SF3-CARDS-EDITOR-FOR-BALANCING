"""Embedded native explosion-damage input; no utility conversion or hit pinning."""
import tkinter as tk
from tkinter import ttk,messagebox
from embedded_editor import EmbeddedEditor
from editor_core import verify_rom
from editor_navigation import add_card_navigation
from native_bomblyzer import native_values,COMPONENT

def uses_bomblyzer_editor(app,card):
    if app.romdata is None:return False
    entry=app.project['cards'].get(str(card),{})
    if entry.get('effect_donor',card)!=120 or entry.get('advanced'):return False
    try:app.component_library_pane.library.prepare_source_program([{} for _ in range(6)],card_id=card,donor_id=120)
    except (ValueError,AttributeError):pass
    else:return False
    try:
        native_values(app.romdata,card,entry);app.component_library_pane.library.component(COMPONENT);return True
    except (ValueError,KeyError):return False

class NativeBomblyzerEditor(EmbeddedEditor):
    def __init__(self,app):
        self.app=app;self.card_id=int(app.id_var.get());self.library=app.component_library_pane.library
        current=native_values(app.romdata,self.card_id,app.project['cards'].get(str(self.card_id),{}))
        self.damage=tk.StringVar(value=str(current['base_explosion_damage']));self.saved_value=self.damage.get()
        super().__init__(app);self.title('Bomblyzer · kích nổ vật thể')
        outer=ttk.Frame(self.content,padding=18);outer.pack(fill='both',expand=True);add_card_navigation(outer,app,self.card_id)
        ttk.Label(outer,text='Bomblyzer · kích nổ các vật thể trên sân',font=('Segoe UI',12,'bold')).pack(anchor='w',pady=8)
        row=ttk.Frame(outer);row.pack(anchor='w',pady=10)
        ttk.Label(row,text='Damage cơ sở mỗi vụ nổ (0–32767)').pack(side='left');ttk.Entry(row,textvariable=self.damage,width=12).pack(side='left',padx=12)
        ttk.Label(outer,text='Mỗi vật thể hợp lệ tạo một vụ nổ ở vị trí của nó; không có vật thể thì không có vụ nổ. Đã kiểm chứng damage trên 8 ô xung quanh. Số vụ nổ và thứ tự phụ thuộc vật thể đang có trên sân, không phải số hit cố định.',wraplength=800).pack(anchor='w',pady=8)
        ttk.Label(outer,text='Game tiếp tục xử lý hỗ trợ, ngữ cảnh, iframe và các tương tác từng vụ nổ. Chỉnh giá trị này giữ handler và hoạt ảnh gốc; chỉ xem hoặc lưu form chưa đổi không ghi đè dữ liệu. Đây là damage đầu vào, không cam kết mọi mục tiêu đều mất đúng số HP đó.',wraplength=800).pack(anchor='w',pady=8)
        if current['native_signed_power']<0:
            ttk.Label(outer,text='Metadata hiện tại nằm ngoài khoảng damage dương đã kiểm chứng; chưa phân loại thành damage cuối cùng. Chỉ xem vẫn giữ nguyên giá trị.',wraplength=800).pack(anchor='w',pady=8)
        ttk.Button(outer,text='Lưu damage vào project',command=self.apply).pack(anchor='e',pady=15)
    def is_dirty(self):return self.damage.get()!=self.saved_value
    def error(self,e):self.app.error(e)
    def apply(self):
        try:
            if not self.is_dirty():self.app.info('Không có thay đổi damage Bomblyzer.');return True
            if int(self.app.id_var.get())!=self.card_id or self.app.loaded_card_id!=self.card_id:raise ValueError('Chọn lại đúng card trước khi lưu')
            result,_=self.library.prepare_native_bomblyzer_damage(self.app.romdata,int(self.damage.get()),project=self.app.project,variant='RJ' if verify_rom(self.app.romdata)=='CRRJ' else 'BA',card_id=self.card_id)
            self.app.validate_source_library(result);self.app.project=result;self.app.load_card();self.app.damage_editor.refresh()
            self.saved_value=self.damage.get();self.app.tabs.select(self);self.app.info(f'Đã lưu damage Bomblyzer cho ID{self.card_id}. Có thể tiếp tục sửa.');return True
        except ValueError as e:self.error(e);return False
