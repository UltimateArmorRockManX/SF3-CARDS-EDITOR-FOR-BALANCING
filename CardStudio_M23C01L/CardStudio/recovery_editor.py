"""A small structured form for all eight Recover scalar variants."""
from copy import deepcopy
import json
import tkinter as tk
from tkinter import ttk,messagebox
from embedded_editor import EmbeddedEditor
from editor_core import verify_rom
from native_utility_program import STATUS
from recovery_templates import RECOVERY_AMOUNTS


class RecoveryEditor(EmbeddedEditor):
    def __init__(self,app):
        if app.romdata is None or verify_rom(app.romdata) not in ('CRBJ','CRRJ'):raise ValueError('Open a supported BA or RJ ROM first.')
        self.app=app;self.card_id=int(app.id_var.get());self.library=app.component_library_pane.library
        if self.library is None:raise ValueError('Chưa nạp thư viện hiệu ứng.')
        self.library.prepare_recovery_template(126,project=app.project,variant='RJ' if verify_rom(app.romdata)=='CRRJ' else 'BA',card_id=self.card_id)
        entry=app.project['cards'].get(str(self.card_id),{});advanced=entry.get('advanced',{})
        amount=RECOVERY_AMOUNTS.get(entry.get('effect_donor',self.card_id),10);hold=2
        if advanced.get('status')==STATUS and len(advanced.get('operations',[]))==1 and advanced['operations'][0]['op']=='restore_health':
            amount=advanced['operations'][0]['amount'];hold=advanced['delay_ticks']
        super().__init__(app);self.title(f'Card ID{self.card_id} — Hồi HP');self.transient(app);self.geometry('620x360');self.minsize(600,340)
        outer=ttk.Frame(self.content,padding=18);outer.pack(fill='both',expand=True)
        ttk.Label(outer,text='Hồi HP cho người dùng card',font=('Arial',12,'bold')).pack(anchor='w')
        self.choices={f'Hồi {hp} HP · mẫu {card}':card for card,hp in RECOVERY_AMOUNTS.items()}
        self.template=tk.StringVar(value=next((label for label,card in self.choices.items() if RECOVERY_AMOUNTS[card]==amount),'Tùy chỉnh'))
        self.amount=tk.StringVar(value=str(amount));self.hold=tk.StringVar(value=str(hold))
        form=ttk.Frame(outer);form.pack(fill='x',pady=15)
        ttk.Label(form,text='Mẫu có sẵn').grid(row=0,column=0,sticky='w',pady=6)
        box=ttk.Combobox(form,textvariable=self.template,values=[*self.choices,'Tùy chỉnh'],state='readonly',width=29);box.grid(row=0,column=1,sticky='w',padx=12);box.bind('<<ComboboxSelected>>',self.choose)
        for row,label,var in [(1,'Lượng HP hồi (0–32767)',self.amount),(2,'Giữ động tác (0–255 nhịp action)',self.hold)]:
            ttk.Label(form,text=label).grid(row=row,column=0,sticky='w',pady=6);ttk.Entry(form,textvariable=var,width=12).grid(row=row,column=1,sticky='w',padx=12)
        ttk.Label(outer,text='HP được hồi ngay khi hiệu ứng khởi tạo, tối đa đến HP tối đa hiện tại. “Giữ động tác” điều chỉnh bộ đếm action sau khi dùng, không phải thời gian chờ trước khi hồi HP.\nLưu mẫu sẽ thay cấu hình hiệu ứng của card này bằng một thao tác hồi HP.',wraplength=575).pack(anchor='w',pady=5)
        foot=ttk.Frame(self.actions);foot.pack(side='bottom',fill='x',pady=(12,0))
        ttk.Button(foot,text='Lưu hiệu ứng vào project',command=self.apply).pack(side='right')
        ttk.Button(foot,text='Đóng',command=lambda:app.close_active_editor(self)).pack(side='right',padx=6)
        self.saved_state=self.state()

    def state(self):return (self.template.get(),self.amount.get(),self.hold.get())
    def is_dirty(self):return self.state()!=self.saved_state

    def choose(self,event=None):
        if self.template.get() in self.choices:self.amount.set(str(RECOVERY_AMOUNTS[self.choices[self.template.get()]]))

    def error(self,e):self.app.error(e)

    def apply(self):
        try:
            if int(self.app.id_var.get())!=self.card_id or self.app.loaded_card_id!=self.card_id:raise ValueError('Card trong cửa sổ chính đã đổi; mở lại trình chỉnh.')
            template=self.choices.get(self.template.get(),126)
            result,_=self.library.prepare_recovery_template(template,project=self.app.project,variant='RJ' if verify_rom(self.app.romdata)=='CRRJ' else 'BA',card_id=self.card_id,amount=int(self.amount.get()),action_hold_ticks=int(self.hold.get()))
            entry=result['cards'][str(self.card_id)];old_project=self.app.project
            old_text=self.app.advanced.get('1.0','end-1c');old_donor=self.app.donor_var.get()
            self.app.project=result;self.app.advanced.configure(state='normal');self.app.advanced.delete('1.0','end')
            self.app.advanced.insert('1.0',json.dumps(entry['advanced'],ensure_ascii=False,indent=2));self.app.donor_var.set(str(entry['effect_donor']))
            if not self.app.stage_card():
                self.app.project=old_project;self.app.advanced.delete('1.0','end');self.app.advanced.insert('1.0',old_text);self.app.donor_var.set(old_donor);return False
            self.saved_state=self.state();self.app.tabs.select(self)
            self.app.info(f'Đã lưu hồi {self.amount.get()} HP cho ID{self.card_id} vào project. Có thể tiếp tục sửa.');return True
        except ValueError as e:self.error(e);return False
