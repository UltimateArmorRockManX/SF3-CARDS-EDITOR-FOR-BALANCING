"""Embedded per-hit terrain controls, with inherited and mixed-value editing."""
from copy import deepcopy
import tkinter as tk
from tkinter import ttk
from native_terrain_source import FULL,validate

KINDS={'Theo loại gốc':None,'Không đổi ô':0,'Cỏ':2,'Băng':3,'Độc':7}


class TerrainForm(ttk.LabelFrame):
    def __init__(self,parent):
        super().__init__(parent,text='Đổi ô sân tại điểm va chạm',padding=6)
        self.enabled=False;self.original=None;self.inherit=tk.BooleanVar(value=True)
        ttk.Checkbutton(self,text='Dùng nguyên cơ chế và ô của game',variable=self.inherit,command=self.update_state).grid(row=0,column=0,columnspan=3,sticky='w')
        self.kind=tk.StringVar(value=next(iter(KINDS)))
        self.choice=ttk.Combobox(self,textvariable=self.kind,values=list(KINDS),state='readonly',width=20)
        self.choice.grid(row=1,column=0,sticky='nw',pady=5)
        grid=ttk.Frame(self);grid.grid(row=1,column=1,padx=12)
        self.cells={};self.checks=[]
        for x,y in map(tuple,FULL):
            var=tk.BooleanVar(value=True);self.cells[x,y]=var
            box=ttk.Checkbutton(grid,text='Trúng' if (x,y)==(0,0) else '',variable=var)
            box.grid(row=y+1,column=x+1,sticky='w');self.checks.append(box)
        presets=ttk.Frame(self);presets.grid(row=1,column=2,sticky='nw');self.buttons=[]
        for i,(text,cells) in enumerate([('Chỉ ô trúng',[[0,0]]),('Cả 9 ô',FULL),('Dấu cộng',[p for p in FULL if 0 in p]),('8 ô quanh',[p for p in FULL if p!=[0,0]])]):
            b=ttk.Button(presets,text=text,width=12,command=lambda cells=cells:self.select_cells(cells));b.grid(row=i//2,column=i%2,padx=2,pady=2);self.buttons.append(b)
        self.hint=tk.StringVar();ttk.Label(self,textvariable=self.hint,wraplength=580).grid(row=2,column=0,columnspan=3,sticky='w')

    def state_value(self):
        return self.inherit.get(),self.kind.get(),tuple(p for p,v in self.cells.items() if v.get())

    def load(self,value,known):
        self.enabled=isinstance(known,dict)
        self.original=deepcopy(value)
        self.explicit_required=bool(known and known.get('explicit_kind_required'))
        if not self.enabled:
            self.grid_remove();self.snapshot=self.state_value();return
        self.grid()
        self.inherit.set(value is None)
        active=value if value is not None else known
        self.choice.configure(values=[k for k,v in KINDS.items() if not self.explicit_required or v is not None])
        label=next((k for k,v in KINDS.items() if v==active['kind']),next(iter(KINDS)))
        self.kind.set('Chọn loại ô' if self.explicit_required and active['kind'] is None else label)
        chosen={tuple(p) for p in active['cells']}
        for p,var in self.cells.items():var.set(p in chosen)
        area=('Các ô được tick tạo quanh ô gốc của đòn; với đòn đánh rộng, ô gốc có thể ở giữa vùng đánh.' if known.get('shared_creation') else
            'Các ô được tick chỉ lọc trong vùng đổi ô gốc.')
        self.hint.set(known['description']+'\n'+area+' Ô ngoài sân và ô được bảo vệ vẫn theo game. Không đổi phạm vi gây damage. Chỉ xem giữ nguyên game.')
        self.snapshot=self.state_value();self.update_state()

    def update_state(self):
        disabled=self.inherit.get()
        self.choice.configure(state='disabled' if disabled else 'readonly')
        for box in [*self.checks,*self.buttons]:box.configure(state='disabled' if disabled else 'normal')

    def select_cells(self,cells):
        chosen={tuple(p) for p in cells}
        for p,var in self.cells.items():var.set(p in chosen)

    def changed(self):return self.enabled and self.state_value()!=self.snapshot

    def value(self):
        if not self.changed():return deepcopy(self.original)
        if self.inherit.get():return None
        if self.kind.get() not in KINDS:raise ValueError('Chọn một loại ô hoặc bật lại dùng nguyên game.')
        return validate(dict(kind=KINDS[self.kind.get()],cells=[list(p) for p,var in self.cells.items() if var.get()]))

    def load_many(self,values,known):
        self.load(values[0],known[0])
        if not self.enabled:return
        active=[v if v is not None else k for v,k in zip(values,known)]
        if any(v['kind']!=active[0]['kind'] for v in active):self.kind.set('Khác nhau')
        if any({tuple(p) for p in v['cells']}!={tuple(p) for p in active[0]['cells']} for v in active):self.select_cells([])
        self.inherit.set(all(v is None for v in values));self.update_state()
        self.hint.set(self.hint.get()+'\nChọn nhiều hit: ô khác nhau để trống. Sửa loại ô giữ vùng riêng của từng hit; sửa vùng giữ loại ô riêng.')
        self.bulk_snapshot=self.state_value()

    def bulk_changes(self):
        now=self.state_value();before=self.bulk_snapshot
        if now==before:return {}
        if now[0]:return None
        delta={}
        if now[1]!=before[1] or now[0]!=before[0]:
            if now[1] not in KINDS:raise ValueError('Chọn loại ô để áp dụng cho các hit đã chọn.')
            delta['kind']=KINDS[now[1]]
        if now[2]!=before[2] or now[0]!=before[0]:delta['cells']=[list(p) for p in now[2]]
        return delta


def merge_terrain(value,known,delta):
    if delta is None:return None
    if not delta:return deepcopy(value)
    base=deepcopy(value if value is not None else {k:known[k] for k in ('kind','cells')})
    base.update(deepcopy(delta))
    if known.get('explicit_kind_required') and base['kind'] is None:raise ValueError('Chọn loại ô trước khi thay vùng tạo ô của hit này.')
    return validate(base)
