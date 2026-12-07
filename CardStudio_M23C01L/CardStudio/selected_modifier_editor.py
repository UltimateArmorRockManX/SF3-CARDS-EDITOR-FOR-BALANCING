"""Selection-time modifiers, separate from action and per-hit forms."""
from copy import deepcopy
import tkinter as tk
from tkinter import ttk,messagebox
from embedded_editor import EmbeddedEditor
from editor_core import verify_rom
from native_selected_modifier import FIELDS

LABELS={'power_bonus':'Cộng sát thương (0–1000)',
        'paralysis_ticks':'Yêu cầu tê liệt (0–3600 nhịp)',
        'gravity_ticks':'Yêu cầu lực hút / gravity (0–3600 nhịp)'}
CONDITIONS={'Không giới hạn hệ':None,'Hỏa':'fire','Thủy':'aqua','Điện':'elec','Mộc':'wood'}
NATIVE_PLUS_IDS={125,149,254,255,256,257}

def current_values(entry,card_id,library,data=None):
    if 'selected_modifier' in entry:return deepcopy(entry['selected_modifier'])
    if data is not None:
        from native_selected_modifier import current_values as stored_values
        stored=stored_values(data,card_id,entry)
        if stored is not None:return stored
    donor=entry.get('effect_donor',card_id)
    values=dict(power_bonus=10,paralysis_ticks=None,gravity_ticks=None)
    if donor==125:values.update(power_bonus=None,gravity_ticks=library.component('interaction.selection.native_gravity_plus_125')['contract']['gravity_request'])
    if donor==149:values.update(power_bonus=None,paralysis_ticks=library.component('interaction.selection.native_support_attack_modifiers')['contract']['native149_assignment'])
    if donor in (254,255,256,257):values.update(power_bonus=30,element_condition={254:'fire',255:'aqua',256:'elec',257:'wood'}[donor])
    return values


class SelectedModifierEditor(EmbeddedEditor):
    def __init__(self,app):
        if app.romdata is None or verify_rom(app.romdata) not in ('CRBJ','CRRJ'):raise ValueError('Open a supported BA or RJ ROM first.')
        library=app.component_library_pane.library
        if library is None:raise ValueError('Chưa nạp thư viện hiệu ứng.')
        self.card_id=int(app.id_var.get());self.library=library;self.app=app
        values=current_values(app.project['cards'].get(str(self.card_id),{}),self.card_id,library,app.romdata)
        super().__init__(app);self.title(f'Card ID{self.card_id} — Sửa card đã chọn trước');self.transient(app);self.geometry('650x450');self.minsize(620,430)
        outer=ttk.Frame(self.content,padding=18);outer.pack(fill='both',expand=True)
        ttk.Label(outer,text='Áp dụng lúc xác nhận chọn card',font=('Arial',12,'bold')).pack(anchor='w')
        ttk.Label(outer,text=f'Khi chọn ID{self.card_id}, các giá trị dưới đây sửa card đã chọn ngay trước nó, nếu card trước đủ điều kiện của game. Modifier được dùng trong bước chọn, trước lúc tung đòn.',wraplength=600).pack(anchor='w',pady=(8,12))
        form=ttk.Frame(outer);form.pack(fill='x');self.values={}
        for i,key in enumerate(FIELDS):
            ttk.Label(form,text=LABELS[key]).grid(row=i,column=0,sticky='w',pady=7)
            var=tk.StringVar(value='' if values[key] is None else str(values[key]));self.values[key]=var
            ttk.Entry(form,textvariable=var,width=12).grid(row=i,column=1,sticky='w',padx=12)
        self.condition=tk.StringVar(value=next(k for k,v in CONDITIONS.items() if v==values.get('element_condition')))
        ttk.Label(form,text='Hệ của card được cộng').grid(row=3,column=0,sticky='w',pady=7)
        ttk.Combobox(form,textvariable=self.condition,values=list(CONDITIONS),state='readonly',width=23).grid(row=3,column=1,sticky='w',padx=12)
        ttk.Label(outer,text='Điều kiện hệ đọc dữ liệu hệ của card trước. Cấu hình nhiều hệ riêng cho từng hit được áp dụng sau bước chọn card.',wraplength=600).pack(anchor='w',pady=5)
        self.saved_state=self.state()
        ttk.Label(outer,text='Trống: giữ giá trị của card trước. 0 ở ô trạng thái: xóa yêu cầu sắp dùng, không xóa trạng thái đang có trên mục tiêu. Cộng sát thương được giới hạn ở 1000.',wraplength=600).pack(anchor='w',pady=(12,8))
        ttk.Label(outer,text='Thứ tự: chọn card → modifier sửa profile → cấu hình riêng của từng hit → game xử lý va chạm và kháng trạng thái.\nƯớc tính khi bộ đếm chạy liên tục: 30 nhịp trạng thái ≈ 1 giây; đồng hồ này khác timeline hành động.',wraplength=600).pack(anchor='w')
        foot=ttk.Frame(self.actions);foot.pack(side='bottom',fill='x',pady=(14,0))
        ttk.Button(foot,text='Lưu modifier vào project',command=self.apply).pack(side='right')
        ttk.Button(foot,text='Gỡ modifier của card này',command=self.remove).pack(side='left')
        ttk.Button(foot,text='Đóng',command=lambda:app.close_active_editor(self)).pack(side='right',padx=6)

    def error(self,e):self.app.error(e)

    def state(self):return tuple(v.get() for v in self.values.values())+(self.condition.get(),)
    def is_dirty(self):return self.state()!=self.saved_state

    def reload_values(self):
        values=current_values(self.app.project['cards'].get(str(self.card_id),{}),self.card_id,self.library,self.app.romdata)
        for key,var in self.values.items():var.set('' if values[key] is None else str(values[key]))
        self.condition.set(next(k for k,v in CONDITIONS.items() if v==values.get('element_condition')))
        self.saved_state=self.state()

    def commit(self,result):
        if int(self.app.id_var.get())!=self.card_id or self.app.loaded_card_id!=self.card_id:
            raise ValueError('Card trong cửa sổ chính đã đổi. Mở lại trình chỉnh cho card đó.')
        old=self.app.project;self.app.project=result
        if not self.app.stage_card():self.app.project=old;return False
        self.app.load_card();self.reload_values();self.app.tabs.select(self)
        self.app.info(f'Đã lưu hiệu ứng hỗ trợ ID{self.card_id}. Có thể tiếp tục sửa hoặc chọn card khác.');return True

    def apply(self):
        try:
            if not self.is_dirty():self.app.info('Không có thay đổi hiệu ứng hỗ trợ.');return True
            values={key:int(var.get()) if var.get().strip() else None for key,var in self.values.items()}
            if CONDITIONS[self.condition.get()] is not None:values['element_condition']=CONDITIONS[self.condition.get()]
            result,_=self.library.prepare_selected_modifier(values,project=self.app.project,variant='RJ' if verify_rom(self.app.romdata)=='CRRJ' else 'BA',card_id=self.card_id)
            return self.commit(result)
        except ValueError as e:self.error(e);return False

    def remove(self):
        try:
            result=deepcopy(self.app.project);result['cards'].get(str(self.card_id),{}).pop('selected_modifier',None)
            return self.commit(result)
        except ValueError as e:self.error(e);return False
