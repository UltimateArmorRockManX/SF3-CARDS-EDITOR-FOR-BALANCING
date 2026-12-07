"""Notebook controls for non-contact support cards and native field panels."""
from copy import deepcopy
import json,tkinter as tk
from tkinter import ttk,messagebox
from embedded_editor import EmbeddedEditor
from editor_navigation import add_card_navigation
from native_utility_program import STATUS
from card_details import effective_metadata
# Whistle138 uses a zero-power contact source; its pull belongs in the hit editor.
SUPPORT_IDS={29,121,122,*range(126,138),*range(139,151),203,205,250,253,254,255,256,257,267,268,269,270,271}
PANELS={'Thường':0,'Cỏ':2,'Băng':3,'Loại 4 (native)':4,'Holy · giảm nửa damage':6,
    'Độc':7,'ATK Boost · +10 cho card':9,'Tê liệt':10,
    'Bẫy · Spirit Fury':13,'Bẫy · Anti Sword':14,'Bẫy · Poison Apple':15,
    'Bẫy · Betrayal':16,'Bẫy · Giga Mine':17}
MODES=('Giữ hiệu ứng hiện tại','Cộng ATK cho card chọn trước','Tạo ô sân','Hồi HP','Lá chắn','Invisible','Tốc độ Custom','Thu hẹp sân đối thủ','Khôi phục kích thước sân','Buster Max','Warrior Blood','Warlock Boost','Divide Line · hàng trước mặt')
SHRINK_PATTERNS={'Một cột · tối đa hai hàng':'single_front','Tối đa ba cột × hai hàng':'double_rows'}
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
    if app.romdata is not None:
        from native_utility_program import current_values
        if current_values(app.romdata,card,entry) is not None:return True
    # Native traps retain their placement, but their counterattacks now have
    # source rows. Prefer that registered hit editor from the Effects button;
    # the explicit Support button still opens placement controls.
    from native_trap_source import DONORS as TRAP_DONORS
    donor=entry.get('effect_donor',card)
    if card==donor and donor in TRAP_DONORS:
        library=app.component_library_pane.library
        try:library.prepare_source_program([{} for _ in range(TRAP_DONORS[donor][2])],card_id=card,donor_id=donor)
        except (ValueError,AttributeError):pass
        else:return False
    return entry.get('effect_donor',card) in SUPPORT_IDS

class SupportEditor(EmbeddedEditor):
    def __init__(self,app):
        self.app=app;self.card_id=int(app.id_var.get());self.library=app.component_library_pane.library
        entry=app.project['cards'].get(str(self.card_id),{});donor=entry.get('effect_donor',self.card_id)
        from native_selected_modifier import current_values as selected_values
        stored_selected=selected_values(app.romdata,self.card_id,entry)
        if stored_selected is not None:entry={**entry,'selected_modifier':stored_selected}
        self.loaded_selected_modifier=deepcopy(entry.get('selected_modifier',{}))
        if not entry.get('advanced'):
            from native_utility_program import current_values
            stored=current_values(app.romdata,self.card_id,entry)
            if stored is not None:entry={**entry,**stored};donor=entry['effect_donor']
        self.loaded_advanced=deepcopy(entry.get('advanced',{}));self.owner_scope=self.loaded_advanced.get('owner_scope')
        try:self.native_mu=donor==200 and self.library.component('utility.mu_rejection')['contract'].get('native_action_duration_backend') is True
        except (KeyError,AttributeError):self.native_mu=False
        stored_native_field=donor in (124,205) and self.loaded_advanced.get('status')==STATUS
        try:field_backend=self.library.component('action.field_object.native_parameters')['contract'].get('original_action_preserved') is True
        except KeyError:field_backend=False
        self.native_field=donor in (124,205) and (field_backend or stored_native_field)
        _,_,power=effective_metadata(app.romdata,self.card_id,entry)
        mode=MODES[0];amount=power;kind=9;cells=[[1,4]];duration='';hold=2;strength=5;pattern='double_rows'
        warrior_values=dict(super_armor=True,buster_boost=True,hp_bug=True)
        line_columns=[0,1,2]
        object_values=dict(op='field_object',kind='mega_crusher',column_offset=0,forward_tiles=1)
        if donor==200:
            try:
                from native_mu_rejection import current_values
                defaults=current_values(app.romdata,self.card_id,entry);self.library.component('utility.mu_rejection')
            except (KeyError,ValueError):defaults=None
            if defaults is not None:mode=MODES[14];amount=defaults['duration_ticks'];hold=0 if self.native_mu else hold
        if donor in (124,205):
            try:
                from native_field_objects import current_values
                defaults=current_values(app.romdata,self.card_id,entry);self.library.component('utility.field_object')
            except (KeyError,ValueError):defaults=None
            if defaults is not None:mode=MODES[13];object_values=defaults
        if donor==121:
            try:
                from native_divide_line import native_values
                defaults=native_values(app.romdata,donor);self.library.component('utility.divide_line')
            except (KeyError,ValueError):defaults=None
            if defaults is not None:mode=MODES[12];line_columns=defaults['columns']
        if donor in (203,250,271):
            try:
                from native_buff_effects import current_values
                current=current_values(app.romdata,self.card_id,entry);defaults=current['operation']
                self.library.component('utility.'+defaults['op'])
            except (KeyError,ValueError):defaults=None
            if defaults is not None:
                mode=MODES[{'buster_max':9,'warrior_blood':10,'warlock_boost':11}[defaults['op']]];hold=current['delay_ticks']
                if defaults['op']=='warrior_blood':warrior_values={key:defaults[key] for key in warrior_values}
                else:amount=defaults['duration_ticks']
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
        if self.native_field and mode==MODES[13]:hold=0
        outer=ttk.Frame(self.content,padding=15);outer.pack(fill='both',expand=True)
        add_card_navigation(outer,app,self.card_id)
        ttk.Label(outer,text='Hiệu ứng hỗ trợ · không dùng các ô hit của đòn đánh',font=('Segoe UI',12,'bold')).pack(anchor='w')
        allowed_modes=(MODES[0],MODES[1]) if donor==150 else (MODES[0],) if donor in (149,254,255,256,257,270) else MODES
        self.mode=tk.StringVar(value=mode);box=ttk.Combobox(outer,textvariable=self.mode,values=allowed_modes,state='readonly',width=38);box.pack(anchor='w',pady=9);box.bind('<<ComboboxSelected>>',lambda _:self.show_mode())
        self.upgrade_backend=ttk.Button(outer,text='Update support backend',command=lambda:self.apply(upgrade_backend=True))
        if self.can_upgrade_backend():self.upgrade_backend.pack(anchor='w',pady=(0,8))
        self.amount=tk.StringVar(value='' if amount is None else str(amount));self.panel=tk.StringVar(value=next((k for k,v in PANELS.items() if v==kind),'ATK Boost · +10 cho card'))
        self.pattern=tk.StringVar(value=next(k for k,v in SHRINK_PATTERNS.items() if v==pattern))
        from ui_layout import ScrollFrame
        self.sections=ttk.Notebook(outer);self.sections.pack(fill='both',expand=True,pady=6)
        settings_view=ScrollFrame(self.sections,padding=6);details_view=ScrollFrame(self.sections,padding=8)
        self.sections.add(settings_view,text='Settings');self.sections.add(details_view,text='Details')
        settings=settings_view.body;details=details_view.body
        self.field=ttk.Frame(settings)
        ttk.Label(self.field,text='Phạm vi thu hẹp').pack(side='left')
        ttk.Combobox(self.field,textvariable=self.pattern,values=list(SHRINK_PATTERNS),state='readonly',width=34).pack(side='left',padx=8)
        self.duration=tk.StringVar(value=duration);self.hold=tk.StringVar(value=str(hold));self.strength=tk.StringVar(value=str(strength));self.barrier_kind=tk.StringVar(value=str(kind if mode==MODES[4] else 1))
        self.scalar=ttk.Frame(settings);self.amount_label=ttk.Label(self.scalar,text='Giá trị');self.amount_label.pack(side='left');ttk.Entry(self.scalar,textvariable=self.amount,width=12).pack(side='left',padx=8)
        self.warrior_frame=ttk.LabelFrame(settings,text='Thành phần được cấp khi dùng card',padding=10)
        self.warrior={k:tk.BooleanVar(value=v) for k,v in warrior_values.items()}
        for key,label in [('super_armor','Super Armor · chống khựng'),('buster_boost','Tăng Buster theo Warrior Blood gốc'),('hp_bug','HP Bug · giữ mức hao HP native')]:
            ttk.Checkbutton(self.warrior_frame,text=label,variable=self.warrior[key]).pack(anchor='w')
        self.line_frame=ttk.LabelFrame(settings,text='Cột tạo ô trên hàng ngay phía trước nhân vật',padding=10)
        self.line_columns={col:tk.BooleanVar(value=col in line_columns) for col in range(3)}
        for col,var in self.line_columns.items():ttk.Checkbutton(self.line_frame,text=f'Cột {col+1}',variable=var).pack(side='left',padx=10)
        self.object_frame=ttk.LabelFrame(settings,text='Vật thể và vị trí tương đối khi dùng card',padding=10)
        self.object_kind=tk.StringVar(value=next(k for k,v in OBJECT_KINDS.items() if v==object_values['kind']))
        self.object_column=tk.StringVar(value=str(object_values['column_offset']))
        self.object_forward=tk.StringVar(value=str(object_values['forward_tiles']))
        from native_field_objects import KINDS
        self.object_original=deepcopy(object_values)
        self.object_display_kind=object_values['kind']
        self.object_hp=tk.StringVar(value=str(object_values.get('hp',KINDS[object_values['kind']]['hp'])))
        self.object_lifetime=tk.StringVar(value=str(object_values.get('duration_ticks',KINDS[object_values['kind']]['duration_ticks'])))
        self.object_dot_damage=tk.StringVar(value=str(object_values.get('dot_damage',1)))
        try:self.mirror_damage_enabled=self.library.component('effect.native_mirror.dot_damage')['contract']['damage_editable'] is True
        except (KeyError,ValueError):self.mirror_damage_enabled=False
        choice=ttk.Combobox(self.object_frame,textvariable=self.object_kind,values=list(OBJECT_KINDS),state='readonly',width=22)
        choice.grid(row=0,column=0,columnspan=2,sticky='w');choice.bind('<<ComboboxSelected>>',lambda _:self.show_mode())
        for row,label,var,low,high in [(1,'Lệch cột (− = trái, + = phải)',self.object_column,-2,2),(2,'Số ô phía trước (− = phía sau)',self.object_forward,-4,4)]:
            ttk.Label(self.object_frame,text=label).grid(row=row,column=0,sticky='w',pady=5)
            ttk.Spinbox(self.object_frame,textvariable=var,from_=low,to=high,width=7).grid(row=row,column=1,padx=10)
        for row,label,var,high in [(3,'HP vật thể (1–32767)',self.object_hp,32767),(4,'Thời lượng vật thể (1–65535 nhịp native)',self.object_lifetime,65535)]:
            ttk.Label(self.object_frame,text=label).grid(row=row,column=0,sticky='w',pady=5)
            ttk.Spinbox(self.object_frame,textvariable=var,from_=1,to=high,width=9).grid(row=row,column=1,padx=10)
        if self.mirror_damage_enabled:
            ttk.Label(self.object_frame,text='Mirror HP drained per event (0–32767)').grid(row=5,column=0,sticky='w',pady=5)
            self.object_dot_entry=ttk.Spinbox(self.object_frame,textvariable=self.object_dot_damage,from_=0,to=32767,width=9)
            self.object_dot_entry.grid(row=5,column=1,padx=10)
        self.panel_frame=ttk.LabelFrame(settings,text='Ô sân được tạo khi dùng card',padding=10)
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
        self.barrier=ttk.Frame(settings)
        ttk.Label(self.barrier,text='Loại bảo vệ').pack(side='left')
        self.barrier_choice=tk.StringVar(value=next(k for k,v in BARRIER_CHOICES.items() if str(v)==self.barrier_kind.get()))
        choice=ttk.Combobox(self.barrier,textvariable=self.barrier_choice,values=list(BARRIER_CHOICES),state='readonly',width=18);choice.pack(side='left',padx=8);choice.bind('<<ComboboxSelected>>',self.choose_barrier)
        self.strength_label=ttk.Label(self.barrier);self.strength_label.pack(side='left');ttk.Entry(self.barrier,textvariable=self.strength,width=9).pack(side='left',padx=8)
        self.note=tk.StringVar();self.note_label=ttk.Label(details,textvariable=self.note,wraplength=940);self.note_label.pack(anchor='w',pady=10)
        ttk.Label(outer,text='Các giá trị đang xem chưa làm thay đổi ROM. Ô sân vẫn chịu điều kiện đặt, kháng và chuyển cảnh của game.',wraplength=940).pack(anchor='w')
        foot=ttk.Frame(self.actions);foot.pack(side='bottom',fill='x',pady=10)
        self.original_action_button=ttk.Button(foot,text='Use original card action',command=lambda:self.apply(original_action=True))
        ttk.Button(foot,text='Lưu hiệu ứng hỗ trợ vào project',command=self.apply).pack(side='right');ttk.Button(foot,text='Đóng',command=lambda:app.close_active_editor(self)).pack(side='right',padx=6)
        self.show_mode();self.saved_state=self.state();self.saved_object_state=self.object_state()

    def error(self,e):self.app.error(e)
    def select_far_rows(self):
        for (x,y),var in self.cells.items():var.set(y<3)
    def state(self):return (self.mode.get(),self.amount.get(),self.panel.get(),self.duration.get(),self.hold.get(),self.strength.get(),self.barrier_kind.get(),tuple(k for k,v in self.cells.items() if v.get()),self.pattern.get(),tuple(v.get() for v in self.warrior.values()),tuple(v.get() for v in self.line_columns.values()))
    def object_state(self):return (self.object_kind.get(),self.object_column.get(),self.object_forward.get(),self.object_hp.get(),self.object_lifetime.get(),self.object_dot_damage.get())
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
        if hasattr(self,'original_action_button'):
            self.original_action_button.pack_forget()
            if self.can_use_original_action():self.original_action_button.pack(side='left')
        if mode in (MODES[1],MODES[3],MODES[5],MODES[6]):
            self.amount_label.configure(text={MODES[1]:'Cộng damage',MODES[3]:'Lượng HP hồi',MODES[5]:'Thời lượng bảo vệ (nhịp trạng thái)',MODES[6]:'Bước thanh Custom'}[mode]);self.scalar.pack(anchor='w',pady=5)
        if mode==MODES[2]:
            self.panel_frame.pack(fill='x',pady=5);self.duration_entry.configure(state='normal' if PANELS[self.panel.get()]==9 else 'disabled')
        if mode==MODES[4]:
            self.barrier.pack(anchor='w',pady=5)
            self.strength_label.configure(text='Ngưỡng damage (1–255)' if self.barrier_kind.get()=='2' else 'Số hit được chắn (1–255)')
        if mode==MODES[7]:self.field.pack(anchor='w',pady=5)
        if mode in (MODES[9],MODES[11]):
            self.amount_label.configure(text='Thời lượng (nhịp cập nhật buff)');self.scalar.pack(anchor='w',pady=5)
        if mode==MODES[10]:self.warrior_frame.pack(anchor='w',pady=5)
        if mode==MODES[12]:self.line_frame.pack(anchor='w',pady=5)
        if mode==MODES[13]:self.object_frame.pack(anchor='w',pady=5)
        if mode==MODES[14]:
            self.amount_label.configure(text='Thời lượng duy trì (lần cập nhật native)');self.scalar.pack(anchor='w',pady=5)
        self.note.set('ATK +10 sửa card đã chọn trước khi tung đòn; không tạo ô sân. Mức cộng là 0–1000 và giữ điều kiện hợp lệ của card trước. Giá trị này khác damage cơ sở của card hỗ trợ.' if mode==MODES[1] else
            'ATK Boost là ô sân: đã kiểm chứng native +10 cho card khi đứng trên ô. Holy giảm nửa damage nhận. Chọn các ô bằng tick; chỉ ATK Boost hiện có backend chỉnh thời lượng riêng. Buster Plus đang được đối chiếu consumer native, chưa gán nhầm sang một loại ô.' if mode==MODES[2] else
            'Barrier và Super Barrier đếm số hit có damage dương được chắn; Aura dùng ngưỡng damage, không phải HP còn lại của lá chắn. Gỡ lá chắn, xuyên bảo vệ và tương tác trạng thái vẫn do game xử lý. Trống: dùng giá trị native.' if mode==MODES[4] else
            'Thu hẹp phần sân đối thủ theo phạm vi đã chọn. Game tự giới hạn số ô thực sự bị thu để giữ vị trí hợp lệ cho nhân vật. Yêu cầu mới được bỏ qua khi sân đang biến đổi. Chỉ xem hoặc lưu form chưa đổi sẽ giữ hiệu ứng card gốc.' if mode==MODES[7] else
            'Yêu cầu game mở lại sân theo kích thước gốc. Nhân vật, vật thể và ô sân vẫn được game xử lý; bỏ qua yêu cầu khi sân đang biến đổi.' if mode==MODES[8] else
            'Thanh Custom đầy ở mức 16384. Giá trị là lượng tăng mỗi lần game cập nhật thanh; 0 giữ nguyên tiến độ. Đồng hồ này không phải nhịp trạng thái của hit.' if mode==MODES[6] else
            'Lưu một thay đổi ở form này thay cấu hình hiệu ứng của card bằng loại hỗ trợ đã chọn. Giữ nguyên form sẽ giữ nguyên hiệu ứng hiện tại.')
        if mode==MODES[2] and PANELS[self.panel.get()] in range(13,18):
            self.note.set('Chỉnh loại bẫy và các ô đặt bẫy. Vị trí và loại ô đã được kiểm chứng; phản đòn, damage, trạng thái và điều kiện PvP vẫn theo cơ chế native và chưa được xác nhận đầy đủ. Lưu thay đổi sẽ dùng cấu hình đặt ô đã chọn; chỉ xem hoặc lưu form chưa đổi giữ nguyên card gốc.')
            if PANELS[self.panel.get()]==16:
                self.note.set('Betrayal transfers an eligible summon attack to the trap owner, including edits to that card. Edit damage, elements and effects on the incoming card; Betrayal has no fixed hit sequence. For an older edited summon, open its effect editor and choose Update summon backend. This form edits trap placement. Leaving it unchanged preserves the original behavior.')
        if mode in (MODES[9],MODES[11]):
            maximum=32767 if mode==MODES[9] else 65535
            text=f'Thời lượng 0–{maximum}; 0 tắt buff này. Mỗi nhịp là một lần game cập nhật trạng thái tương ứng, có thể tạm ngừng khi trận đấu bị dừng; không quy đổi cố định sang giây. '
            if mode==MODES[11]:text+='Đã kiểm chứng với Sword khi lock-on: game cấp bảo vệ riêng cho người dùng và cho hit xuyên nhấp nháy đang có. Chọn Tắt xuyên nhấp nháy ở từng hit chỉ gỡ phần xuyên của hit, không gỡ bảo vệ người dùng. '
            self.note.set(text+'Lưu thay đổi dùng hành động hỗ trợ; chỉ xem giữ hoạt ảnh và hiệu ứng card gốc.')
            if mode==MODES[11]:self.note.set('Warlock Boost grants separate user protection during lock-on and adds piercing to the prepared attack. After expiry, the game clears the active context and stops refreshing protection; an attack already prepared can keep piercing. Setting piercing to Off on a hit clears only that hit, not user protection. Duration is 0–65535 game updates; 0 disables this buff. Updates can pause during battle actions. Saving changes uses a support action; leaving the form unchanged keeps the original card.')
        if mode==MODES[10]:
            self.note.set('Chỉ cấp các thành phần đã tick; bỏ tick không gỡ một khả năng có sẵn từ nguồn khác. HP Bug dùng mức native của Warrior Blood; chưa chỉnh riêng mức hao HP. Lưu thay đổi dùng hành động hỗ trợ; chỉ xem giữ card gốc.')
        if mode==MODES[12]:
            self.note.set('Hàng đặt ô được tính theo vị trí và hướng nhìn của nhân vật khi dùng card. Game vẫn kiểm tra điều kiện và tính hợp lệ của từng ô. Bỏ chọn cả ba cột để không tạo ô. Lưu thay đổi dùng hành động hỗ trợ; chỉ xem hoặc lưu form chưa đổi giữ card gốc.')
        if mode==MODES[13]:
            from native_field_objects import KINDS
            kind=OBJECT_KINDS[self.object_kind.get()];v=KINDS[kind]
            if self.mirror_damage_enabled:self.object_dot_entry.configure(state='normal' if kind=='doppel_mirror' else 'disabled')
            if kind!=self.object_display_kind:
                previous=KINDS[self.object_display_kind]
                for key,var in [('hp',self.object_hp),('duration_ticks',self.object_lifetime)]:
                    if key not in self.object_original and var.get()==str(previous[key]):var.set(str(v[key]))
                self.object_display_kind=kind
            self.note.set(f"Mặc định native: {v['hp']} HP, thời lượng {v['duration_ticks']} lần cập nhật native. "+
                'Có thể chỉnh HP và thời lượng độc lập; để trống dùng giá trị native. Chỉ xem không ghim giá trị. '+
                'Vị trí tính từ người dùng khi tung card; game kiểm tra ô đặt. Ngoài sân: bỏ qua. Lưu thay đổi dùng hành động hỗ trợ, giữ cơ chế vật thể; chưa tái tạo camera/hoạt ảnh tung card gốc. HP không thay thế quy tắc phá hủy riêng của vật thể.')
            if kind=='mega_crusher':
                try:
                    self.library.component('interaction.mega_crusher.native_class_filter')
                    from native_field_objects import crusher_conditions
                    crusher_conditions(self.app.romdata)
                except (KeyError,ValueError):pass
                else:self.note.set('Mega Crusher disables opposing Mega cards when their queued descriptors are prepared. Standard and Giga cards are unaffected; White keeps its own class. Already marked cards keep the disabled action after the object expires. HP and lifetime are separate settings and do not change the class filter. Native destruction rules still apply. Placement is relative to the caster. Saving changes uses a support action and does not recreate the original casting animation.')
            if OBJECT_KINDS[self.object_kind.get()]=='doppel_mirror':
                try:
                    self.library.component('interaction.doppel_mirror.native_dot')
                    from native_field_objects import mirror_conditions
                    mirror_conditions(self.app.romdata)
                except (KeyError,ValueError):pass
                else:self.note.set(self.note.get()+' Gương làm hao HP của đối thủ cùng cột phía trước; phía sau hoặc lệch cột không bị hao HP trong các ca đã kiểm chứng. Gương có thể bị phá khi trúng đòn. Damage hao HP hiện giữ theo native, chưa có ô chỉnh riêng.'+
                    ' Ngưỡng giảm nhịp là 100 hoặc 300 HP tùy loại mục tiêu: trên ngưỡng hao 1 HP mỗi lượt xử lý gương, ngang hoặc dưới ngưỡng hao 1 HP mỗi 6 lượt. Dừng hút ở 10 HP; lượt xử lý không quy đổi cố định sang giây.')
                if self.mirror_damage_enabled:self.note.set('Mirror drains targets ahead in the same column. Damage is applied per drain event; 0 disables the drain. The drain never lowers a target below 10 HP. At or below the target-specific 100/300 HP threshold, events occur every 6 game updates. HP, lifetime and relative placement are separate. Saving changes uses a support action and does not recreate the original casting animation.')
            if self.native_field:
                if kind=='mega_crusher':self.note.set('Keeps the original Mega Crusher action, casting timing and native side effects. Blocks opposing Mega cards when their queued descriptors are prepared; Standard and Giga are unaffected, and White keeps its class. Already marked cards remain blocked after expiry. HP, lifetime and relative placement are independent; blank values inherit native settings. Invalid placement is skipped. Native destruction rules remain in control.')
                else:self.note.set('Keeps the original Mirror action, casting timing and native side effects. Drains targets ahead in the same column. Damage is per drain event; 0 disables drain. Stops at 10 HP. At or below the target-specific 100/300 HP threshold, drain occurs every 6 game updates. HP, lifetime and relative placement are independent; blank values inherit native settings. Invalid placement is skipped. The mirror can be destroyed by attacks.')
        if mode==MODES[14]:
            self.note.set('Mu Rejection cấp lá chắn chặn 1 hit, cấp lại theo chu kỳ 2 bước di chuyển; bước vẫn được đếm khi lá chắn còn. Break phá lá chắn và kết thúc hiệu lực sớm trong tình huống đã kiểm chứng. Số hit và chu kỳ bước hiện giữ theo game gốc. Thời lượng duy trì gốc là 900 lần cập nhật native, cho phép 0–65535; không quy đổi cố định sang giây. Bộ đếm hết hoặc đặt 0 không nhất thiết gỡ ngay lá chắn đã cấp và không xóa bảo vệ khác. Chưa xác nhận đầy đủ mọi tương tác/PvP. Lưu thay đổi dùng hành động hỗ trợ; chỉ xem hoặc lưu form chưa đổi giữ nguyên card gốc.')
            if self.native_mu:
                self.note.set('Chỉnh thời lượng Mu Rejection giữ nguyên hành động, camera, animation và thời điểm kích hoạt gốc. Lá chắn vẫn chặn 1 hit, tái tạo theo chu kỳ 2 bước; bước vẫn được đếm khi còn lá chắn. Break vẫn có thể kết thúc hiệu lực sớm. Thời lượng 0–65535 tính theo lượt cập nhật của game, không phải giây. Đặt 0 không xóa các bảo vệ khác.')

    def can_upgrade_backend(self):
        old=self.loaded_advanced
        try:node=self.library.component('action.utility.scene_player_identity')
        except KeyError:return False
        return (old.get('status')==STATUS and len(old.get('operations',[]))==1 and 'owner_scope' not in old
            and not self.native_mu and not self.native_field and not self.can_use_original_action()
            and old['operations'][0]['op'] in node['contract'].get('operations',[]) and node['contract'].get('default_for_action87') is True)

    def can_use_original_action(self):
        try:enabled=self.library.component('action.field_object.native_parameters')['contract'].get('original_action_preserved') is True
        except KeyError:return False
        return enabled and self.mode.get()==MODES[13] and not self.native_field

    def apply(self,*,upgrade_backend=False,original_action=False):
        from editor_core import verify_rom
        try:
            if original_action and not self.can_use_original_action():raise ValueError('This card already uses its original field-object action.')
            if upgrade_backend and not self.can_upgrade_backend():raise ValueError('This support backend does not need an update.')
            if not upgrade_backend and not original_action and not self.is_dirty():self.app.info('Không có thay đổi hiệu ứng hỗ trợ.');return True
            if self.app.loaded_card_id!=self.card_id or int(self.app.id_var.get())!=self.card_id:raise ValueError('Chọn lại đúng card trước khi lưu hiệu ứng hỗ trợ')
            mode=self.mode.get();result=deepcopy(self.app.project)
            if mode==MODES[0]:self.saved_state=self.state();self.saved_object_state=self.object_state();return True
            if mode==MODES[1]:
                entry=result['cards'].setdefault(str(self.card_id),{});donor=entry.get('effect_donor',self.card_id)
                if donor!=150:raise ValueError('Chọn card ATK +10 để sửa mức cộng có cùng điều kiện native. Với card khác, dùng Sửa card đã chọn trước.')
                prior=entry.get('selected_modifier',self.loaded_selected_modifier)
                values=dict(power_bonus=int(self.amount.get()),paralysis_ticks=prior.get('paralysis_ticks'),gravity_ticks=prior.get('gravity_ticks'))
                if 'element_condition' in prior:values['element_condition']=prior['element_condition']
                result,_=self.library.prepare_selected_modifier(values,project=result,card_id=self.card_id,variant='RJ' if verify_rom(self.app.romdata)=='CRRJ' else 'BA')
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
                elif mode==MODES[13]:
                    from native_field_objects import KINDS
                    kind=OBJECT_KINDS[self.object_kind.get()]
                    op=dict(op='field_object',kind=kind,column_offset=int(self.object_column.get()),forward_tiles=int(self.object_forward.get()))
                    for key,var in [('hp',self.object_hp),('duration_ticks',self.object_lifetime)]:
                        text=var.get().strip()
                        if text and (int(text)!=KINDS[kind][key] or (key in self.object_original and kind==self.object_original['kind'])):op[key]=int(text)
                    if kind=='doppel_mirror' and self.mirror_damage_enabled:
                        text=self.object_dot_damage.get().strip()
                        if text and (int(text)!=1 or 'dot_damage' in self.object_original):op['dot_damage']=int(text)
                elif mode==MODES[14]:op=dict(op='mu_rejection',duration_ticks=int(self.amount.get()))
                else:op=dict(op='gauge_rate',step_per_update=int(self.amount.get()))
                preserve_mu=mode==MODES[14] and self.native_mu
                preserve_field=mode==MODES[13] and (self.native_field or original_action)
                variant='RJ' if verify_rom(self.app.romdata)=='CRRJ' else 'BA'
                result,_=self.library.prepare_utility_program([op],project=result,card_id=self.card_id,delay_ticks=0 if preserve_mu or preserve_field else int(self.hold.get()),preserve_native_action=preserve_mu or preserve_field,owner_scope='local_player' if preserve_field else self.owner_scope,variant=variant)
            result['cards'][str(self.card_id)].update(self.app.card_type_changes(self.card_id,self.app.project['cards'].get(str(self.card_id),{}),result['cards'][str(self.card_id)]))
            from editor_core import validate_project
            validate_project(result);self.app.validate_source_library(result);self.app.project=result
            self.loaded_advanced=deepcopy(result['cards'][str(self.card_id)].get('advanced',{}));self.owner_scope=self.loaded_advanced.get('owner_scope');self.upgrade_backend.pack_forget()
            self.native_field=result['cards'][str(self.card_id)].get('effect_donor') in (124,205) and self.loaded_advanced.get('status')==STATUS
            if self.native_field:self.hold.set('0')
            self.show_mode()
            self.app.load_card();self.app.damage_editor.refresh();self.saved_state=self.state();self.saved_object_state=self.object_state();self.app.tabs.select(self)
            self.app.info(f'Đã lưu hiệu ứng hỗ trợ ID{self.card_id}. Có thể tiếp tục sửa hoặc chọn card khác.');return True
        except (ValueError,KeyError) as e:self.error(e);return False
