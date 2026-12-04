"""Readable Tkinter editing surface for Action Pipeline v1.

No gameplay implementation lives here. The controls produce an action_plan;
action_pipeline.py is the fail-closed compiler and editor_core.py gates ROM writes.
"""
from __future__ import annotations
import copy
import json
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from action_pipeline import (
    example_plan, validate_plan, compile_plan, apply_plan,
    ALLOWED_ELEMENTS, ALLOWED_TARGETS, ALLOWED_TRIGGERS,
    ALLOWED_STATUSES, MAX_ACTIONS
)

DONORS = {246: 'Vulcan Seed 1', 57: 'Wide Wave 1', 1: 'Cannon', 19: 'Sword'}
MODES = {'single_cast': '01G thử nghiệm: chưa PASS cold boot hai đòn',
         'rearm_experimental': 'Thử re-arm (01H: single-cast đạt, tái dùng chưa)',
         'rearm_instrumented': 'Đo pha bằng ARM9 (01K: 2 bộ đếm, tái dùng chưa nghiệm thu)',
         'latched_experimental': '01K.2 thử: giữ pha đã khởi động dù descriptor đổi (CHƯA native PASS)',
         'allocated_experimental': 'L09 thử nghiệm: module riêng, ghép hai pha + per-hit (chưa cold boot trận)'}
TRIGGERS = {'on_start': 'Bắt đầu card', 'after_previous_idle': 'Sau khi pha trước hoàn tất',
            'on_hit': 'Khi trúng (chưa hỗ trợ)', 'on_miss': 'Khi hụt (chưa hỗ trợ)'}
TARGETS = {'inherit': 'Theo donor', 'front': 'Phía trước', 'spread': 'Tỏa rộng', 'area': 'Vùng'}
ELEMENTS = {'inherit': 'Theo donor', 'none': 'Trung tính', 'fire': 'Lửa', 'aqua': 'Nước',
            'elec': 'Điện', 'wood': 'Gỗ', 'break': 'Phá giáp', 'wind': 'Gió'}

def render_choice(options, value):
    return options.get(value, str(value))

def parse_choice(options, value, field):
    for k,v in options.items():
        if v == value:
            return k
    raise ValueError(f'Giá trị {field} không hợp lệ: {value}')

def action_label(a):
    return f'ID{a["donor_id"]} · {DONORS.get(a["donor_id"], "Card khác")}'

def status_label(a):
    names=list(a['statuses'])
    if 'hits' in a:
        effects=sorted({name for hit in a['hits'] for name in (hit.get('effects') or {})})
        names.append(f'{len(a["hits"])} hit: '+(', '.join(effects) or 'tùy chỉnh'))
    return ', '.join(names) or 'Không'


class ActionPipelineEditor(ttk.Frame):
    """A stage table, per-stage inspector, capability check and project-only save."""
    def __init__(self, master, app, **kw):
        super().__init__(master, **kw)
        self.app = app
        self.plan = example_plan()
        self.current = None
        self._render()
        self.load(app.project.get('action_plan', example_plan()), from_project='action_plan' in app.project)

    def _render(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2,weight=1)
        top=ttk.Frame(self, padding=(6,5));top.grid(row=0,column=0,sticky='ew')
        top.columnconfigure(1,weight=1)
        ttk.Label(top,text='TRÌNH TỰ THỰC THI CARD',font=('Arial',13,'bold')).grid(row=0,column=0,sticky='w')
        ttk.Label(top,text='Mục tiêu: một card → nhiều action với animation/hitbox riêng',foreground='#384e65').grid(row=0,column=1,sticky='e')
        ttk.Label(top,text='Engine: 01G có bằng chứng trên savestate chuẩn bị sẵn; 01K.2 sửa latch, CHƯA xác minh cold-boot/gameplay.',foreground='#7c3b23').grid(row=1,column=0,columnspan=2,sticky='w',pady=(4,0))
        controls=ttk.LabelFrame(self,text='Cấu hình chung',padding=8);controls.grid(row=1,column=0,sticky='ew',padx=6,pady=4)
        self.card_var=tk.StringVar(value='399')
        self.consume_var=tk.StringVar(value='1')
        self.mode_var=tk.StringVar(value=MODES['single_cast'])
        self.keep_anchor_var=tk.BooleanVar(value=False)
        ttk.Label(controls,text='Card kích hoạt ID').grid(row=0,column=0,sticky='w')
        ttk.Entry(controls,width=8,textvariable=self.card_var).grid(row=0,column=1,sticky='w',padx=(6,14))
        ttk.Label(controls,text='Số card tiêu thụ').grid(row=0,column=2,sticky='w')
        ttk.Entry(controls,width=5,textvariable=self.consume_var).grid(row=0,column=3,sticky='w',padx=(6,14))
        ttk.Label(controls,text='Vòng đời').grid(row=0,column=4,sticky='w')
        ttk.Combobox(controls,textvariable=self.mode_var,values=list(MODES.values()),state='readonly',width=46).grid(row=0,column=5,sticky='w',padx=6)
        ttk.Checkbutton(controls,text='Giữ ô tấn công lock-on qua chuỗi và sau chuỗi (Allocated)',variable=self.keep_anchor_var).grid(row=1,column=0,columnspan=6,sticky='w',pady=(6,0))
        mid=ttk.Panedwindow(self,orient='horizontal');mid.grid(row=2,column=0,sticky='nsew',padx=6,pady=4)
        left=ttk.LabelFrame(mid,text='Các pha theo thứ tự',padding=6);right=ttk.LabelFrame(mid,text='Chỉnh pha đang chọn',padding=7)
        mid.add(left,weight=3);mid.add(right,weight=2)
        left.rowconfigure(0,weight=1);left.columnconfigure(0,weight=1)
        cols=('phase','donor','damage','repeat','trigger','element','statuses')
        self.tree=ttk.Treeview(left,columns=cols,show='headings',selectmode='browse',height=9)
        specs=[('phase','Pha',40),('donor','Donor gốc',145),('damage','Damage',75),
               ('repeat','Lặp',42),('trigger','Điều kiện',136),('element','Hệ',69),('statuses','Trạng thái',84)]
        for key,name,width in specs:
            self.tree.heading(key,text=name);self.tree.column(key,width=width,minwidth=48,anchor='w')
        sc=ttk.Scrollbar(left,orient='vertical',command=self.tree.yview)
        self.tree.configure(yscrollcommand=sc.set)
        self.tree.grid(row=0,column=0,sticky='nsew');sc.grid(row=0,column=1,sticky='ns')
        self.tree.bind('<<TreeviewSelect>>',self._on_select)
        btn=ttk.Frame(left);btn.grid(row=1,column=0,sticky='w',pady=7)
        for label,cb in [('Thêm pha',self.add),('Nhân bản',self.clone),('Xóa',self.remove),('↑',lambda:self.move(-1)),('↓',lambda:self.move(+1))]:
            ttk.Button(btn,text=label,command=cb).pack(side='left',padx=3)
        ttk.Label(left,text='Chọn một dòng để chỉnh. Tối đa 8 pha; nhiều hơn 2 pha hiện CHỈ LƯU PROJECT.',
                  foreground='#774827',wraplength=570).grid(row=2,column=0,sticky='w')
        right.columnconfigure(1,weight=1)
        self.donor_var=tk.StringVar();self.damage_var=tk.StringVar();self.repeat_var=tk.StringVar()
        self.trigger_var=tk.StringVar();self.target_var=tk.StringVar();self.element_var=tk.StringVar()
        fields=[('Donor Card ID',self.donor_var),('Damage (để trống = theo donor)',self.damage_var),('Repeat',self.repeat_var)]
        for i,(label,var) in enumerate(fields):
            ttk.Label(right,text=label).grid(row=i,column=0,sticky='w',pady=4)
            ttk.Entry(right,textvariable=var,width=22).grid(row=i,column=1,sticky='ew',padx=6,pady=4)
        ttk.Label(right,text='Kích hoạt').grid(row=3,column=0,sticky='w',pady=4)
        ttk.Combobox(right,textvariable=self.trigger_var,values=list(TRIGGERS.values()),state='readonly',width=30).grid(row=3,column=1,sticky='ew',padx=6)
        ttk.Label(right,text='Phạm vi').grid(row=4,column=0,sticky='w',pady=4)
        ttk.Combobox(right,textvariable=self.target_var,values=list(TARGETS.values()),state='readonly',width=30).grid(row=4,column=1,sticky='ew',padx=6)
        ttk.Label(right,text='Nguyên tố').grid(row=5,column=0,sticky='w',pady=4)
        ttk.Combobox(right,textvariable=self.element_var,values=list(ELEMENTS.values()),state='readonly',width=30).grid(row=5,column=1,sticky='ew',padx=6)
        ttk.Label(right,text='Hiệu ứng trạng thái').grid(row=6,column=0,columnspan=2,sticky='w',pady=(7,2))
        self.status_list=tk.Listbox(right,selectmode='multiple',exportselection=False,height=4)
        for name in ALLOWED_STATUSES:self.status_list.insert('end',name)
        self.status_list.grid(row=7,column=0,columnspan=2,sticky='ew',pady=3)
        ttk.Button(right,text='Cập nhật pha đang chọn',command=self.save_selected).grid(row=8,column=0,columnspan=2,sticky='ew',pady=(10,4))
        ttk.Button(right,text='Hiệu ứng hit Wide…',command=self.edit_wide_hit).grid(row=9,column=0,columnspan=2,sticky='ew',pady=4)
        bottom=ttk.LabelFrame(self,text='Khả năng biên dịch / an toàn ROM',padding=8);bottom.grid(row=3,column=0,sticky='ew',padx=6,pady=(4,6))
        btn=ttk.Frame(bottom);btn.pack(fill='x')
        ttk.Button(btn,text='Kiểm tra khả năng chạy',command=self.inspect).pack(side='left',padx=(0,5))
        ttk.Button(btn,text='Lưu vào project',command=self.apply).pack(side='left',padx=5)
        ttk.Button(btn,text='Mẫu Vulcan → Wide',command=self.example).pack(side='left',padx=5)
        ttk.Button(btn,text='Đọc trace native…',command=self.show_native_evidence).pack(side='left',padx=5)
        ttk.Button(btn,text='Gỡ chuỗi hành động',command=self.clear).pack(side='left',padx=5)
        ttk.Button(btn,text='Xem JSON nâng cao',command=self.show_json).pack(side='right')
        self.result_var=tk.StringVar(value='Chưa kiểm tra')
        self.result=tk.Label(bottom,textvariable=self.result_var,anchor='w',justify='left',fg='#2b5c43',wraplength=980)
        self.result.pack(fill='x',pady=(7,0))

    def load(self, plan, from_project=False):
        self.plan=validate_plan(plan)
        self.card_var.set(str(plan['card_id']))
        self.consume_var.set(str(plan['consume_cards']))
        self.mode_var.set(MODES[plan['mode']])
        self.keep_anchor_var.set(plan.get('position_policy')=='keep_lockon_anchor')
        self.current=None
        self._populate(0)
        self.result_var.set('Đã nạp từ project. Bấm Kiểm tra khả năng chạy.' if from_project else 'Mẫu để chỉnh; chưa lưu vào project.')

    def _populate(self, selected=0):
        self.tree.delete(*self.tree.get_children())
        for i,a in enumerate(self.plan['actions']):
            self.tree.insert('','end',iid=str(i),values=(f'{i+1:02d}',action_label(a),
                    str(a['damage']) if a['damage'] is not None else 'Theo donor',
                    a['repeat'],render_choice(TRIGGERS,a['trigger']),render_choice(ELEMENTS,a['element']),
                    status_label(a)))
        if self.plan['actions']:
            selected=max(0,min(selected,len(self.plan['actions'])-1))
            self.tree.selection_set(str(selected));self.tree.see(str(selected));self._load_selected(selected)

    def _load_selected(self,i):
        self.current=i
        a=self.plan['actions'][i]
        self.donor_var.set(str(a['donor_id']))
        self.damage_var.set('' if a['damage'] is None else str(a['damage']))
        self.repeat_var.set(str(a['repeat']))
        self.trigger_var.set(TRIGGERS[a['trigger']])
        self.target_var.set(TARGETS[a['target']])
        self.element_var.set(ELEMENTS[a['element']])
        self.status_list.selection_clear(0,'end')
        for j,name in enumerate(ALLOWED_STATUSES):
            if name in a['statuses']:self.status_list.selection_set(j)

    def _on_select(self,_=None):
        sel=self.tree.selection()
        if not sel or int(sel[0])==self.current:return
        old=self.current
        if old is not None:
            try:
                plan=self._capture()
                self.plan=plan
                a=plan['actions'][old]
                self.tree.item(str(old),values=(f'{old+1:02d}',action_label(a),
                    str(a['damage']) if a['damage'] is not None else 'Theo donor',
                    a['repeat'],render_choice(TRIGGERS,a['trigger']),
                    render_choice(ELEMENTS,a['element']),status_label(a)))
            except Exception as e:
                self.tree.selection_set(str(old))
                self.app.error('Pha vừa sửa chưa hợp lệ: '+str(e))
                return
        self._load_selected(int(sel[0]))

    def _read_fields(self):
        if self.current is None:return None
        try:
            result={'donor_id':int(self.donor_var.get()),
              'damage':int(self.damage_var.get()) if self.damage_var.get().strip() else None,
              'repeat':int(self.repeat_var.get()),
              'trigger':parse_choice(TRIGGERS,self.trigger_var.get(),'trigger'),
              'target':parse_choice(TARGETS,self.target_var.get(),'target'),
              'element':parse_choice(ELEMENTS,self.element_var.get(),'element'),
              'statuses':[ALLOWED_STATUSES[int(i)] for i in self.status_list.curselection()]}
            if 'hits' in self.plan['actions'][self.current]:
                result['hits']=copy.deepcopy(self.plan['actions'][self.current]['hits'])
            return result
        except ValueError as e:raise ValueError('Vui lòng nhập ID, damage và repeat là số nguyên hợp lệ') from e

    def _read_header(self,plan):
        try:
            plan['card_id']=int(self.card_var.get());plan['consume_cards']=int(self.consume_var.get())
            plan['mode']=parse_choice(MODES,self.mode_var.get(),'mode')
            if self.keep_anchor_var.get():plan['position_policy']='keep_lockon_anchor'
            else:plan.pop('position_policy',None)
            return plan
        except ValueError as e:raise ValueError('Card ID và số card tiêu thụ phải là số nguyên') from e

    def _capture(self):
        plan=copy.deepcopy(self.plan)
        if self.current is not None:plan['actions'][self.current]=self._read_fields()
        plan=self._read_header(plan)
        return validate_plan(plan)

    def save_selected(self):
        try:
            plan=self._capture();self.plan=plan
            self._populate(self.current or 0)
            self.result_var.set('Đã cập nhật pha. Bấm Kiểm tra và Lưu vào project để áp cấu hình.')
            self.result.configure(fg='#2b5c43')
        except Exception as e:self.app.error(e)

    def set_selected_hits(self,hits):
        plan=self._capture()
        if self.current is None:raise ValueError('Chọn một pha trước')
        if hits is None:plan['actions'][self.current].pop('hits',None)
        else:plan['actions'][self.current]['hits']=copy.deepcopy(hits)
        self.plan=validate_plan(plan)
        self._populate(self.current)

    def edit_wide_hit(self):
        try:
            plan=self._capture()
            if self.current!=1 or plan['actions'][1]['donor_id']!=57 or plan['mode']!='allocated_experimental':
                raise ValueError('Chọn Wide Wave ở pha 2 và chế độ Allocated để chỉnh hit đang được hỗ trợ.')
            self.plan=plan
            from native_per_hit import FLAG_FIELDS,EFFECT_FIELDS
            hit=plan['actions'][1].get('hits',[{}])[0]
            window=tk.Toplevel(self);window.title('Hiệu ứng hit Wide — thử nghiệm');window.resizable(False,False)
            form=ttk.Frame(window,padding=12);form.pack(fill='both',expand=True)
            ttk.Label(form,text='Hit của pha Wide độc lập với các projectile Vulcan.\nĐể trống/kế thừa giữ nguồn native; 0 không xóa trạng thái đang chạy.',justify='left').grid(row=0,column=0,columnspan=4,sticky='w',pady=(0,10))
            power=tk.StringVar(value='' if hit.get('power') is None else str(hit['power']))
            ttk.Label(form,text='Sát thương (0–1000)').grid(row=1,column=0,sticky='w')
            ttk.Entry(form,textvariable=power,width=12).grid(row=1,column=1,sticky='w')
            choices=('Kế thừa','Có','Không');flags={};effects={}
            labels={'iframe_grant':'Cấp Invisible sau hit','pierce_invulnerability':'Xuyên Invisible đang có',
                'flinch':'Yêu cầu flinch','remove_flinch_guard':'Gỡ guard flinch','remove_paralysis_guard':'Gỡ guard paralysis',
                'remove_freeze_guard':'Gỡ guard freeze','remove_bubble_guard':'Gỡ guard bubble',
                'remove_blind_confuse_guards':'Gỡ cặp guard blind/confuse',
                'remove_gravity_knockback_guards':'Gỡ cặp guard gravity/knockback'}
            for index,key in enumerate(FLAG_FIELDS,2):
                value=hit.get(key);var=tk.StringVar(value=choices[0] if value is None else choices[1] if value else choices[2]);flags[key]=var
                ttk.Label(form,text=labels[key]).grid(row=index,column=0,sticky='w',pady=2)
                ttk.Combobox(form,textvariable=var,values=choices,state='readonly',width=12).grid(row=index,column=1,sticky='w')
            for index,(name,(_,field,limit)) in enumerate(EFFECT_FIELDS.items(),1):
                setting=(hit.get('effects') or {}).get(name) or {};value=setting.get(field)
                var=tk.StringVar(value='' if value is None else str(value));effects[name]=(var,field)
                unit='mức' if name=='hp_bug' else 'ô' if name=='knockback' else 'tick'
                ttk.Label(form,text=f'{name} (0–{limit} {unit})').grid(row=index,column=2,sticky='w',padx=(18,6),pady=2)
                ttk.Entry(form,textvariable=var,width=10).grid(row=index,column=3,sticky='w')
            def save():
                try:
                    result={}
                    if power.get().strip():result['power']=int(power.get())
                    for key,var in flags.items():
                        if var.get()!=choices[0]:result[key]=var.get()==choices[1]
                    for name,(var,field) in effects.items():
                        if var.get().strip():result.setdefault('effects',{})[name]={field:int(var.get())}
                    self.set_selected_hits([result]);window.destroy()
                except Exception as e:self.app.error(e)
            def remove():
                self.set_selected_hits(None);window.destroy()
            buttons=ttk.Frame(form);buttons.grid(row=12,column=0,columnspan=4,sticky='ew',pady=(12,0))
            ttk.Button(buttons,text='Lưu hit vào pha',command=save).pack(side='left')
            ttk.Button(buttons,text='Kế thừa toàn bộ',command=remove).pack(side='left',padx=8)
        except Exception as e:self.app.error(e)

    def _mutate(self,action):
        try:
            plan=self._capture();new_index=action(plan)
            self.plan=validate_plan(plan);self._populate(new_index)
        except Exception as e:self.app.error(e)

    def add(self):
        def f(p):
            if len(p['actions'])>=MAX_ACTIONS:raise ValueError('Giới hạn 8 pha')
            a=copy.deepcopy(p['actions'][-1]);a['trigger']='after_previous_idle'
            p['actions'].append(a);return len(p['actions'])-1
        self._mutate(f)

    def clone(self):
        def f(p):
            if len(p['actions'])>=MAX_ACTIONS:raise ValueError('Giới hạn 8 pha')
            i=self.current or 0;a=copy.deepcopy(p['actions'][i]);
            if i==0:a['trigger']='after_previous_idle'
            p['actions'].insert(i+1,a);return i+1
        self._mutate(f)

    def remove(self):
        def f(p):
            if len(p['actions'])==1:raise ValueError('Cần ít nhất 1 pha')
            i=self.current or 0;p['actions'].pop(i)
            p['actions'][0]['trigger']='on_start'
            return min(i,len(p['actions'])-1)
        self._mutate(f)

    def move(self,direction):
        def f(p):
            i=self.current or 0;j=i+direction
            if not 0<=j<len(p['actions']):return i
            p['actions'][i],p['actions'][j]=p['actions'][j],p['actions'][i]
            p['actions'][0]['trigger']='on_start'
            if p['actions'][j]['trigger']=='on_start' and j!=0:p['actions'][j]['trigger']='after_previous_idle'
            if p['actions'][i]['trigger']=='on_start' and i!=0:p['actions'][i]['trigger']='after_previous_idle'
            return j
        self._mutate(f)

    def _capability(self):
        plan=self._capture()
        native,audit=compile_plan(plan)
        if native is None:
            self.result.configure(fg='#9b3e24')
            detail='; '.join(audit['reasons'])
            self.result_var.set('CHỈ LƯU PROJECT — CẤM GHI ROM: '+detail)
        elif plan['mode']=='allocated_experimental':
            self.result.configure(fg='#896000')
            self.result_var.set('ROM THỬ NGHIỆM — module riêng hỗ trợ hai pha + per-hit; đã có controlled replay, chưa nghiệm thu cold-boot trận/cancel/reset.')
        elif plan['mode'] in ('rearm_experimental','rearm_instrumented','latched_experimental'):
            self.result.configure(fg='#896000')
            self.result_var.set('ROM THỬ NGHIỆM — 01K.2 có latch giữ trạng thái khi descriptor đổi; cần test game trực tiếp. CHƯA nghiệm thu.')
        else:
            self.result.configure(fg='#1c6943')
            self.result_var.set('ROM CÓ BACKEND THỬ NGHIỆM: ID399 Vulcan → Wide; 01G chỉ có replay savestate, chưa xác nhận cold boot.')
        return plan,native,audit

    def inspect(self):
        try:self._capability()
        except Exception as e:self.app.error(e)

    def apply(self):
        try:
            plan,native,audit=self._capability()
            project,report=apply_plan(self.app.project,plan)
            from editor_core import validate_project
            validate_project(project)
            self.app.project=project
            self.plan=plan
            self.app.sync_native_controls()
            if native is None:self.app.info('Action Plan lưu trong project; KHÔNG thể ghi ROM cho đến khi có native backend.')
            else:self.app.info('Action Plan đã liên kết native backend; ghi ROM qua Lưu đè ROM...')
        except Exception as e:self.app.error(e)

    def example(self):self.load(example_plan(),False)

    def clear(self):
        self.app.project.pop('action_plan',None)
        self.app.project.pop('native_composite',None)
        self.app.sync_native_controls()
        self.load(example_plan(),False)
        self.result_var.set('Đã bỏ Action Plan khỏi project; Lưu đè ROM sẽ tái tạo từ backup.')

    def show_native_evidence(self):
        """Display emulator telemetry read-only; never use it to auto-enable ROM modes."""
        path=filedialog.askopenfilename(parent=self,title='Chọn JSON trace native (đọc, không ghi ROM)',
                    filetypes=[('JSON trace','*.json'),('Tất cả file','*.*')])
        if not path:return
        try:
            # L-03 is a different, explicit read-only trace schema; no silent
            # reinterpretation of old savestate/lifecycle evidence.
            from native_trace_review import is_l03_trace,review_l03_strict
            import json
            from pathlib import Path
            if Path(path).stat().st_size > 16 * 1024 * 1024:
                raise ValueError('Trace quá lớn (giới hạn 16 MiB)')
            with open(path,encoding='utf-8') as f:probe=json.load(f)
            if is_l03_trace(probe):
                formatted=review_l03_strict(probe)
            elif isinstance(probe,dict) and probe.get('classification')=='READ_ONLY_ARM9_CALL_ENTRY_PROBE_NOT_ANIMATION_PROOF':
                from native_stage2_audit_l08 import review_l08
                formatted=review_l08(probe)
            else:
                from native_lifecycle import read_evidence,format_evidence
                formatted=format_evidence(read_evidence(path))
            win=tk.Toplevel(self)
            win.title('Bằng chứng native — chỉ đọc')
            win.geometry('840x400')
            win.transient(self)
            f=ttk.Frame(win,padding=14);f.pack(fill='both',expand=True)
            ttk.Label(f,text='ĐÁNH GIÁ THEO TRACE GAME THỰC',font=('Arial',12,'bold')).pack(anchor='w')
            ttk.Label(f,text='Không thay đổi project, compiler, ROM hoặc kết quả nghiệm thu.',
                      foreground='#7c3b23').pack(anchor='w',pady=(4,10))
            detail=tk.Text(f,wrap='word',font=('Consolas',10),height=7)
            detail.pack(fill='both',expand=True)
            detail.insert('1.0',formatted)
            detail.configure(state='disabled')
            ttk.Button(f,text='Đóng',command=win.destroy).pack(anchor='e',pady=8)
        except Exception as e:self.app.error(e)

    def show_json(self):
        try:plan=self._capture()
        except Exception as e:return self.app.error(e)
        win=tk.Toplevel(self);win.title('Action Plan JSON (xem trước / copy)');win.geometry('760x560')
        win.transient(self)
        f=ttk.Frame(win,padding=10);f.pack(fill='both',expand=True)
        ttk.Label(f,text='JSON để nghiên cứu / lưu project. Chỉnh pha ở bảng bên ngoài.',foreground='#456').pack(anchor='w')
        t=tk.Text(f,wrap='none',font=('Consolas',10));t.pack(fill='both',expand=True)
        t.insert('1.0',json.dumps(plan,ensure_ascii=False,indent=2));t.configure(state='disabled')
        def copy_text():self.clipboard_clear();self.clipboard_append(json.dumps(plan,ensure_ascii=False,indent=2))
        ttk.Button(f,text='Sao chép JSON',command=copy_text).pack(anchor='e',pady=5)
