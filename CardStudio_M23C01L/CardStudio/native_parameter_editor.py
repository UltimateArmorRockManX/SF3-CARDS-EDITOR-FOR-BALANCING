"""Embedded threshold editor preserving each native mode and resources."""
import tkinter as tk
from tkinter import ttk,messagebox
from embedded_editor import EmbeddedEditor
from editor_core import verify_rom
from editor_navigation import add_card_navigation
from native_card_parameters import DONORS,threshold_values

def uses_native_parameter_editor(app,card):
    entry=app.project['cards'].get(str(card),{})
    if app.romdata is None or entry.get('effect_donor',card) not in DONORS or entry.get('advanced'):return False
    try:threshold_values(app.romdata,card,entry);return True
    except ValueError:return False

class NativeParameterEditor(EmbeddedEditor):
    def __init__(self,app):
        self.app=app;self.card_id=int(app.id_var.get());self.library=app.component_library_pane.library
        current=threshold_values(app.romdata,self.card_id,app.project['cards'].get(str(self.card_id),{}))
        self.threshold=tk.StringVar(value=str(current['threshold_hp']));self.saved_value=self.threshold.get()
        super().__init__(app);self.title('Black Hole · ngưỡng HP')
        outer=ttk.Frame(self.content,padding=18);outer.pack(fill='both',expand=True);add_card_navigation(outer,app,self.card_id)
        ttk.Label(outer,text='Black Hole · điều kiện HP mục tiêu',font=('Segoe UI',12,'bold')).pack(anchor='w',pady=8)
        row=ttk.Frame(outer);row.pack(anchor='w',pady=10)
        ttk.Label(row,text='Ngưỡng HP (0–32767)').pack(side='left');ttk.Entry(row,textvariable=self.threshold,width=12).pack(side='left',padx=12)
        ttk.Label(outer,text='Game xét mục tiêu còn sống có HP không vượt ngưỡng này, cùng các điều kiện bảo vệ và ô sân riêng. 0 không nhận mục tiêu có HP dương. Đây không phải damage của một hit.',wraplength=760).pack(anchor='w',pady=8)
        if current['mode']==1:
            ttk.Label(outer,text='Darkness Hole: game dùng một nửa ngưỡng (làm tròn xuống) với loại mục tiêu native nhỏ hơn 30; các loại còn lại dùng toàn bộ ngưỡng. Ví dụ ngưỡng 500 cho hai mức 250 và 500. Đây là phân loại nội bộ của mục tiêu, không phải loại Standard/Mega/Giga của card.',wraplength=760).pack(anchor='w',pady=8)
        ttk.Label(outer,text='Chỉnh ngưỡng giữ nguyên chế độ, tốc độ rút HP, hoạt ảnh và handler gốc của từng biến thể. Chỉ xem hoặc lưu form chưa đổi sẽ không ghi đè dữ liệu.',wraplength=760).pack(anchor='w',pady=8)
        ttk.Button(outer,text='Lưu ngưỡng vào project',command=self.apply).pack(anchor='e',pady=15)

    def is_dirty(self):return self.threshold.get()!=self.saved_value
    def error(self,e):self.app.error(e)
    def apply(self):
        try:
            if not self.is_dirty():self.app.info('Không có thay đổi ngưỡng HP.');return True
            if int(self.app.id_var.get())!=self.card_id or self.app.loaded_card_id!=self.card_id:raise ValueError('Chọn lại đúng card trước khi lưu')
            result,_=self.library.prepare_native_card_parameter(self.app.romdata,dict(threshold_hp=int(self.threshold.get())),project=self.app.project,variant='RJ' if verify_rom(self.app.romdata)=='CRRJ' else 'BA',card_id=self.card_id)
            self.app.validate_source_library(result);self.app.project=result;self.app.load_card();self.app.damage_editor.refresh()
            self.saved_value=self.threshold.get();self.app.tabs.select(self);self.app.info(f'Đã lưu ngưỡng HP cho ID{self.card_id}. Có thể tiếp tục sửa.');return True
        except ValueError as e:self.error(e);return False
