"""Notebook controls for non-contact support cards and native field panels."""
from copy import deepcopy
import json,tkinter as tk
from tkinter import ttk,messagebox
from embedded_editor import EmbeddedEditor
from editor_navigation import add_card_navigation
from native_utility_program import STATUS
from card_details import effective_metadata
SUPPORT_IDS={29,121,122,*range(126,151),203,205,250,253,254,255,256,257,267,268,269,270,271}
PANELS={'Thường':0,'Cỏ':2,'Băng':3,'Loại 4 (native)':4,'Holy · giảm nửa damage':6,
    'Độc':7,'ATK Boost · +10 cho card':9,'Tê liệt':10,
    'Bẫy · Spirit Fury':13,'Bẫy · Anti Sword':14,'Bẫy · Poison Apple':15,
    'Bẫy · Betrayal':16,'Bẫy · Giga Mine':17}
MODES=('Giữ hiệu ứng hiện tại','Cộng ATK cho card chọn trước','Tạo ô sân','Hồi HP','Lá chắn','Invisible','Tốc độ Custom','Thu hẹp sân đối thủ','Khôi phục kích thước sân','Buster Max','Warrior Blood','Warlock Boost','Divide Line · hàng trước mặt')
SHRINK_PATTERNS={'Một ô phía trước':'single_front','Hai hàng · ba cột':'double_rows'}
BARRIER_CHOICES={'Barrier':0,'Super Barrier':1,'Aura':2}
MODES+=('Tạo vật thể · Mega Crusher / Doppel Mirror',)
MODES+=('Mu Rejection · thời lượng duy trì',)
SUPPORT_IDS.add(124)
SUPPORT_IDS.add(200)
OBJECT_KINDS={'Mega Crusher':'mega_crusher','Doppel Mirror':'doppel_mirror'}
def uses_support_editor(app,card):
    entry=app.project['cards'].get(str(card),{});advanced=entry.get('advanced',{})
    if advanced.get('status')==STATUS:return True
    if advanced:return False
    return entry.get('effect_donor',card) in SUPPORT_IDS

class SupportEditor(EmbeddedEditor):
    def __init__(self,app):
        self.app=app;self.card_id=int(app.id_var.get());self.library=app.component_library_pane.library
        entry=app.project['cards'].get(str(self.card_id),{});donor=entry.get('effect_donor',self.card_id)
        _,_,power=effective_metadata(app.romdata,self.card_id,entry)
        mode=MODES[0];amount=power;kind=9;cells=[[1,4]];duration='';hold=2;strength=5;pattern='double_rows'
        warrior_values=dict(super_armor=True,buster_boost=True,hp_bug=True)
        line_columns=[0,1,2]
        object_values=dict(op='field_object',kind='mega_crusher',column_offset=0,forward_tiles=1)
        if donor==200:
            try:
                from native_mu_rejection import native_values
                defaults=native_values(app.romdata,donor);self.library.component('utility.mu_rejection')
            except (KeyError,ValueError):defaults=None
            if defaults is not None:mode=MODES[14];amount=defaults['duration_ticks']
        if donor in (124,205):
            try:
                from native_field_objects import native_values
                defaults=native_values(app.romdata,donor);self.library.component('utility.field_object')
            except (KeyError,ValueError):defaults=None
            if defaults is not None:mode=MODES[13];object_values=defaults
        if donor==121:
            try:
                from native_divide_line import native_values
                defaults=native_values(app.romdata,donor);self.library.component('utility.divide_line')
            except (KeyError,ValueError):defaults=None
            if defaults is not None:mode=MODES[12];line_columns=defaults['columns']
        if donor in (203,250,271):
            op_name={203:'buster_max',250:'warrior_blood',271:'warlock_boost'}[donor]
            try:
                from native_buff_effects import native_values
                defaults=native_values(app.romdata,donor)
                self.library.component('utility.'+op_name)
            except (KeyError,ValueError):defaults=None
            if defaults is not None:
                mode=MODES[{203:9,250:10,271:11}[donor]]
                if donor!=250:amount=defaults['duration_ticks']
        if donor==29:mode=MODES[7]
        if donor==150:
            mode=MODES[1];amount=entry.get('selected_modifier',{}).get('power_bonus',10)
        if donor in range(126,134):mode=MODES[3];amount={126:10,127:30,128:50,129:80,130:120,131:150,132:200,133:300}[donor]
        if donor in (134,135,136):
            variant=next(v for v in self.library.component('interaction.native.barrier_kinds')['contract']['variants'] if v['card_id']==donor)
            mode=MODES[4];kind=variant['kind'];strength=variant['native_strength']
        if donor==137:mode=MODES[5];amount=self.library.component('protection.native_invisible_card')['contract']['duration_request']
        if donor in (267,268,269):
            mode=MODES[6]
            lifecycle=self.library.component('interaction.native.gauge_lifecycle')['contract']
            amount=lifecycle['selector_steps'][str({267:4,268:1,269:0}[donor])]
        panel_rules=self.library.component('effect.native.utility_panel_producers')['contract']['variants']
        native=next((r for r in panel_rules if r['card_id']==donor and r['panel_kind'] in PANELS.values()),None)
        if native:
            mode=MODES[2];kind=native['panel_kind'];cells=native['cells'] or [[x,y] for y in range(5) for x in range(3)]
        advanced=entry.get('advanced',{})
        if advanced.get('status')==STATUS and len(advanced.get('operations',[]))==1:
            op=advanced['operations'][0];hold=advanced['delay_ticks']
            if op['op']=='panel':mode=MODES[2];kind=op['kind'];cells=op['cells'];duration=str(op.get('duration_ticks',''))
            elif op['op']=='restore_health':mode=MODES[3];amount=op['amount']
            elif op['op']=='barrier':mode=MODES[4];kind=op['kind'];strength=op.get('strength','')
            elif op['op']=='ordinary_invisible':mode=MODES[5];amount=op['duration_ticks']
            elif op['op']=='gauge_rate':mode=MODES[6];amount=op['step_per_update']
            elif op['op']=='shrink_field':mode=MODES[7];pattern=op['pattern']
            elif op['op']=='restore_field':mode=MODES[8]
            elif op['op'] in ('buster_max','warrior_blood','warlock_boost'):
                mode=MODES[{'buster_max':9,'warrior_blood':10,'warlock_boost':11}[op['op']]]
                if op['op']=='warrior_blood':warrior_values={k:op[k] for k in warrior_values}
                else:amount=op['duration_ticks']
            elif op['op']=='divide_line':mode=MODES[12];line_columns=op['columns']
            elif op['op']=='field_object':mode=MODES[13];object_values=op
            elif op['op']=='mu_rejection':mode=MODES[14];amount=op['duration_ticks']
        super().__init__(app);self.title('Hiệu ứng hỗ trợ')
        outer=ttk.Frame(self,padding=15);outer.pack(fill='both',expand=True)
        add_card_navigation(outer,app,self.card_id)
        ttk.Label(outer,text='Hiệu ứng hỗ trợ · không dùng các ô hit của đòn đánh',font=('Segoe UI',12,'bold')).pack(anchor='w')
        allowed_modes=(MODES[0],MODES[1]) if donor==150 else (MODES[0],) if donor in (149,254,255,256,257,270) else MODES
        self.mode=tk.StringVar(value=mode);box=ttk.Combobox(outer,textvariable=self.mode,values=allowed_modes,state='readonly',width=38);box.pack(anchor='w',pady=9);box.bind('<<ComboboxSelected>>',lambda _:self.show_mode())
        self.amount=tk.StringVar(value='' if amount is None else str(amount));self.panel=tk.StringVar(value=next((k for k,v in PANELS.items() if v==kind),'ATK Boost · +10 cho card'))
        self.pattern=tk.StringVar(value=next(k for k,v in SHRINK_PATTERNS.items() if v==pattern))
        self.field=ttk.Frame(outer)
        ttk.Label(self.field,text='Phạm vi thu hẹp').pack(side='left')
        ttk.Combobox(self.field,textvariable=self.pattern,values=list(SHRINK_PATTERNS),state='readonly',width=28).pack(side='left',padx=8)
        self.duration=tk.StringVar(value=duration);self.hold=tk.StringVar(value=str(hold));self.strength=tk.StringVar(value=str(strength));self.barrier_kind=tk.StringVar(value=str(kind if mode==MODES[4] else 1))
        self.scalar=ttk.Frame(outer);self.amount_label=ttk.Label(self.scalar,text='Giá trị');self.amount_label.pack(side='left');ttk.Entry(self.scalar,textvariable=self.amount,width=12).pack(side='left',padx=8)
        self.warrior_frame=ttk.LabelFrame(outer,text='Thành phần được cấp khi dùng card',padding=10)
        self.warrior={k:tk.BooleanVar(value=v) for k,v in warrior_values.items()}
        for key,label in [('super_armor','Super Armor · chống khựng'),('buster_boost','Tăng Buster theo Warrior Blood gốc'),('hp_bug','HP Bug · giữ mức hao HP native')]:
            ttk.Checkbutton(self.warrior_frame,text=label,variable=self.warrior[key]).pack(anchor='w')
        self.line_frame=ttk.LabelFrame(outer,text='Cột tạo ô trên hàng ngay phía trước nhân vật',padding=10)
        self.line_columns={col:tk.BooleanVar(value=col in line_columns) for col in range(3)}
        for col,var in self.line_columns.items():ttk.Checkbutton(self.line_frame,text=f'Cột {col+1}',variable=var).pack(side='left',padx=10)
        self.object_frame=ttk.LabelFrame(outer,text='Vật thể và vị trí tương đối khi dùng card',padding=10)
        self.object_kind=tk.StringVar(value=next(k for k,v in OBJECT_KINDS.items() if v==object_values['kind']))
        self.object_column=tk.StringVar(value=str(object_values['column_offset']))
        self.object_forward=tk.StringVar(value=str(object_values['forward_tiles']))
        choice=ttk.Combobox(self.object_frame,textvariable=self.object_kind,values=list(OBJECT_KINDS),state='readonly',width=22)
        choice.grid(row=0,column=0,columnspan=2,sticky='w');choice.bind('<<ComboboxSelected>>',lambda _:self.show_mode())
        for row,label,var,low,high in [(1,'Lệch cột (− = trái, + = phải)',self.object_column,-2,2),(2,'Số ô phía trước (− = phía sau)',self.object_forward,-4,4)]:
            ttk.Label(self.object_frame,text=label).grid(row=row,column=0,sticky='w',pady=5)
            ttk.Spinbox(self.object_frame,textvariable=var,from_=low,to=high,width=7).grid(row=row,column=1,padx=10)
        self.panel_frame=ttk.LabelFrame(outer,text='Ô sân được tạo khi dùng card',padding=10)
        panel_box=ttk.Combobox(self.panel_frame,textvariable=self.panel,values=list(PANELS),state='readonly',width=34);panel_box.pack(anchor='w');panel_box.bind('<<ComboboxSelected>>',lambda _:self.show_mode())
        self.cells={};grid=ttk.Frame(self.panel_frame);grid.pack(anchor='w',pady=10)
        for y in range(5):
            for x in range(3):
                var=tk.BooleanVar(value=[x,y] in cells);self.cells[x,y]=var
                ttk.Checkbutton(grid,text=f'Cột {x+1}, hàng {y+1}',variable=var).grid(row=y,column=x,sticky='w',padx=10,pady=4)
        toolbar=ttk.Frame(self.panel_frame);toolbar.pack(anchor='w')
        ttk.Button(toolbar,text='9 ô · 3 hàng xa',command=self.select_far_rows).pack(side='left',padx=(0,5))
        ttk.Button(toolbar,text='Tất cả ô',command=lambda:self.select_cells(True)).pack(side='left');ttk.Button(toolbar,text='Bỏ chọn ô',command=lambda:self.select_cells(False)).pack(side='left',padx=5)
        ttk.Label(toolbar,text='Thời lượng ATK Boost (trống = game)').pack(side='left',padx=(12,3));self.duration_entry=ttk.Entry(toolbar,textvariable=self.duration,width=9);self.duration_entry.pack(side='left')
        self.barrier=ttk.Frame(outer)
        ttk.Label(self.barrier,text='Loại bảo vệ').pack(side='left')
        self.barrier_choice=tk.StringVar(value=next(k for k,v in BARRIER_CHOICES.items() if str(v)==self.barrier_kind.get()))
        choice=ttk.Combobox(self.barrier,textvariable=self.barrier_choice,values=list(BARRIER_CHOICES),state='readonly',width=18);choice.pack(side='left',padx=8);choice.bind('<<ComboboxSelected>>',self.choose_barrier)
        self.strength_label=ttk.Label(self.barrier);self.strength_label.pack(side='left');ttk.Entry(self.barrier,textvariable=self.strength,width=9).pack(side='left',padx=8)
        self.note=tk.StringVar();self.note_label=ttk.Label(outer,textvariable=self.note,wraplength=940);self.note_label.pack(anchor='w',pady=10)
        ttk.Label(outer,text='Các giá trị đang xem chưa làm thay đổi ROM. Ô sân vẫn chịu điều kiện đặt, kháng và chuyển cảnh của game.',wraplength=940).pack(anchor='w')
        foot=ttk.Frame(outer);foot.pack(side='bottom',fill='x',pady=10)
        ttk.Button(foot,text='Lưu hiệu ứng hỗ trợ vào project',command=self.apply).pack(side='right');ttk.Button(foot,text='Đóng',command=self.destroy).pack(side='right',padx=6)
        self.show_mode();self.saved_state=self.state();self.saved_object_state=self.object_state()

    def error(self,e):self.app.error(e)
    def select_far_rows(self):
        for (x,y),var in self.cells.items():var.set(y<3)
    def state(self):return (self.mode.get(),self.amount.get(),self.panel.get(),self.duration.get(),self.hold.get(),self.strength.get(),self.barrier_kind.get(),tuple(k for k,v in self.cells.items() if v.get()),self.pattern.get(),tuple(v.get() for v in self.warrior.values()),tuple(v.get() for v in self.line_columns.values()))
    def object_state(self):return (self.object_kind.get(),self.object_column.get(),self.object_forward.get())
    def is_dirty(self):return self.state()!=self.saved_state or self.object_state()!=self.saved_object_state
    def select_cells(self,value):
        for var in self.cells.values():var.set(value)
    def choose_barrier(self,event=None):
        defaults={0:1,1:5,2:100};old=int(self.barrier_kind.get());new=BARRIER_CHOICES[self.barrier_choice.get()]
        if self.strength.get()==str(defaults[old]):self.strength.set(str(defaults[new]))
        self.barrier_kind.set(str(new));self.show_mode()
    def show_mode(self):
        for frame in (self.scalar,self.panel_frame,self.barrier,self.field,self.warrior_frame,self.line_frame,self.object_frame):frame.pack_forget()
        mode=self.mode.get()
        if mode in (MODES[1],MODES[3],MODES[5],MODES[6]):
            self.amount_label.configure(text={MODES[1]:'Cộng damage',MODES[3]:'Lượng HP hồi',MODES[5]:'Thời lượng bảo vệ (nhịp trạng thái)',MODES[6]:'Bước thanh Custom'}[mode]);self.scalar.pack(anchor='w',pady=5,before=self.note_label)
        if mode==MODES[2]:
            self.panel_frame.pack(fill='x',pady=5,before=self.note_label);self.duration_entry.configure(state='normal' if PANELS[self.panel.get()]==9 else 'disabled')
        if mode==MODES[4]:
            self.barrier.pack(anchor='w',pady=5,before=self.note_label)
            self.strength_label.configure(text='Ngưỡng damage (1–255)' if self.barrier_kind.get()=='2' else 'Số hit được chắn (1–255)')
        if mode==MODES[7]:self.field.pack(anchor='w',pady=5,before=self.note_label)
        if mode in (MODES[9],MODES[11]):
            self.amount_label.configure(text='Thời lượng (nhịp cập nhật buff)');self.scalar.pack(anchor='w',pady=5,before=self.note_label)
        if mode==MODES[10]:self.warrior_frame.pack(anchor='w',pady=5,before=self.note_label)
        if mode==MODES[12]:self.line_frame.pack(anchor='w',pady=5,before=self.note_label)
        if mode==MODES[13]:self.object_frame.pack(anchor='w',pady=5,before=self.note_label)
        if mode==MODES[14]:
            self.amount_label.configure(text='Thời lượng duy trì (lần cập nhật native)');self.scalar.pack(anchor='w',pady=5,before=self.note_label)
        self.note.set('ATK +10 sửa card đã chọn trước khi tung đòn; không tạo ô sân. Mức cộng là 0–1000 và giữ điều kiện hợp lệ của card trước. Giá trị này khác damage cơ sở của card hỗ trợ.' if mode==MODES[1] else
            'ATK Boost là ô sân: đã kiểm chứng native +10 cho card khi đứng trên ô. Holy giảm nửa damage nhận. Chọn các ô bằng tick; chỉ ATK Boost hiện có backend chỉnh thời lượng riêng. Buster Plus đang được đối chiếu consumer native, chưa gán nhầm sang một loại ô.' if mode==MODES[2] else
            'Barrier và Super Barrier đếm số hit có damage dương được chắn; Aura dùng ngưỡng damage, không phải HP còn lại của lá chắn. Gỡ lá chắn, xuyên bảo vệ và tương tác trạng thái vẫn do game xử lý. Trống: dùng giá trị native.' if mode==MODES[4] else
            'Thu hẹp phần sân đối thủ theo phạm vi đã chọn. Game tự giới hạn số ô thực sự bị thu để giữ vị trí hợp lệ cho nhân vật. Yêu cầu mới được bỏ qua khi sân đang biến đổi. Chỉ xem hoặc lưu form chưa đổi sẽ giữ hiệu ứng card gốc.' if mode==MODES[7] else
            'Yêu cầu game mở lại sân theo kích thước gốc. Nhân vật, vật thể và ô sân vẫn được game xử lý; bỏ qua yêu cầu khi sân đang biến đổi.' if mode==MODES[8] else
            'Thanh Custom đầy ở mức 16384. Giá trị là lượng tăng mỗi lần game cập nhật thanh; 0 giữ nguyên tiến độ. Đồng hồ này không phải nhịp trạng thái của hit.' if mode==MODES[6] else
            'Lưu một thay đổi ở form này thay cấu hình hiệu ứng của card bằng loại hỗ trợ đã chọn. Giữ nguyên form sẽ giữ nguyên hiệu ứng hiện tại.')
        if mode==MODES[2] and PANELS[self.panel.get()] in range(13,18):
            self.note.set('Chỉnh loại bẫy và các ô đặt bẫy. Vị trí và loại ô đã được kiểm chứng; phản đòn, damage, trạng thái và điều kiện PvP vẫn theo cơ chế native và chưa được xác nhận đầy đủ. Lưu thay đổi sẽ dùng cấu hình đặt ô đã chọn; chỉ xem hoặc lưu form chưa đổi giữ nguyên card gốc.')
        if mode in (MODES[9],MODES[11]):
            maximum=32767 if mode==MODES[9] else 65535
            text=f'Thời lượng 0–{maximum}; 0 tắt buff này. Mỗi nhịp là một lần game cập nhật trạng thái tương ứng, có thể tạm ngừng khi trận đấu bị dừng; không quy đổi cố định sang giây. '
            if mode==MODES[11]:text+='Đã kiểm chứng với Sword khi lock-on: game cấp bảo vệ riêng cho người dùng và cho hit xuyên nhấp nháy đang có. Chọn Tắt xuyên nhấp nháy ở từng hit chỉ gỡ phần xuyên của hit, không gỡ bảo vệ người dùng. '
            self.note.set(text+'Lưu thay đổi dùng hành động hỗ trợ; chỉ xem giữ hoạt ảnh và hiệu ứng card gốc.')
        if mode==MODES[10]:
            self.note.set('Chỉ cấp các thành phần đã tick; bỏ tick không gỡ một khả năng có sẵn từ nguồn khác. HP Bug dùng mức native của Warrior Blood; chưa chỉnh riêng mức hao HP. Lưu thay đổi dùng hành động hỗ trợ; chỉ xem giữ card gốc.')
        if mode==MODES[12]:
            self.note.set('Hàng đặt ô được tính theo vị trí và hướng nhìn của nhân vật khi dùng card. Game vẫn kiểm tra điều kiện và tính hợp lệ của từng ô. Bỏ chọn cả ba cột để không tạo ô. Lưu thay đổi dùng hành động hỗ trợ; chỉ xem hoặc lưu form chưa đổi giữ card gốc.')
        if mode==MODES[13]:
            from native_field_objects import KINDS
            v=KINDS[OBJECT_KINDS[self.object_kind.get()]]
            self.note.set(f"Vật thể native: {v['hp']} HP, thời lượng {v['duration_ticks']} lần cập nhật native. Hai giá trị này hiện chỉ đọc. Vị trí tính từ người dùng khi tung card; game kiểm tra ô đặt. Ngoài sân: bỏ qua. Lưu thay đổi dùng hành động hỗ trợ, giữ cơ chế vật thể; chưa tái tạo camera/hoạt ảnh tung card gốc và chưa xác nhận mọi tình huống phản đòn. Chỉ xem hoặc lưu form chưa đổi giữ nguyên card.")
            if OBJECT_KINDS[self.object_kind.get()]=='doppel_mirror':
                try:
                    self.library.component('interaction.doppel_mirror.native_dot')
                    from native_field_objects import mirror_conditions
                    mirror_conditions(self.app.romdata)
                except (KeyError,ValueError):pass
                else:self.note.set(self.note.get()+' Gương làm hao HP của đối thủ cùng cột phía trước; phía sau hoặc lệch cột không bị hao HP trong các ca đã kiểm chứng. Gương có thể bị phá khi trúng đòn. Damage hao HP hiện giữ theo native, chưa có ô chỉnh riêng.')
        if mode==MODES[14]:
            self.note.set('Mu Rejection cấp lá chắn chặn 1 hit, cấp lại theo chu kỳ 2 bước di chuyển; bước vẫn được đếm khi lá chắn còn. Break phá lá chắn và kết thúc hiệu lực sớm trong tình huống đã kiểm chứng. Số hit và chu kỳ bước hiện giữ theo game gốc. Thời lượng duy trì gốc là 900 lần cập nhật native, cho phép 0–65535; không quy đổi cố định sang giây. Bộ đếm hết hoặc đặt 0 không nhất thiết gỡ ngay lá chắn đã cấp và không xóa bảo vệ khác. Chưa xác nhận đầy đủ mọi tương tác/PvP. Lưu thay đổi dùng hành động hỗ trợ; chỉ xem hoặc lưu form chưa đổi giữ nguyên card gốc.')

    def apply(self):
        try:
            if not self.is_dirty():self.app.info('Không có thay đổi hiệu ứng hỗ trợ.');return True
            if self.app.loaded_card_id!=self.card_id or int(self.app.id_var.get())!=self.card_id:raise ValueError('Chọn lại đúng card trước khi lưu hiệu ứng hỗ trợ')
            mode=self.mode.get();result=deepcopy(self.app.project)
            if mode==MODES[0]:self.saved_state=self.state();self.saved_object_state=self.object_state();return True
            if mode==MODES[1]:
                entry=result['cards'].setdefault(str(self.card_id),{});donor=entry.get('effect_donor',self.card_id)
                if donor!=150:raise ValueError('Chọn card ATK +10 để sửa mức cộng có cùng điều kiện native. Với card khác, dùng Sửa card đã chọn trước.')
                prior=entry.get('selected_modifier',{})
                values=dict(power_bonus=int(self.amount.get()),paralysis_ticks=prior.get('paralysis_ticks'),gravity_ticks=prior.get('gravity_ticks'))
                if 'element_condition' in prior:values['element_condition']=prior['element_condition']
                result,_=self.library.prepare_selected_modifier(values,project=result,card_id=self.card_id)
            else:
                if mode==MODES[2]:
                    op=dict(op='panel',kind=PANELS[self.panel.get()],cells=[list(k) for k,v in self.cells.items() if v.get()])
                    if op['kind']==9 and self.duration.get().strip():op['duration_ticks']=int(self.duration.get())
                elif mode==MODES[3]:op=dict(op='restore_health',amount=int(self.amount.get()))
                elif mode==MODES[4]:
                    op=dict(op='barrier',kind=int(self.barrier_kind.get()))
                    if self.strength.get().strip():op['strength']=int(self.strength.get())
                elif mode==MODES[5]:op=dict(op='ordinary_invisible',duration_ticks=int(self.amount.get()))
                elif mode==MODES[7]:op=dict(op='shrink_field',pattern=SHRINK_PATTERNS[self.pattern.get()])
                elif mode==MODES[8]:op=dict(op='restore_field')
                elif mode in (MODES[9],MODES[11]):op=dict(op='buster_max' if mode==MODES[9] else 'warlock_boost',duration_ticks=int(self.amount.get()))
                elif mode==MODES[10]:op=dict(op='warrior_blood',**{k:v.get() for k,v in self.warrior.items()})
                elif mode==MODES[12]:op=dict(op='divide_line',columns=[c for c,v in self.line_columns.items() if v.get()])
                elif mode==MODES[13]:op=dict(op='field_object',kind=OBJECT_KINDS[self.object_kind.get()],column_offset=int(self.object_column.get()),forward_tiles=int(self.object_forward.get()))
                elif mode==MODES[14]:op=dict(op='mu_rejection',duration_ticks=int(self.amount.get()))
                else:op=dict(op='gauge_rate',step_per_update=int(self.amount.get()))
                result,_=self.library.prepare_utility_program([op],project=result,card_id=self.card_id,delay_ticks=int(self.hold.get()))
            result['cards'][str(self.card_id)].update(self.app.card_type_changes(self.card_id,self.app.project['cards'].get(str(self.card_id),{}),result['cards'][str(self.card_id)]))
            from editor_core import validate_project
            validate_project(result);self.app.validate_source_library(result);self.app.project=result
            self.app.load_card();self.app.damage_editor.refresh();self.saved_state=self.state();self.saved_object_state=self.object_state();self.app.tabs.select(self)
            self.app.info(f'Đã lưu hiệu ứng hỗ trợ ID{self.card_id}. Có thể tiếp tục sửa hoặc chọn card khác.');return True
        except (ValueError,KeyError) as e:self.error(e);return False
