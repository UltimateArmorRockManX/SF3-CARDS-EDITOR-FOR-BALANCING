"""Structured authoring UI backed by the published component-library gates."""
from copy import deepcopy
from itertools import groupby
import json
import tkinter as tk
from tkinter import ttk,messagebox
from embedded_editor import EmbeddedEditor
from card_names import card_label,english_name
from native_per_hit import FLAG_FIELDS,EFFECT_FIELDS,GUARD_REMOVAL_FIELDS,validate_hit,effect_minimum
from native_source_program import DONORS,STATUS as SOURCE_STATUS,row_policy
from native_authored_action import STATUS as ACTION_STATUS
from hit_elements import ELEMENT_BITS,ELEMENT_LABELS,ATTRIBUTE_LABELS
from terrain_editor import TerrainForm

TRI=('Theo game: chưa rõ','Bật','Tắt')
MODE_ACTION='Tự soạn hiệu ứng'
MODE_NATIVE='Chỉnh hiệu ứng có sẵn'
OPERATIONS={'Tạo đòn đánh 1 ô':'emit_source','Nhấp nháy bảo vệ':'ordinary_invisible','Lá chắn (Barrier)':'barrier','Tốc độ thanh Custom':'gauge_rate','Hút HP có điều kiện':'conditional_drain'}
FLAG_LABELS=['Tạo nhấp nháy sau hit','Xuyên nhấp nháy đang có','Gây khựng người','Gỡ chống khựng','Gỡ chống tê liệt','Gỡ chống đóng băng','Gỡ chống bong bóng','Gỡ chống mù / lú','Gỡ chống hút / đẩy lùi']
EFFECT_LABELS=['Tê liệt','Mù','Lú lẫn','Đóng băng','Bong bóng','Lực hút','HP Bug (cấp)','Đẩy / kéo (ô)']


def timeline_time(value):
    """An estimate for the authored action clock only; never a status conversion."""
    try:
        tick=int(value)
        if tick<0:raise ValueError
    except (TypeError,ValueError):return str(value)
    return f'{tick} nhịp · ≈ {tick/30:.2f} s'


def default_operation(kind='emit_source'):
    return deepcopy({'emit_source':dict(op='emit_source',forward_tiles=2,column_offset=0,lifetime_ticks=1,hit={}),
        'ordinary_invisible':dict(op='ordinary_invisible',duration_ticks=17),'barrier':dict(op='barrier',kind=1,strength=43),
        'gauge_rate':dict(op='gauge_rate',step_per_update=256),
        'conditional_drain':dict(op='conditional_drain',threshold_hp=100,hp_per_update=1)}[kind])


def registered_donors(library,card_id=399,variant='BA'):
    result={}
    for donor,(_,_,count) in DONORS.items():
        try:library.prepare_source_program([{} for _ in range(count)],donor_id=donor,card_id=card_id,variant=variant)
        except ValueError:continue
        result[donor]=count
    return result


class EffectDraft:
    """Own the draft without changing the application's project or ROM."""
    def __init__(self,advanced=None,donor=None,variant='BA'):
        if advanced is not None and not isinstance(advanced,dict):raise ValueError('Hiệu ứng nâng cao phải là một object JSON')
        advanced=deepcopy(advanced or {});self.variant=variant;self.mode='action';self.finish_tick=9;self.template=None;self.native_donor=donor or 1
        self.rows=[dict(tick=0,operation=default_operation())];self.native_cache={};self.identity_cache={};self.scope_cache={}
        if advanced.get('status')==ACTION_STATUS:
            self.finish_tick=advanced['finish_tick'];self.template=donor
            self.rows=[dict(tick=s['tick'],operation=deepcopy(op)) for s in advanced['steps'] for op in s['operations']]
        elif advanced.get('status')==SOURCE_STATUS:
            self.mode='native';self.native_cache[self.native_donor]=deepcopy(advanced['multi_hit']['hits'])
            self.identity_cache[self.native_donor]=advanced.get('source_identity','legacy_adjacency')
            self.scope_cache[self.native_donor]=advanced.get('owner_scope')

    def hits(self):
        return self.native_cache.setdefault(self.native_donor,[{} for _ in range(DONORS[self.native_donor][2])])

    def prepare(self,library,project,card_id):
        if self.mode=='native':
            identity='captured_factory' if any(h.get('terrain') is not None for h in self.hits()) else self.identity_cache.get(self.native_donor)
            return library.prepare_source_program(self.hits(),project=project,card_id=card_id,donor_id=self.native_donor,source_identity=identity,owner_scope=self.scope_cache.get(self.native_donor),variant=self.variant)
        steps=[dict(tick=tick,operations=[deepcopy(r['operation']) for r in rows])
            for tick,rows in groupby(sorted(self.rows,key=lambda r:r['tick']),key=lambda r:r['tick'])]
        candidate=deepcopy(project);candidate['cards'].setdefault(str(card_id),{}).pop('effect_donor',None)
        return library.prepare_authored_action(steps,finish_tick=self.finish_tick,project=candidate,card_id=card_id,template_id=self.template,variant=self.variant)


class HitForm(ttk.LabelFrame):
    def __init__(self,parent):
        super().__init__(parent,text='Hit settings',padding=8);self.original={};self.power=tk.StringVar()
        self.inherited={};self.displayed={};self.flag_choices={}
        from ui_layout import ScrollFrame
        self.columnconfigure(0,weight=1);self.rowconfigure(0,weight=1)
        self.sections=ttk.Notebook(self);self.sections.grid(row=0,column=0,sticky='nsew')
        self.pages={}
        for key,label in [('damage','Damage'),('flags','Flags'),('status','Status'),('guards','Guards'),('terrain','Panels'),('help','Details')]:
            page=ScrollFrame(self.sections,padding=6);self.sections.add(page,text=label)
            self.pages[key]=page.body;page.body.columnconfigure(0,weight=1)
        basics=self.pages['damage'];self.help_body=self.pages['help']
        ttk.Label(basics,text='Sát thương riêng (0–1000)').grid(row=0,column=0,sticky='w')
        ttk.Entry(basics,textvariable=self.power,width=9).grid(row=0,column=1,sticky='w',pady=3)
        self.power_hint=tk.StringVar();ttk.Label(basics,textvariable=self.power_hint,wraplength=560).grid(row=1,column=0,columnspan=2,sticky='w')
        elements=ttk.LabelFrame(basics,text='Damage elements',padding=5);elements.grid(row=2,column=0,columnspan=2,sticky='ew',pady=5)
        self.element_inherit=tk.BooleanVar(value=True);self.element_choices={};self.element_checks=[]
        ttk.Checkbutton(elements,text='Theo game',variable=self.element_inherit,command=self.update_elements_state).grid(row=0,column=0,columnspan=3,sticky='w')
        for index,(key,label) in enumerate(ELEMENT_LABELS.items()):
            var=tk.BooleanVar();self.element_choices[key]=var
            box=ttk.Checkbutton(elements,text=label,variable=var);box.grid(row=1+index//2,column=index%2,sticky='w',padx=4);self.element_checks.append(box)
        self.element_hint=tk.StringVar();ttk.Label(elements,textvariable=self.element_hint,wraplength=240).grid(row=3,column=0,columnspan=3,sticky='w',pady=3)
        attributes=ttk.LabelFrame(self.pages['flags'],text='Hit attributes',padding=5);attributes.grid(row=0,column=0,sticky='ew')
        flags=basics;self.flags={}
        reactions=ttk.LabelFrame(self.pages['flags'],text='Phản ứng khi trúng',padding=5);reactions.grid(row=1,column=0,sticky='ew',pady=5)
        removals=ttk.LabelFrame(self.pages['guards'],text='Gỡ kháng của phần đòn này · game vẫn xét điều kiện',padding=5);removals.grid(row=0,column=0,sticky='ew')
        for i,((key,_),label) in enumerate(zip(FLAG_FIELDS.items(),FLAG_LABELS)):
            if key in ATTRIBUTE_LABELS:continue
            position=i if i<3 else i-3
            cell=ttk.Frame(reactions if i<3 else removals);cell.grid(row=position//2,column=position%2,sticky='w',padx=(0,8),pady=2)
            ttk.Label(cell,text=label,wraplength=220).pack(anchor='w');var=tk.StringVar(value=TRI[0]);self.flags[key]=var
            box=ttk.Combobox(cell,textvariable=var,values=TRI,state='readonly',width=18);box.pack(anchor='w');self.flag_choices[key]=box
        for index,(key,label) in enumerate(ATTRIBUTE_LABELS.items()):
            cell=ttk.Frame(attributes);cell.grid(row=0,column=index,sticky='w',padx=(0,8))
            ttk.Label(cell,text=label).pack(anchor='w');var=tk.StringVar(value=TRI[0]);self.flags[key]=var
            box=ttk.Combobox(cell,textvariable=var,values=TRI,state='readonly',width=14);box.pack(anchor='w');self.flag_choices[key]=box
        effects=ttk.LabelFrame(self.pages['status'],text='Trạng thái yêu cầu khi trúng (đơn vị: nhịp trạng thái)',padding=5);effects.grid(row=0,column=0,columnspan=2,sticky='ew',pady=(6,2));self.effects={};self.effect_hints={}
        for i,((name,(_,field,limit)),label) in enumerate(zip(EFFECT_FIELDS.items(),EFFECT_LABELS)):
            var=tk.StringVar();self.effects[name]=var
            cell=ttk.Frame(effects);cell.grid(row=i//2,column=i%2,sticky='nw',padx=(0,12),pady=5)
            ttk.Label(cell,text=f'{label} ({effect_minimum(name)}–{limit})').pack(anchor='w')
            ttk.Entry(cell,textvariable=var,width=8).pack(anchor='w')
            hint=tk.StringVar();self.effect_hints[name]=hint;ttk.Label(cell,textvariable=hint,foreground='#456',wraplength=220).pack(anchor='w')
            if name=='knockback':ttk.Label(cell,text='Âm: kéo; dương: đẩy; 0: tắt yêu cầu.',foreground='#456').pack(anchor='w')
        ttk.Label(self.help_body,text='Bỏ “Theo game” để chọn nhiều hệ; bỏ chọn cả bốn là không hệ. Điện + Gỗ có thể cùng đi với Kiếm + Break.\nGiá trị theo game đã biết được hiện sẵn; chỉ xem không biến chúng thành số cố định. Sửa ô để ghi đè; xóa ô để dùng lại game.\n“Chưa phân loại” không có nghĩa là 0. Cờ “Khởi tạo” là dữ liệu ban đầu; nguồn đòn có thể thay đổi sau đó.\n0: không yêu cầu trạng thái đó, không xóa trạng thái đang có. Thứ tự: gỡ kháng → yêu cầu trạng thái; game vẫn xét bảo vệ và ưu tiên. Nhịp trạng thái khác nhịp timeline.',wraplength=590).grid(row=0,column=0,sticky='w',pady=(5,0))

    def update_elements_state(self):
        inherited=self.element_inherit.get()
        for box in self.element_checks:box.configure(state='disabled' if inherited else 'normal')
        known=self.inherited.get('source_elements');initial=self.inherited.get('initial_elements')
        self.element_hint.set(self.inherited.get('conditional_source_elements') if inherited and self.inherited.get('conditional_source_elements') else 'Theo đòn' if inherited and known is not None else 'Khởi tạo card' if inherited and initial is not None else 'Chưa phân loại' if inherited else 'Chọn hệ')

    def load(self,hit,inherited=None):
        self.original=deepcopy(hit);self.inherited=deepcopy(inherited or {});self.displayed={}
        if not hasattr(self,'terrain'):
            self.terrain=TerrainForm(self.pages['terrain']);self.terrain.grid(row=0,column=0,columnspan=2,sticky='ew',pady=6)
        self.terrain.load(hit.get('terrain'),self.inherited.get('terrain'))
        self.element_inherit.set(hit.get('elements') is None)
        baseline=self.inherited.get('source_elements',self.inherited.get('initial_elements'))
        active=hit.get('elements') if hit.get('elements') is not None else baseline or []
        for key,var in self.element_choices.items():var.set(key in active)
        self.update_elements_state()
        power=hit.get('power')
        inherited_power=power is None and type(self.inherited.get('power')) is int
        self.power.set(str(self.inherited['power']) if inherited_power else '' if power is None else str(power))
        if inherited_power:self.displayed['power']=self.power.get()
        self.power_hint.set('Đầu vào cơ sở của game; công thức riêng có thể thay đổi damage thực tế.' if inherited_power else 'Đã đặt damage riêng cho phần đòn này.' if power is not None else 'Chưa xác định damage của mẫu nguồn.')
        if inherited_power and self.inherited.get('power_input_kind')=='native_fixed_source':
            self.power_hint.set('Đầu vào cố định của nguồn này. Nhập số để chỉnh riêng.')
        if power is None and self.inherited.get('conditional_source_power'):
            self.power_hint.set(self.inherited['conditional_source_power'])
        for key,var in self.flags.items():
            if key in self.inherited.get('conditional_source_flags',{}):
                label='Trigger-dependent'
            elif key in self.inherited.get('source_flags',{}) or key in GUARD_REMOVAL_FIELDS:
                value=self.inherited.get('source_flags',{}).get(key)
                label='Nguồn: Bật' if value is True else 'Nguồn: Tắt' if value is False else 'Nguồn: '+value if isinstance(value,str) else 'Chưa phân loại'
            else:
                initial=self.inherited.get('initial_flags',{}).get(key)
                label=('Khởi tạo: Bật' if initial else 'Khởi tạo: Tắt') if initial is not None else TRI[0]
            self.flag_choices[key].configure(values=(label,TRI[1],TRI[2]))
            var.set(label if hit.get(key) is None else TRI[1] if hit[key] else TRI[2]);self.displayed[key]=label
            box=self.flag_choices[key]
            conditional=self.inherited.get('conditional_source_flags',{}).get(key)
            if conditional and hit.get(key) is None:
                if not hasattr(box,'conditional_hint'):box.conditional_hint=ttk.Label(box.master,wraplength=180,foreground='#456')
                box.conditional_hint.configure(text=conditional);box.conditional_hint.pack(anchor='w')
            elif hasattr(box,'conditional_hint'):box.conditional_hint.pack_forget()
        for name,var in self.effects.items():
            setting=(hit.get('effects') or {}).get(name);field=EFFECT_FIELDS[name][1]
            value=setting.get(field) if isinstance(setting,dict) else None
            baseline=(self.inherited.get('effects') or {}).get(name,{})
            inherited_value=baseline.get(field) if value is None else None
            var.set(str(inherited_value) if inherited_value is not None else '' if value is None else str(value))
            if inherited_value is not None:self.displayed[name]=var.get()
            self.effect_hints[name].set('Theo game' if inherited_value is not None else 'Đã chỉnh' if value is not None else self.inherited.get('conditional_source_effects',{}).get(name,'Chưa phân loại'))

    def value(self):
        result=deepcopy(self.original)
        if self.element_inherit.get():
            if 'elements' in result:result['elements']=None
        else:
            active=[key for key,var in self.element_choices.items() if var.get()]
            if not isinstance(result.get('elements'),list) or set(active)!=set(result['elements']):result['elements']=active
        if self.power.get()!=self.displayed.get('power'):
            if self.power.get().strip():result['power']=int(self.power.get())
            elif 'power' in result:result['power']=None
        for key,var in self.flags.items():
            if var.get() in TRI[1:]:result[key]=var.get()==TRI[1]
            elif key in result:result[key]=None
        effects=deepcopy(result.get('effects') or {})
        for name,var in self.effects.items():
            text=var.get().strip();field=EFFECT_FIELDS[name][1]
            if var.get()==self.displayed.get(name):continue
            if text:effects[name]={field:int(text)}
            elif isinstance(effects.get(name),dict):effects[name]={field:None}
        if effects or isinstance(result.get('effects'),dict):result['effects']=effects
        if self.terrain.changed():result['terrain']=self.terrain.value()
        validate_hit(result,allow_terrain=self.terrain.enabled);return result

    def form_state(self):
        return dict(power=self.power.get(),flags={k:v.get() for k,v in self.flags.items()},
            effects={k:v.get() for k,v in self.effects.items()},
            elements=(self.element_inherit.get(),tuple(k for k,v in self.element_choices.items() if v.get())))

    def load_many(self,hits,inherited):
        """Display common effective values; a mixed field has no chosen value."""
        self.load(hits[0],inherited[0]);mixed=set()
        self.terrain.load_many([h.get('terrain') for h in hits],[v.get('terrain') for v in inherited])
        def same(values):return all(v==values[0] for v in values)
        effective=lambda hit,base,key:hit.get(key) if hit.get(key) is not None else base.get(key)
        if not same([effective(h,b,'power') for h,b in zip(hits,inherited)]):self.power.set('');mixed.add('power')
        for key,var in self.flags.items():
            values=[h[key] if h.get(key) is not None else b.get('source_flags',{}).get(key,b.get('initial_flags',{}).get(key)) for h,b in zip(hits,inherited)]
            if not same(values):var.set('Khác nhau');mixed.add(key)
            self.flag_choices[key].configure(values=tuple(dict.fromkeys([var.get(),'Theo game',TRI[1],TRI[2]])))
        for name,var in self.effects.items():
            field=EFFECT_FIELDS[name][1]
            values=[((h.get('effects') or {}).get(name) or {}).get(field) for h in hits]
            values=[v if v is not None else b.get('effects',{}).get(name,{}).get(field) for v,b in zip(values,inherited)]
            if not same(values):var.set('');mixed.add(name);self.effect_hints[name].set('Khác nhau · trống giữ từng hit')
        elements=[h['elements'] if h.get('elements') is not None else b.get('source_elements',b.get('initial_elements')) for h,b in zip(hits,inherited)]
        if not same(elements):
            self.element_inherit.set(True)
            for var in self.element_choices.values():var.set(False)
            self.update_elements_state();self.element_hint.set('Khác nhau');mixed.add('elements')
        if 'power' in mixed:self.power_hint.set('Khác nhau · nhập số để đổi tất cả hit được chọn; trống giữ riêng từng hit.')
        self.bulk_snapshot=self.form_state();self.bulk_mixed=mixed

    def bulk_changes(self):
        before=self.bulk_snapshot;now=self.form_state();delta={}
        if now['power']!=before['power']:delta['power']=int(now['power']) if now['power'].strip() else None
        for key,value in now['flags'].items():
            if value!=before['flags'][key]:delta[key]=True if value==TRI[1] else False if value==TRI[2] else None
        for key,value in now['effects'].items():
            if value!=before['effects'][key]:delta.setdefault('effects',{})[key]={EFFECT_FIELDS[key][1]:int(value) if value.strip() else None}
        if now['elements']!=before['elements']:delta['elements']=None if now['elements'][0] else list(now['elements'][1])
        validate_hit(delta,allow_terrain=self.terrain.enabled);return delta


class EffectEditor(EmbeddedEditor):
    def __init__(self,app):
        library=app.component_library_pane.library
        if library is None:raise ValueError('Chưa nạp được thư viện hiệu ứng')
        card_id=int(app.id_var.get())
        text=app.advanced.get('1.0','end').strip();advanced=json.loads(text) if text else {}
        donor=int(app.donor_var.get()) if app.donor_var.get().strip() else None
        if not advanced and app.romdata is not None:
            from native_source_program import current_values
            stored=current_values(app.romdata,card_id,app.project['cards'].get(str(card_id),{}))
            if stored is not None:advanced=stored['advanced'];donor=stored['effect_donor']
            else:
                from native_authored_action import current_values as authored_values
                advanced=authored_values(app.romdata,card_id,app.project['cards'].get(str(card_id),{})) or {}
        from editor_core import verify_rom
        variant='RJ' if app.romdata is not None and verify_rom(app.romdata)=='CRRJ' else 'BA'
        draft=EffectDraft(advanced,donor,variant);donors=registered_donors(library,card_id,variant)
        if not advanced and card_id<=397 and donor in donors:draft.mode='native'
        if not donors:raise ValueError('Thư viện chưa có adapter nguồn được đăng ký')
        if draft.native_donor not in donors:
            if draft.mode=='native':raise ValueError('Mẫu native của card này chưa có binding trong thư viện đang mở')
            draft.native_donor=next(iter(donors))
        super().__init__(app,scrollable=False);self.app=app;self.library=library;self.card_id=card_id;self.draft=draft;self.donors=donors;self.selected=None;self.busy=False;self.checked=set();self.active_rows=()
        self.loaded_advanced=deepcopy(advanced)
        self.operations=dict(OPERATIONS)
        try:library.prepare_authored_action([dict(tick=0,operations=[default_operation('conditional_drain')])],finish_tick=9,card_id=card_id)
        except ValueError:self.operations={k:v for k,v in self.operations.items() if v!='conditional_drain'}
        self.title(f'Soạn hiệu ứng — Card {self.card_id} — Thư viện v{self.library.version}')
        self.geometry('1080x790');self.minsize(920,690);self.transient(app)
        self.mode_var=tk.StringVar(value=MODE_ACTION if self.draft.mode=='action' else MODE_NATIVE)
        self.donor_var=tk.StringVar(value=str(self.draft.native_donor));self.finish=tk.StringVar(value=str(self.draft.finish_tick));self.template=tk.StringVar(value='' if self.draft.template is None else str(self.draft.template))
        self.donor_choice_var=tk.StringVar(value=card_label(self.draft.native_donor))
        outer=ttk.Frame(self,padding=12);outer.pack(fill='both',expand=True)
        from editor_navigation import add_card_navigation
        self.target_choice=add_card_navigation(outer,app,self.card_id)
        bar=ttk.Frame(outer);bar.pack(fill='x')
        mode=ttk.Combobox(bar,textvariable=self.mode_var,values=[MODE_ACTION,MODE_NATIVE],state='readonly',width=23);mode.pack(side='left');mode.bind('<<ComboboxSelected>>',self.change_mode)
        self.native_bar=ttk.Frame(bar);ttk.Label(self.native_bar,text='Lấy mẫu từ card ID').pack(side='left',padx=(12,4))
        donor_box=ttk.Combobox(self.native_bar,textvariable=self.donor_choice_var,values=[card_label(i) for i in self.donors],state='readonly',width=32);donor_box.pack(side='left');donor_box.bind('<<ComboboxSelected>>',self.choose_donor_label)
        self.upgrade_backend=ttk.Button(self.native_bar,text='Update summon backend',command=lambda:self.apply(upgrade_backend=True))
        self.action_bar=ttk.Frame(bar)
        for label,var in [('Kết thúc ở nhịp',self.finish),('Card mẫu (có thể trống)',self.template)]:
            ttk.Label(self.action_bar,text=label).pack(side='left',padx=(12,4));ttk.Entry(self.action_bar,textvariable=var,width=7).pack(side='left')
        self.finish_hint=tk.StringVar();ttk.Label(self.action_bar,textvariable=self.finish_hint).pack(side='left',padx=6)
        self.finish.trace_add('write',lambda *_:self.finish_hint.set(timeline_time(self.finish.get())))
        self.finish_hint.set(timeline_time(self.finish.get()))
        self.replace_legacy=tk.BooleanVar(value=False)
        if app.project.get('native_composite') is not None or app.project.get('action_plan') is not None:
            ttk.Checkbutton(outer,text='Thay cấu hình chuỗi / Wave allocated cũ bằng hành vi này khi áp dụng',variable=self.replace_legacy).pack(anchor='w',pady=(6,0))
        split=ttk.Panedwindow(outer,orient='horizontal');split.pack(fill='both',expand=True,pady=10)
        left=ttk.Frame(split);right=ttk.Frame(split);split.add(left,weight=0);split.add(right,weight=1)
        self.after_idle(lambda:split.sashpos(0,285) if split.winfo_exists() else None)
        self.tree=ttk.Treeview(left,columns=('tick','kind','power'),show='tree headings',height=6,selectmode='extended')
        self.tree.heading('#0',text='Chọn');self.tree.column('#0',width=36,stretch=False)
        for key,label,width in [('tick','Bắt đầu',155),('kind','Thao tác',145),('power','Sát thương',135)]:self.tree.heading(key,text=label);self.tree.column(key,width=width,stretch=key=='kind')
        tree_scroll=ttk.Scrollbar(left,orient='vertical',command=self.tree.yview);tree_scroll.pack(side='right',fill='y');self.tree.configure(yscrollcommand=tree_scroll.set);self.tree.pack(fill='both',expand=True);self.tree.bind('<<TreeviewSelect>>',self.select_row)
        self.tree.bind('<Button-1>',self.check_row)
        bulk=ttk.Frame(left);bulk.pack(fill='x',pady=4)
        ttk.Button(bulk,text='Chọn tất cả hit',command=self.check_all_hits).pack(side='left')
        ttk.Button(bulk,text='Bỏ chọn',command=self.clear_checked).pack(side='left',padx=4)
        self.bulk_hint=tk.StringVar();ttk.Label(left,textvariable=self.bulk_hint,wraplength=285).pack(anchor='w')
        buttons=ttk.Frame(left);buttons.pack(fill='x',pady=6);self.row_buttons=buttons
        self.add=ttk.Button(buttons,text='Thêm bước',command=self.add_row);self.add.pack(side='left')
        self.remove=ttk.Button(buttons,text='Xóa bước',command=self.remove_row);self.remove.pack(side='left',padx=4)
        self.move_up=ttk.Button(buttons,text='↑',width=3,command=lambda:self.move_row(-1));self.move_up.pack(side='left')
        self.move_down=ttk.Button(buttons,text='↓',width=3,command=lambda:self.move_row(1));self.move_down.pack(side='left',padx=3)
        self.note=tk.StringVar()
        self.current_native=tk.StringVar()
        from ui_layout import ScrollFrame
        viewport=ScrollFrame(right,fill_height=True);viewport.pack(fill='both',expand=True)
        form=viewport.body;self.form=form;self.form_canvas=viewport.canvas
        form.bind('<Configure>',lambda _:self.wrap_form_labels(),add='+')
        self.tick=tk.StringVar();self.kind=tk.StringVar();self.params={key:tk.StringVar() for key in ['forward_tiles','column_offset','lifetime_ticks','duration_ticks','kind','strength','step_per_update','threshold_hp','hp_per_update']}
        self.op_bar=ttk.LabelFrame(form,text='Thời điểm và thao tác',padding=8);self.op_bar.pack(fill='x',pady=(0,7))
        ttk.Label(self.op_bar,text='Bắt đầu ở nhịp').grid(row=0,column=0,sticky='w');ttk.Entry(self.op_bar,textvariable=self.tick,width=9).grid(row=0,column=1,sticky='w',padx=5)
        self.tick_hint=tk.StringVar();ttk.Label(self.op_bar,textvariable=self.tick_hint).grid(row=0,column=2,sticky='w')
        self.operation_box=ttk.Combobox(self.op_bar,textvariable=self.kind,values=list(self.operations),state='readonly',width=27);self.operation_box.grid(row=1,column=0,columnspan=2,sticky='w',pady=4);self.operation_box.bind('<<ComboboxSelected>>',self.change_operation)
        self.param_frame=ttk.LabelFrame(form,text='Tham số thao tác',padding=8);self.param_frame.pack(fill='x',pady=(0,7));self.hit=HitForm(form);self.hit.pack(fill='both',expand=True)
        ttk.Label(self.hit.help_body,textvariable=self.current_native,wraplength=560,foreground='#345').grid(row=1,column=0,sticky='w',pady=8)
        ttk.Label(self.hit.help_body,textvariable=self.note,wraplength=560).grid(row=2,column=0,sticky='w',pady=8)
        foot=ttk.Frame(self.actions,padding=(12,6));foot.pack(fill='x');ttk.Button(foot,text='Áp dụng và lưu card vào project',command=self.apply).pack(side='right');ttk.Button(foot,text='Đóng',command=lambda:app.close_active_editor(self)).pack(side='right',padx=6)
        ttk.Label(foot,text='Changes are saved to the project.',wraplength=320).pack(side='left')
        self.hit.power.trace_add('write',self.preview_row);self.tick.trace_add('write',self.preview_row)
        self.refresh(0)
        self.tree.configure(displaycolumns=('kind','power') if self.draft.mode=='native' else ('tick','kind','power'))
        self.saved_state=self.draft_state()

    def error(self,error):self.app.error(error)

    def entries(self):return self.draft.rows if self.draft.mode=='action' else self.draft.hits()

    def wrap_form_labels(self):
        self.form_canvas.master._layout()

    def ordered_indices(self):
        return sorted(range(len(self.draft.rows)),key=lambda i:self.draft.rows[i]['tick']) if self.draft.mode=='action' else list(range(len(self.entries())))

    def order_tree(self):
        for position,index in enumerate(self.ordered_indices()):
            self.tree.move(str(index),'',position);self.tree.item(str(index),text=str(position+1),values=self.row_values(index))
        self.update_move_buttons()
        self.show_checks()

    def update_move_buttons(self):
        order=self.ordered_indices()
        for direction,button in [(-1,self.move_up),(1,self.move_down)]:
            enabled=False
            if self.draft.mode=='action' and self.selected in order:
                position=order.index(self.selected)+direction
                enabled=0<=position<len(order) and self.draft.rows[order[position]]['tick']==self.draft.rows[self.selected]['tick']
            button.configure(state='normal' if enabled else 'disabled')

    def preview_row(self,*_):
        if hasattr(self,'tick_hint'):self.tick_hint.set(timeline_time(self.tick.get()))
        if self.busy or len(self.active_rows)>1:return
        if self.selected is None or not self.tree.exists(str(self.selected)):return
        values=list(self.row_values(self.selected))
        if self.draft.mode=='native' or self.draft.rows[self.selected]['operation']['op']=='emit_source':
            text=self.hit.power.get().strip()
            values[2]=self.inherited_power_label(self.selected) if not text or text==self.hit.displayed.get('power') else text
        if self.draft.mode=='action':values[0]=timeline_time(self.tick.get())
        self.tree.item(str(self.selected),values=values)

    def row_values(self,index):
        row=self.entries()[index];native=self.draft.mode=='native';op={} if native else row['operation'];hit=row if native else op.get('hit',{})
        if native:
            usage=getattr(self,'native_row_plan',None)
            if usage and index in usage['unused_rows']:
                return index+1,'Không dùng với card gốc này','—'
            family=DONORS[self.draft.native_donor][0]
            label=('Nguồn lăn','Nổ khi nhấn Up')[index] if family=='rolling_nuts' else ('Nhánh đi','Vòng chuyển hướng','Nhánh quay về')[index] if family=='shuriken' else (f'Mũi tên {index+1}' if index<3 else f'Ô nền {index-2}') if family=='skull_arrow' else f'Đoạn đường {index+1}' if family=='dancing_blade' else f'Pha va chạm {index+1}' if family=='kogarashi' else 'Nguồn / pha native'
            if family=='anti_sword_counter':label=('Sword counter: first strike','Sword counter: second strike')[index]
            if family=='trap_counter':label='Trap counterattack'
            if family=='bomblyzer':label=('Rock cubes','Side A objects','Side B objects')[index//2]+f' · {index%2+1} / 2'
            if family=='meteor':label=f'Vị trí mẫu {index+1}'
            if family=='anger_fire':label=f'Anger Fire · {index+1} / 3'
            if family=='meteor_of_crimson':label=f'Crimson Dragon · đợt phun {index+1} / 2'
            if family=='death_scythe':label=('Trước khi mở rộng','Vùng rộng: pha 1','Vùng rộng: pha 2','Vùng rộng: pha 3')[index]
            if family=='thunder':label=f'Ô trước {index//3+1}, cột {index%3+1}'
            if family=='ice_spinning':label=f'Bộ đếm di chuyển còn {12-index}'
            if family=='mummy_hand':label=f'Ô trước {index//3+1}, cột {index%3+1}'
            if family=='flame':label=f'Ô trước {index//3+1}, cột {index%3+1}'
            if family=='mini_grenade' and self.draft.native_donor==275 and usage:
                label=f'Big Grenade · {usage["active_rows"].index(index)+1} / 3'
            if family=='stealth_laser':label=f'Đợt laser {index+1}'
            if family=='mad_vulcan':label=f'Viên đạn {index+1}'
            if family=='smile_coin':label=f'Pha xu: bộ đếm còn {3-index}'
            if family=='heavy_dawn':label='Cú rơi chính (sau vùng Gravity)' if index==17 else f'Vùng Gravity trước cú rơi: nhịp {index+1}'
            if family=='shark_cutter':label=f'Ô phát lưỡi: cột {index%3+1}, xa {index//3+1}'
            if family=='inazuma_head':label='Vụ nổ cuối hành trình'
            if family=='dummy_spider':label=f'Nhện: lượt thử native {index+1}'
            if family=='mu_technology':label=f'Viên đạn Mu {index+1}'
            if family=='spade_magnet':label=f'Đòn Spade {index+1}'
            if family=='diamond_ice':label=f'Đòn Diamond {index+1}'
            if family in ('ox_fire','cygnus_wing'):label=f'Ô nguồn: cột {index%3+1}, hàng {index//3+1}'
            if family=='burai':label=f'Đòn Burai {index+1}'
            if family=='cancer_bubble':label='Đòn Cancer Bubble'
            if family=='b_ice_hammer':label='Đòn B Ice Hammer'
            if family=='strong_swing':label=f'Lượt đánh Strong Swing {index+1}'
            if family=='brachio_wave':label='Nguồn đòn Brachio Wave'
            if family in ('axis_jet','origa_general'):label=f'Ô phát đòn: cột {index%3+1}, hàng {index//3+1}'
            if family=='wolf_forest':label=f'Đòn Wolf Forest {index+1}'
            if family=='acid_ace':label='Nguồn đòn Slash của Acid Ace'
            if family=='libra_balance':label=f"Đợt {index//2+1}: nhánh {'phía trước' if index%2==0 else 'phía sau'}"
            if family=='gemini_spark':label='Đòn điện' if index==0 else 'Đòn Slash'
            if family=='pegasus_magic_gx':label='Đòn Pegasus Magic GX'
            if family=='dragon_sky_gx':label=f'Lượt phát đòn Dragon Sky GX {index+1}'
            if family=='elemental_grenade':label='Vụ nổ grenade'
            if family=='bobo_bomb':label='Vụ nổ (sau đòn Hỏa)'
            if family=='leo_kingdom_gx':label=f'Pha va chạm {index+1} / 12'
            if family=='light_of_saint':label=f'Pha ánh sáng {index+1} / 5'
            if family=='flying_impact':label=f'Bước quét {index+1} / 28'
            if family=='torrent_wave':label=f'Đợt sóng {index//3+1} / 5 · cột {index%3+1} / 3'
            if family=='panel_storm':label=f'Ô phát đòn: cột {index//5+1}, hàng {index%5+1}'
            if family=='radar_missile':label=f'Mục tiêu ưu tiên {index+1} / 3'
            if family=='destroy_missile':label=f'Tên lửa {index+1} / 12'
            if family=='extinction_meteor':label=f'Thiên thạch {index+1} / 21'
            if family=='thousand_kick':label='Cú mở đầu' if index==0 else f'Nhịp đá {index} / 23'
            if family=='vulcan_seed':label=f'Viên {index+1} · đợt {index//3+1}, nhánh {index%3+1}'
            if family=='club_strong':label=('Lốc ưu tiên mục tiêu' if index<8 else f'Lốc từ vị trí chọn {index//8}')+f' · pha {index%8+1} / 8'
            if family=='queen_virgo':label=f'Sóng {index+1}'+(' (theo điều kiện game)' if index>=4 else '')
            if family=='corvus_raven':label=f'Ô phát quạ: cột {index%3+1}, hàng {index//3+1}'
            if family=='heal_wizard':label='Đòn điện của Heal Wizard'
            if family=='phantom_black':label=f'Lượt chém Phantom Black {index+1} / 3'
            if family=='moon_disaster':label=f'Lượt chém Moon Disaster {index+1} / 3'
            if family=='sirius':label=f'Chặng Sirius {index+1} / 8'
            if family=='yeti_blizzard':label=f'Tảng băng Yeti Blizzard {index+1} / 6'
            if family=='condor_geograph':label=f'Lượt đặt Condor Geograph {index+1} / 9'
            if family=='noised_wizard':label='Đòn Noised Wizard'
            if family=='ox_tackle':label='Đòn Ox Tackle'
            if family=='wing_blade':label=('Đòn chính Wing Blade' if index==0 else 'Nguồn gió Wing Blade' if index==1 else f'Lượt bắn phụ {index-1} / 8' if index<10 else 'Đòn bổ nhào Wing Blade')
            if family=='pain_hell_flame':label=f'Lượt thả lửa Pain Hell Flame {index+1} / 12'
            if family=='avalanche_drum':label=f'Avalanche Drum · đợt {index//3+1} / 5 · cột {index%3+1} / 3'
            if family=='gemini_thunder':label=f'Gemini Thunder · nhánh {index+1} / 2'
            if family=='rogue_break':label=f'Rogue Break · nhánh {index+1} / 2'
            if family=='g_meteor_laser':label=f'G Meteor Laser · nguồn {index//14+1} / 4 · lượt {index%14+1} / 14'
            if family=='count_bomb':label='Hit nổ Count Bomb'
            if family=='break_count_bomb':label='Hit nổ Break Count Bomb'
            if family=='snow_ball':label='Snow Ball · hit của bóng tuyết'
            if family=='piranha':
                from native_piranha_source import PAIRS
                (x,y),(sx,sy)=PAIRS[index]
                label=f'Piranha · đích ({x+1},{y+1}) ← ô ({sx+1},{sy+1})'
                if (x,y) in ((1,4),(2,4)):label+=' · chưa kiểm chứng'
            if family=='apollo_flame':label='Nguồn đòn chính Apollo Flame'
            if family=='jack_corvus':label='Nguồn va chạm Queen Ophiuca'
            if family=='gorgon_eye':label='Đòn Gorgon Eye'
            if family=='crown_thunder':label=f'Lượt phát Crown Thunder {index+1}'
            if family=='kesa_pasa':label=f'Lượt phát nguồn đòn {index+1} / 3'
            if family=='grave_joker':label=('Quan tài bay','Quan tài đứng 1','Quan tài đứng 2','Slash khởi tạo')[index]
        else:label=next((k for k,v in OPERATIONS.items() if v==op['op']),op['op'])
        return (index+1 if native else timeline_time(row['tick']),label,
            '—' if not native and op['op']!='emit_source' else self.inherited_power_label(index) if hit.get('power') is None else hit['power'])

    def inherited_power_label(self,index=None):
        value=self.app.power_var.get().strip()
        if self.draft.mode=='native' and type(index) is int and self.app.romdata is not None:
            context=(id(self.app.romdata),self.card_id,self.draft.native_donor,value,
                json.dumps(self.app.project['cards'].get(str(self.card_id),{}),sort_keys=True),
                json.dumps(self.draft.hits()[0],sort_keys=True) if DONORS[self.draft.native_donor][0]=='rolling_nuts' else None)
            if getattr(self,'_power_label_context',None)!=context:
                self._power_label_context=context;self._power_label_rows={}
            if index not in self._power_label_rows:self._power_label_rows[index]=self.inherited_hit(index)
            inherited=self._power_label_rows[index]
            if inherited.get('conditional_source_power'):return inherited['conditional_source_power']
            if inherited.get('power_input_kind') in ('native_fixed_source','parent_source'):return f'Giá trị nguồn {inherited["power"]}'
        return f'Cơ sở {value} · native' if self.draft.mode=='native' and value else 'Theo mẫu nguồn'

    def commit(self):
        if self.selected is None:return
        if len(self.active_rows)>1:
            delta=self.hit.bulk_changes()
            from terrain_editor import merge_terrain
            terrain_delta=self.hit.terrain.bulk_changes() if self.hit.terrain.enabled else {}
            changed=[]
            for index in self.active_rows:
                hit=deepcopy(self.draft.hits()[index] if self.draft.mode=='native' else self.draft.rows[index]['operation']['hit'])
                for key,value in delta.items():
                    if key=='effects':hit.setdefault('effects',{}).update(deepcopy(value))
                    else:hit[key]=deepcopy(value)
                if terrain_delta is None or terrain_delta:
                    hit['terrain']=merge_terrain(hit.get('terrain'),self.inherited_hit(index)['terrain'],terrain_delta)
                validate_hit(hit,allow_terrain=self.hit.terrain.enabled);changed.append((index,hit))
            for index,hit in changed:
                if self.draft.mode=='native':self.draft.hits()[index]=hit
                else:self.draft.rows[index]['operation']['hit']=hit
                self.tree.item(str(index),values=self.row_values(index))
            if self.hit.terrain.enabled:self.hit.terrain.bulk_snapshot=self.hit.terrain.state_value()
            self.hit.bulk_snapshot=self.hit.form_state();return
        if self.draft.mode=='native':
            self.draft.hits()[self.selected]=self.hit.value();self.tree.item(str(self.selected),values=self.row_values(self.selected));return
        row=self.draft.rows[self.selected];op=deepcopy(row['operation']);kind=op['op']
        if kind=='emit_source':
            op.update({key:int(self.params[key].get()) for key in ['forward_tiles','column_offset','lifetime_ticks']});op['hit']=self.hit.value()
        elif kind in ['ordinary_invisible','barrier','gauge_rate','conditional_drain']:
            keys={'ordinary_invisible':['duration_ticks'],'barrier':['kind','strength'],'gauge_rate':['step_per_update'],
                'conditional_drain':['threshold_hp','hp_per_update']}[kind]
            for key in keys:
                text=self.params[key].get().strip()
                if text:op[key]=int(text)
                elif key=='strength':op.pop(key,None)
                else:raise ValueError('Tham số thao tác không được để trống')
        row.update(tick=int(self.tick.get()),operation=op)
        self.order_tree()

    def refresh(self,index=0):
        self.busy=True;self.selected=None;self.active_rows=();self.checked.clear();self.tree.delete(*self.tree.get_children());native=self.draft.mode=='native'
        self.native_row_plan=None
        if native and self.app.romdata is not None:
            from card_details import native_row_usage
            entry={**self.app.project['cards'].get(str(self.card_id),{}),'effect_donor':self.draft.native_donor}
            self.native_row_plan=native_row_usage(self.app.romdata,self.card_id,entry,self.library)
        self.tree.tag_configure('native_unused',foreground='#777777')
        self.current_native.set('')
        if native and self.app.romdata is not None:
            self.current_native.set(f'Mẫu đang dùng: {card_label(self.draft.native_donor)} · damage cơ sở: {self.app.power_var.get()}.\n'
                'Các ô dưới hiện giá trị đã chỉnh hoặc giá trị theo game đã phân tích. Giá trị chưa xác định được ghi rõ; không tự coi là 0.')
        self.native_bar.pack_forget();self.action_bar.pack_forget();(self.native_bar if native else self.action_bar).pack(side='left')
        self.upgrade_backend.pack_forget()
        if self.can_upgrade_backend():self.upgrade_backend.pack(side='left',padx=8)
        self.move_up.configure(state='disabled' if native else 'normal');self.move_down.configure(state='disabled' if native else 'normal')
        self.op_bar.pack_forget();self.param_frame.pack_forget();self.hit.pack_forget()
        self.row_buttons.pack_forget()
        if not native:self.row_buttons.pack(fill='x',pady=6)
        self.tree.configure(displaycolumns=('kind','power') if native else ('tick','kind','power'))
        self.tree.heading('#0',text='Hàng' if native else 'Thứ tự');self.tree.heading('kind',text='Phần đòn đánh' if native else 'Thao tác')
        if native:
            self.hit.pack(fill='both',expand=True);self.add.configure(state='disabled');self.remove.configure(state='disabled')
            name=english_name(self.draft.native_donor)
            self.note.set(f'{name} · ID{self.draft.native_donor}\nHàng là nguồn / pha / vai trò native, không phải số hit chắc chắn trúng.')
            if DONORS[self.draft.native_donor][0]=='thunder':
                self.note.set(self.note.get()+'\nChỉ phát từ ô lỗ phù hợp. Ô không có lỗ được bỏ qua, các hàng sau vẫn giữ nguyên số. Khoảng cách tính từ vị trí dùng card; cột 1–3 cố định trên bàn. Mỗi nguồn giữ một bộ hiệu ứng. Native giới hạn 9 nguồn cùng phe đang tồn tại, nên dùng lặp có thể phát ít hơn 9 nguồn.')
            if DONORS[self.draft.native_donor][0]=='anger_fire':
                self.note.set(self.note.get()+'\nAnger Fire thường phát một đòn. Đỡ đòn thành công bằng khiên Y khi có Anger Fire trong các card đã chọn sẽ cho ba đòn. Mỗi hàng chỉnh riêng một đòn; vị trí và điều kiện phát vẫn theo game.')
            if DONORS[self.draft.native_donor][0]=='rolling_nuts':
                self.note.set(self.note.get()+'\nHàng 0: nguồn lăn. Hàng 1: nguồn nổ khi nhấn Up đúng lúc; giữ Up không tương đương. Để trống hàng nổ kế thừa profile hiện tại của nguồn lăn. Đổi panel vẫn theo xử lý native.')
            if DONORS[self.draft.native_donor][0]=='kogarashi':
                self.note.set(self.note.get()+'\nSáu pha của cùng một nguồn, theo nhịp reset va chạm native. Trượt pha trước không đổi số pha hiện tại. Để trống khôi phục giá trị native, không giữ chỉnh sửa của hàng trước.')
            if DONORS[self.draft.native_donor][0]=='shuriken':
                self.note.set(self.note.get()+'\nBa trạng thái chuyển động native của cùng một nguồn. Một trạng thái có thể không trúng hoặc trúng nhiều lần; các lần đó dùng cùng hàng. Để trống khôi phục native. Bộ đệm va chạm và đường đi được giữ nguyên.')
            if DONORS[self.draft.native_donor][0]=='skull_arrow':
                self.note.set(self.note.get()+'\nBa lượt mũi tên và ba ô nền tương ứng có điều kiện. Hàng theo lượt native, không theo số lần đã trúng; lượt ở ngoài mép bảng có thể bị bỏ qua. Ô nền tạo profile riêng: để trống không kế thừa chỉnh sửa mũi tên.')
            if DONORS[self.draft.native_donor][0]=='dancing_blade':
                self.note.set(self.note.get()+'\nNăm đoạn đường của cùng một nguồn, theo bộ đếm bước native từ 5 đến 1; về 0 thì kết thúc. Trượt đoạn trước không đổi số hàng. Các lần trúng trong cùng đoạn dùng cùng hàng. Để trống khôi phục native; đường đi và bộ đệm va chạm vẫn giữ nguyên.')
            if DONORS[self.draft.native_donor][0]=='meteor':
                self.note.set(self.note.get()+'\nChín vị trí mẫu theo controller native. Vị trí không hợp lệ có thể bị bỏ qua; khi quay lại cùng vị trí thì dùng lại cùng hàng. Để trống dùng profile gốc của controller, không giữ chỉnh sửa của object trước. Object đã phát giữ hiệu ứng khi controller kết thúc. Xử lý panel vẫn theo native.')
            if DONORS[self.draft.native_donor][0]=='death_scythe':
                self.note.set('Death Scythe: chọn phần đòn để chỉnh riêng.\nTrúng lúc còn hẹp thì đòn kết thúc, kể cả sát thương 0. Nếu chưa trúng, vùng đòn mở rộng và đi qua ba pha còn lại.\nMỗi hàng là một pha, không bảo đảm một lần trúng. Để trống dùng lại giá trị gốc của card; không giữ chỉnh sửa ở pha trước. Đường đi và cách mở rộng vẫn theo game.')
        else:
            self.op_bar.pack(fill='x',pady=(0,7));self.param_frame.pack(fill='x',pady=(0,7));self.hit.pack(fill='both',expand=True);self.add.configure(state='normal');self.remove.configure(state='normal');self.note.set('Danh sách chạy từ trên xuống theo thời điểm. Cùng thời điểm: chạy theo số thứ tự; ↑/↓ chỉ đổi các bước cùng lúc. Muốn chạy sớm/muộn hơn, sửa nhịp bắt đầu.\n0 = bắt đầu timeline. Thường khoảng 30 nhịp/giây khi game chạy bình thường; số giây chỉ là ước tính, có thể kéo dài khi game tạm dừng/xử lý hiệu ứng.\nKết thúc timeline không tự xóa đòn hay trạng thái đã tạo. Chúng có thời hạn riêng. Thứ tự tạo đòn không bảo đảm thứ tự trúng.')
        if native and DONORS[self.draft.native_donor][0]=='bomblyzer':
            self.note.set(self.note.get()+'\nSáu hàng theo nhóm object và lượt phát nổ của game; hàng không có object sẽ không tạo đòn. Nhiều vụ nổ có thể cộng damage cùng lúc, nhưng trạng thái vẫn theo ưu tiên của game. Ô tự tạo lấy tâm mỗi vụ nổ làm mốc.')
        if native and DONORS[self.draft.native_donor][0]=='ice_spinning':
            self.note.set(self.note.get()+'\nIce Spinning: hàng 1–12 ứng với bộ đếm di chuyển còn 12→1. Đây không phải số lần đã trúng. Game có thể bỏ qua hàng khi đổi đường đi; mỗi hàng kế thừa riêng giá trị gốc.')
        if native and DONORS[self.draft.native_donor][0]=='mummy_hand':
            self.note.set(self.note.get()+'\nMummy Hand: 6 hàng ứng với 3 cột × 2 ô phía trước nhân vật. Game chỉ tạo nguồn tại ô mục tiêu đủ điều kiện. Hàng là vị trí, không phải số lần trúng; các ô trống không làm đổi thứ tự hàng.')
        if native and DONORS[self.draft.native_donor][0]=='flame':
            self.note.set(self.note.get()+'\nLửa lan: 12 hàng = 3 cột × 4 ô phía trước vị trí bắt đầu dùng card. Mỗi biến thể vẫn lan/phân nhánh theo game; ô không sinh lửa không làm dồn hàng. Đây là vị trí nguồn, không phải số hit đã trúng.')
        if native and DONORS[self.draft.native_donor][0]=='stealth_laser':
            self.note.set(self.note.get()+'\nStealth Laser: 3 hàng theo bộ đếm phát laser còn 3→1 trước mỗi lần tạo nguồn. Không đếm số lần trúng. Để trống từng hàng sẽ kế thừa riêng profile native của đợt đó.')
        if native and DONORS[self.draft.native_donor][0]=='smile_coin':
            self.note.set(self.note.get()+'\nSmile Coin có 4 pha theo bộ đếm native 3→0 trên cùng một object. Trong bài thử mục tiêu cố định, 3 hit dùng các pha còn 2/1/0; hàng đầu là pha ban đầu. Hàng trống kế thừa riêng profile native, không lấy hiệu ứng từ pha trước.')
        if native and DONORS[self.draft.native_donor][0]=='mad_vulcan':
            self.note.set(self.note.get()+'\nMad Vulcan: mỗi hàng là một viên đạn trong loạt 5/8/12/15 viên tùy biến thể. Thứ tự theo bộ đếm phát đạn native, không theo số lần trúng. Để trống từng hàng để giữ giá trị gốc riêng của viên đó.')
        if native and DONORS[self.draft.native_donor][0]=='heavy_dawn':
            self.note.set(self.note.get()+'\nHeavy Dawn: 17 nhịp Gravity xảy ra trước cú rơi chính ở hàng cuối. Native để damage vùng Gravity bằng 0 và truyền Gravity 4 tick; đây vẫn là va chạm có hiệu ứng. Mỗi nhịp có thể chỉnh riêng. Hàng theo bộ đếm chờ và độ cao native, không đếm số hit đã trúng; vùng không tạo được không làm dồn hàng sau.')
        if native and DONORS[self.draft.native_donor][0]=='shark_cutter':
            self.note.set(self.note.get()+'\nShark Cutter: 9 hàng là ô bắt đầu phát lưỡi, 3 cột × 3 khoảng cách phía trước vị trí dùng card. Game chọn bố trí dọc hoặc ngang theo context native và có thể bỏ qua ô. Hàng không phải số lần trúng; mỗi lưỡi giữ hiệu ứng của ô đã phát trong suốt chuyển động. Để trống giữ profile native riêng của nguồn.')
        if native and DONORS[self.draft.native_donor][0]=='inazuma_head':
            self.note.set(self.note.get()+'\nInazuma Head: hàng này chỉnh nguồn nổ được object bay tạo ở cuối hành trình. Di chuyển, chọn điểm nổ và va chạm riêng của object bay vẫn theo game; không biến object bay thành đòn gây damage trực tiếp. Để trống giữ profile native của vụ nổ.')
        if native and DONORS[self.draft.native_donor][0]=='dummy_spider':
            self.note.set(self.note.get()+'\nDummy Spider: controller thử 3 vị trí theo lượt native 1→3. Vị trí không hợp lệ có thể bị bỏ qua, các hàng sau không đổi số. Mỗi nhện giữ hiệu ứng riêng sau khi controller kết thúc. Để trống kế thừa profile native của nhện đó, gồm Confuse nếu có; không lấy chỉnh sửa từ nhện trước. Cấp iframe và xuyên iframe là yêu cầu riêng; native có thể ưu tiên paralysis thay vì cấp iframe. Nhện bị chặn bởi iframe có thể thử trúng lại, nên thứ tự trúng có thể đổi.')
        if native and DONORS[self.draft.native_donor][0]=='mu_technology':
            self.note.set(self.note.get()+'\nMu Technology: 3 hàng ứng với 3 lượt bắn đạn native, không tính các object đi kèm có profile rỗng. Hàng theo bộ đếm thời gian game, không theo số lần tạo thành công hay số hit đã trúng. Để trống giữ tính toán damage và Gravity native riêng của từng viên; cờ cấp iframe của viên cuối có thể khác hai viên đầu.')
        if native and DONORS[self.draft.native_donor][0] in ('spade_magnet','diamond_ice'):
            self.note.set(self.note.get()+'\nSpade có 2 lượt nguồn đòn, Diamond có 3. Game chọn hàng theo động tác hoặc bộ đếm native; đòn tạo thất bại không làm đổi số hàng sau. Để trống giữ tính toán riêng của game, kể cả thay đổi damage theo ngữ cảnh. Một nguồn có thể chạm nhiều lần theo game. Bản custom đã chạy trên ID 151/154; các cấp khác trong nhóm đã đối chiếu tham số, chưa chạy riêng từng ID.')
        if native and DONORS[self.draft.native_donor][0] in ('ox_fire','cygnus_wing'):
            self.note.set(self.note.get()+'\nOx / Cygnus: 15 hàng ứng với 15 ô nguồn (3 cột × 5 hàng), không phải 15 lần trúng. Hiệu ứng gắn với ô game thực sự dùng để phát đòn, không theo thứ tự tạo hay trúng. Hướng phát và co sân có thể đổi các ô được dùng; Cygnus có thể đi qua các ô giữa khi sân bị co. Để trống giữ giá trị riêng của nguồn đòn; chỉnh một hàng không ép game phát thêm đòn tại ô đó.')
        if native and DONORS[self.draft.native_donor][0] in ('burai','cancer_bubble'):
            self.note.set(self.note.get()+'\nBurai: 4 hàng theo bộ đếm đòn của game, không theo số lần trúng hay địa chỉ object. Cancer Bubble: 1 nguồn đòn; để trống giữ Bubble và phép tính damage native. Nếu cùng yêu cầu Bubble và tê liệt, game có thể ưu tiên Bubble. Bản custom đã chạy với ID native 184/339; các cấp khác mới đối chiếu tham số và biên dịch, chưa chạy riêng từng ID.')
        if native and DONORS[self.draft.native_donor][0] in ('b_ice_hammer','strong_swing','brachio_wave'):
            self.note.set(self.note.get()+'\nB Ice Hammer và Brachio Wave: mỗi card có 1 hàng nguồn đòn. Strong Swing: 10 lượt đánh theo bộ đếm của game; số lần trúng còn tùy vị trí và ngữ cảnh. Lượt tạo thất bại không làm dồn hàng sau. Để trống giữ damage và hiệu ứng riêng của game. Chuyển động và chọn vị trí tiếp tục theo game; bảng này chỉnh hiệu ứng của từng nguồn đòn.')
        if native and DONORS[self.draft.native_donor][0] in ('axis_jet','origa_general'):
            self.note.set(self.note.get()+'\nAxis Jet / Origa General: 15 ô là vị trí game yêu cầu phát nguồn đòn, không có nghĩa card đánh 15 lần. Chỉ các ô thực sự được game sử dụng mới có đòn. Hiệu ứng theo ô phát, kể cả khi game tạo hoặc cập nhật object khác thứ tự. Ô bị bỏ qua không làm dồn hàng sau. Chuyển động và các object đi kèm vẫn theo game; để trống giữ tính toán native của từng nguồn.')
        if native and DONORS[self.draft.native_donor][0]=='wolf_forest':
            self.note.set(self.note.get()+'\nWolf Forest: hai hàng ứng với hai pha đòn native. Game chọn hàng từ loại pha, không đếm số lần tạo thành công hay trúng mục tiêu. Để trống giữ hiệu ứng riêng của pha đó; đổi card đang chọn không đổi hàng của đòn đã khởi tạo.')
        if native and DONORS[self.draft.native_donor][0]=='acid_ace':
            self.note.set(self.note.get()+'\nAcid Ace: hàng này chỉnh nguồn đòn Slash. Chuyển động và các object khác vẫn theo game; vai trò của chúng chưa được phân loại đầy đủ. Để trống giữ phép tính damage và hiệu ứng native của nguồn đòn.')
        if native and DONORS[self.draft.native_donor][0]=='libra_balance':
            self.note.set(self.note.get()+'\nLibra Balance: hai đợt, mỗi đợt có hai nhánh phát đòn. Bốn hàng được chọn theo nhịp của game và nhánh phát, không theo số lần tạo thành công hay trúng. Game kiểm tra ô dịch chuyển trước khi đánh; nếu ô không hợp lệ, card có thể kết thúc mà chưa phát đòn. Bảng này giữ điều kiện đó và giữ hệ nguyên tố riêng của từng nhánh khi để trống.')
        if native and DONORS[self.draft.native_donor][0]=='gemini_spark':
            self.note.set(self.note.get()+'\nGemini Spark: hai hàng là hai loại nguồn đòn. Hiệu ứng theo vai trò của đòn, không theo địa chỉ object hay số lần trúng. Để trống giữ damage và hiệu ứng native riêng; đòn Slash giữ tê liệt native. Đổi card đang chọn hoặc mất một lần tạo đòn không làm chuyển hiệu ứng sang hàng khác. Chuyển động, vị trí và điều kiện phát đòn vẫn theo game.')
        if native and DONORS[self.draft.native_donor][0]=='bobo_bomb':
            self.note.set('Kilo Bomb: một hàng chỉnh vụ nổ sau khi được đòn Hỏa kích hoạt. Khi bom đang chờ, dữ liệu va chạm vẫn theo game; không áp dụng chỉnh sửa đòn nổ vào giai đoạn này.\nCard Hỏa dùng sau đó chỉ kích bom; vụ nổ vẫn giữ cấu hình của Kilo Bomb. Để trống dùng lại hiệu ứng native của vụ nổ. Số mục tiêu trúng tùy vị trí và ngữ cảnh.')
        if native and DONORS[self.draft.native_donor][0]=='leo_kingdom_gx':
            self.note.set('Leo Kingdom GX: 12 hàng là 12 pha reset va chạm của cùng một nguồn đòn. Game chọn pha bằng bộ đếm riêng; né một pha không làm dồn hiệu ứng sang pha sau.\nĐể trống dùng lại giá trị native của pha đó. Damage, hệ và trạng thái của hàng trước không truyền sang hàng để trống. Chuyển động, object đi kèm và điều kiện trúng vẫn theo game; 12 hàng không bảo đảm 12 lần trúng.')
        if native and DONORS[self.draft.native_donor][0] in ('flying_impact','torrent_wave','light_of_saint'):
            family=DONORS[self.draft.native_donor][0]
            description={'flying_impact':'Flying Impact: 28 bước quét theo vị trí của game. Mỗi bước giữ cấu hình riêng, kể cả bước không trúng mục tiêu.',
                'torrent_wave':'Torrent Wave: 5 đợt sóng, mỗi đợt 3 cột. Mỗi hàng theo đúng đợt và cột; thứ tự tạo sóng hoặc sóng bị bỏ qua không làm dồn hàng.',
                'light_of_saint':'Light of Saint: 5 pha va chạm của cùng một nguồn đòn, chọn bằng bộ đếm của game. Né một pha không làm chuyển hiệu ứng sang pha sau.'}[family]
            self.note.set(description+'\nChỉnh riêng damage, hệ, trạng thái và tạo ô cho từng hàng, hoặc chọn nhiều hàng để sửa chung. Để trống giữ đầu vào riêng của game. Số hàng không bảo đảm số lần trúng; vị trí và chuyển động vẫn theo game.')
        if native and DONORS[self.draft.native_donor][0]=='radar_missile':
            self.note.set('Radar Missile: mỗi hàng ứng với một mục tiêu trong danh sách đã được game chọn và sắp xếp, tối đa ba mục tiêu. Mục tiêu cùng nhóm khoảng cách có thể được bắn trong cùng nhịp.\nChỉ hàng có mục tiêu thực sự mới được dùng; không ép ba tên lửa hay ba lần trúng. Để trống giữ giá trị native của từng nguồn. Cách tìm mục tiêu và đường bay vẫn theo game.')
        if native and DONORS[self.draft.native_donor][0]=='panel_storm':
            kind={229:'cỏ',230:'băng',231:'độc'}[self.draft.native_donor]
            self.note.set(f'Storm lấy đòn từ các ô {kind} đang có trên sân. Mỗi hàng chỉnh đòn phát từ đúng ô ghi trên hàng, kể cả khi game đổi thứ tự quét hoặc bỏ qua ô đó.\nÔ đã bị xóa, không phù hợp hoặc không tạo được đòn sẽ không chuyển cấu hình sang ô khác. Chỉnh riêng damage, hệ, trạng thái và tạo ô khi đánh; để trống giữ đầu vào của game. Nếu tạo lại ô phù hợp, game có thể tiếp tục lấy đòn từ ô ấy. 15 hàng là 15 vị trí nguồn, không phải số hit cố định.')
        if native and DONORS[self.draft.native_donor][0]=='destroy_missile':
            self.note.set('Destroy Missile: 12 hàng theo 12 lượt bắn của game. Lượt bị bỏ qua, tạo đạn thất bại hoặc bắn trượt không làm dồn hàng sau lên trước.\nMỗi nguồn có damage, hệ và trạng thái riêng; để trống giữ giá trị native. Chọn mục tiêu, đường bay và các xử lý khác vẫn theo game. 12 lượt bắn không bảo đảm 12 lần trúng.')
        if native and DONORS[self.draft.native_donor][0]=='extinction_meteor':
            self.note.set('Extinction Meteor: 21 hàng theo 21 lượt phát thiên thạch của game. Chỉ đòn thực sự va chạm mới có thể trúng; hàng không được chọn theo số lần trúng hoặc số lần tạo thành công.\nĐể trống giữ damage, hệ và trạng thái native của nguồn đó. Vị trí rơi và các xử lý khác vẫn theo game; 21 hàng không bảo đảm 21 lần trúng.')
        if native and DONORS[self.draft.native_donor][0]=='thousand_kick':
            self.note.set('Thousand Kick: một hàng cho cú mở đầu và 23 hàng cho nhịp đá của pha chính. Hàng được chọn theo pha và đồng hồ của game, không đếm số lần trúng hay số lần tạo đòn thành công.\nĐể trống giữ giá trị native riêng của nguồn đó. Cú bị trượt hoặc bị bỏ qua không làm dồn hiệu ứng sang cú sau. Nguồn va chạm cùng nhịp vẫn theo thứ tự và ưu tiên trạng thái của game. Vị trí đánh, chuyển động và điều kiện kết thúc vẫn theo game; 24 hàng không bảo đảm 24 lần trúng.')
        if native and DONORS[self.draft.native_donor][0]=='queen_virgo':
            self.note.set('Queen Virgo: mỗi hàng chỉnh một nguồn sóng, không đếm số lần trúng. Thường có bốn sóng; khi bộ quét Custom nhận diện cả Queen Virgo và Corvus Raven, game tạo sáu sóng và dùng thêm hai hàng cuối.\nĐể trống giữ giá trị từng nguồn. Hướng đi, thời điểm và điều kiện tạo sóng vẫn theo game; không bảo đảm mọi sóng đều trúng.')
        if native and DONORS[self.draft.native_donor][0]=='vulcan_seed':
            self.note.set('Vulcan Seed: ba đợt, mỗi đợt có ba viên theo ba nhánh cột. Các viên cùng nhánh là 1/4/7, 2/5/8 và 3/6/9. Mỗi hàng chỉnh riêng một viên theo thứ tự game tạo đạn.\nĐạn trượt hoặc bị bỏ qua không làm dồn hàng. Để trống giữ giá trị native. Tạo nhấp nháy, xuyên nhấp nháy và gây khựng là các lựa chọn độc lập; bảo vệ và trạng thái hiện có của mục tiêu vẫn do game xét.')
        if native and DONORS[self.draft.native_donor][0]=='club_strong':
            self.note.set('Club Strong: bốn nhóm vai trò có thể xuất hiện, mỗi nhóm có tám pha va chạm. Game thường tạo tối đa ba lốc: một lốc ưu tiên mục tiêu nếu phù hợp, rồi các lốc ở vị trí game chọn. Khi không có mục tiêu ưu tiên, nhóm vị trí chọn 3 có thể được dùng.\nChỉ nhóm thực sự được tạo mới nhận cấu hình. Pha theo bộ đếm va chạm của từng lốc; đòn trượt hoặc bị bỏ qua không làm dồn hàng. Để trống giữ giá trị native, gồm yêu cầu Lú lẫn 60. Vị trí, hướng và cách chọn mục tiêu vẫn theo game; 32 hàng không đồng nghĩa 32 lần trúng.')
        if native and DONORS[self.draft.native_donor][0]=='corvus_raven':
            self.note.set('Corvus Raven: mỗi hàng ứng với ô phát quạ do game chọn lúc tạo đòn. Khi bộ quét Custom nhận diện cả Corvus Raven và Queen Virgo, game lặp hai lượt; cùng ô phát dùng lại cùng hàng, không phải một hàng mới cho mỗi lần trúng.\nGame đặt Lực hút 30 sau bước tạo nguồn. Để trống giữ giá trị đó; nhập giá trị riêng áp dụng sau khởi tạo. Chỉ ô thực sự được chọn mới dùng hàng tương ứng; vị trí và hướng bay vẫn theo game.')
        if native and DONORS[self.draft.native_donor][0]=='sirius':
            self.note.set('Sirius: tám hàng theo tám chặng di chuyển của cùng một nguồn đòn. Game chọn chặng bằng tiến trình chuyển động; số lần trúng không đổi thứ tự hàng. Để trống giữ giá trị native của chặng đó; chỉnh sửa ở chặng trước không truyền sang hàng để trống.\nVị trí, tốc độ, thay đổi ô sân và điều kiện trúng vẫn theo game. Tám chặng không bảo đảm tám lần trúng.')
        if native and DONORS[self.draft.native_donor][0]=='yeti_blizzard':
            self.note.set('Yeti Blizzard: sáu hàng theo sáu lượt thả băng của game. Bỏ lỡ hoặc không tạo được một tảng băng không làm dồn hàng. Vị trí thả phụ thuộc ô sân hợp lệ và lựa chọn của game.\nYeti cần ô phía trước hợp lệ để xuất hiện. Nếu ô đó đang là hố, chẳng hạn sau Sirius, game sẽ hủy việc gọi Yeti; khi ô hồi phục thì có thể gọi lại. Để trống giữ damage, hệ và hiệu ứng native của từng nguồn đòn.')
        if native and DONORS[self.draft.native_donor][0]=='condor_geograph':
            self.note.set('Condor Geograph: chín hàng theo chín lượt đặt nguồn đòn của game. Lượt có vị trí nằm ngoài sân vẫn giữ số; hiệu ứng không chuyển sang lượt kế tiếp.\nĐể trống dùng lại giá trị native. Vị trí, gió và điều kiện trúng vẫn theo game; chín hàng không bảo đảm chín lần trúng.')
        if native and DONORS[self.draft.native_donor][0]=='wing_blade':
            self.note.set('Wing Blade: trạng thái nhân vật quyết định nhánh đánh. Hai hàng đầu chỉnh đòn chính và nguồn gió; tám hàng tiếp theo chỉnh tám lượt bắn phụ; hàng cuối chỉnh đòn bổ nhào. Chỉ những phần game thực sự tạo mới dùng cấu hình.\nPhần đuôi của một lượt bắn dùng cùng cấu hình với lượt đó. Trượt hoặc không tạo được đòn không làm dồn hàng. Để trống giữ giá trị riêng của nguồn, gồm đầu vào 20 của đạn phụ và 150 của đòn bổ nhào. Vị trí, chuyển động và cách chọn nhánh vẫn theo game.')
        if native and DONORS[self.draft.native_donor][0]=='pain_hell_flame':
            self.note.set('Pain Hell Flame: 12 hàng theo 12 lượt game chọn vị trí rồi thả lửa. Không tạo được đòn hoặc đòn trượt vẫn giữ số lượt, không dồn cấu hình sang hàng khác.\nMỗi hàng chỉnh riêng damage, hệ, thuộc tính và trạng thái. Để trống dùng lại đầu vào của game. Vị trí và đường rơi vẫn theo game; 12 hàng không bảo đảm 12 lần trúng.')
        if native and DONORS[self.draft.native_donor][0]=='g_meteor_laser':
            self.note.set('G Meteor Laser: bốn nguồn đòn theo thứ tự phát của game, mỗi nguồn có 14 lượt gây damage. Mỗi nhóm 14 hàng chỉnh riêng một nguồn. Đòn trượt hoặc nguồn không tạo được không làm dồn hàng.\nĐể trống dùng lại giá trị riêng của game cho lượt đó. Vị trí, thời điểm và reset va chạm vẫn theo game; 56 hàng không có nghĩa là một mục tiêu luôn trúng 56 lần.')
        if native and DONORS[self.draft.native_donor][0] in ('count_bomb','break_count_bomb'):
            self.note.set('Hàng này chỉnh hit nổ của bom: damage, hệ, thuộc tính và trạng thái khi trúng. Dữ liệu bom đang chờ, bộ đếm và cách chọn vị trí vẫn theo game.\nCount Bomb và Break Count Bomb giữ hai loại native riêng. Các xử lý phụ của Break Count Bomb vẫn theo game; hàng này chỉ chỉnh đòn nổ. Để trống dùng lại đầu vào native, chỉ xem không ghi đè.')
        if native and DONORS[self.draft.native_donor][0]=='snow_ball':
            self.note.set('Chỉnh damage đầu vào, hệ, thuộc tính và trạng thái của bóng tuyết. Cách lăn, thời gian tồn tại và tương tác với vật thể vẫn theo game.\nKhi cuốn vật thể, game có thể tăng damage và thêm thuộc tính Break sau đó. Giá trị ở đây là trước các thay đổi theo ngữ cảnh ấy. Để trống dùng đầu vào native; chỉ xem không ghi đè.')
        if native and DONORS[self.draft.native_donor][0]=='piranha':
            self.note.set('Mỗi hàng chỉnh cá xuất hiện ở một ô quanh ô mục tiêu. Tọa độ ghi (cột, hàng), bắt đầu từ 1. Game tự chọn và xáo thứ tự các ô; cá không xuất hiện hoặc đánh trượt không làm chuyển hiệu ứng sang hàng khác.\n68 cặp ô đã được kiểm chứng va chạm. Tám cặp có đích (2,5) hoặc (3,5) chưa được kiểm chứng: đường quét mục tiêu của game bỏ qua các ô đó trong bối cảnh đã thử. Các hàng này được đánh dấu riêng. Để trống giữ đầu vào của game; chỉ xem không ghi đè.')
        if native and DONORS[self.draft.native_donor][0]=='avalanche_drum':
            self.note.set('Avalanche Drum: 5 đợt, mỗi đợt 3 cột. Mỗi hàng chỉnh riêng một đợt và cột; đòn trượt hoặc không tạo được nguồn không làm dồn hiệu ứng sang hàng sau. Một mục tiêu đứng yên thường chỉ gặp đòn trên cột của mình.\nCard gốc có yêu cầu đóng băng 60 lượt cập nhật trạng thái của game. Để trống giữ hiệu ứng đó. Nếu thêm trạng thái khác, game vẫn xử lý ưu tiên giữa các trạng thái; thêm tê liệt không tự tắt đóng băng. Chỉ xem không ghi đè.')
        if native and DONORS[self.draft.native_donor][0] in ('gemini_thunder','rogue_break'):
            self.note.set('Hai hàng chỉnh riêng hai nhánh đánh của card. Game chọn nhánh theo vị trí mục tiêu; một mục tiêu không nhất thiết trúng cả hai. Đòn trượt hoặc không tạo được nguồn không làm chuyển hiệu ứng sang nhánh kia.\nGiá trị để trống giữ hiệu ứng của chính nhánh đó. Gemini Thunder có tê liệt gốc 75; hai nhánh Rogue Break có cờ Break khác nhau. Chỉ xem không ghi đè.')
        for i,row in enumerate(self.entries()):
            unused=self.native_row_plan and i in self.native_row_plan['unused_rows']
            self.tree.insert('','end',iid=str(i),values=self.row_values(i),tags=('native_unused',) if unused else ())
        if self.native_row_plan:
            self.note.set(self.note.get()+'\nCác dòng xám không được card gốc này sử dụng. Sửa tất cả chỉ chọn các dòng có tác dụng; dữ liệu cũ vẫn được giữ.')
        self.order_tree()
        self.show_checks()
        self.busy=False
        if self.entries():self.tree.selection_set(str(min(index,len(self.entries())-1)));self.select_row()

    def select_row(self,event=None):
        if self.busy or not self.tree.selection():return
        index=int(self.tree.selection()[0])
        eligible=set(self.hit_indices());group=tuple(sorted((self.checked or set(map(int,self.tree.selection())))&eligible))
        if self.draft.mode=='native' and index not in eligible:
            index=group[0] if group else min(eligible);self.tree.selection_set(str(index))
            if not group:group=(index,)
        if group and index not in group:index=group[0]
        if index==self.selected and group==self.active_rows:return
        try:self.commit()
        except (ValueError,KeyError) as e:
            self.error(e);self.tree.selection_set(str(self.selected));return
        self.selected=index
        self.active_rows=group
        self.bulk_hint.set(f'Đang sửa {len(group)} hit. Chỉ ô thay đổi áp dụng cho tất cả; ô khác nhau để trống giữ từng hit.' if len(group)>1 else 'Tick ô đầu hàng hoặc dùng Ctrl / Shift để sửa nhiều hit.')
        self.update_move_buttons()
        if len(group)>1:
            if self.draft.mode=='action':
                self.op_bar.pack_forget();self.param_frame.pack_forget();self.hit.pack(fill='both',expand=True)
            self.hit.load_many([self.draft.hits()[i] if self.draft.mode=='native' else self.draft.rows[i]['operation']['hit'] for i in group],[self.inherited_hit(i) for i in group]);return
        if self.draft.mode=='native':
            inherited=self.inherited_hit(index) if self.app.romdata else None
            self.hit.load(self.draft.hits()[index],inherited)
            self.tree.item(str(index),values=self.row_values(index));return
        row=self.draft.rows[index];op=row['operation'];self.tick.set(str(row['tick']));self.kind.set(next((k for k,v in OPERATIONS.items() if v==op['op']),op['op']))
        self.load_parameters(op)

    def inherited_hit(self,index):
        if self.draft.mode!='native' or self.app.romdata is None:return {}
        from card_details import native_hit_values
        entry={**self.app.project['cards'].get(str(self.card_id),{}),'effect_donor':self.draft.native_donor,'damage':int(self.app.power_var.get())}
        entry['advanced']=dict(status=SOURCE_STATUS,family=DONORS[self.draft.native_donor][0],
            multi_hit=dict(hits=self.draft.hits()))
        return native_hit_values(self.app.romdata,self.card_id,entry,self.library,source_row=index)

    def hit_indices(self):
        if self.draft.mode=='native':
            usage=getattr(self,'native_row_plan',None)
            return usage['active_rows'] if usage else range(len(self.entries()))
        return [i for i,r in enumerate(self.draft.rows) if r['operation']['op']=='emit_source']

    def show_checks(self):
        eligible=set(self.hit_indices())
        for i in range(len(self.entries())):self.tree.item(str(i),text=('☑' if i in self.checked else '☐') if i in eligible else '—')

    def check_row(self,event):
        row=self.tree.identify_row(event.y)
        if not row or self.tree.identify_column(event.x)!='#0' or int(row) not in self.hit_indices():return
        try:self.commit()
        except ValueError as e:self.error(e);return 'break'
        index=int(row)
        if index in self.checked:self.checked.remove(index)
        else:self.checked.add(index)
        self.show_checks();self.tree.selection_set(row);self.select_row();return 'break'

    def check_all_hits(self):
        try:self.commit()
        except ValueError as e:self.error(e);return
        self.checked=set(self.hit_indices());self.show_checks()
        if self.checked:self.tree.selection_set(str(min(self.checked)));self.select_row()

    def clear_checked(self):
        try:self.commit()
        except ValueError as e:self.error(e);return
        self.checked.clear();self.show_checks()
        index=self.selected;self.selected=None;self.active_rows=()
        if index is not None:self.tree.selection_set(str(index));self.select_row()

    def load_parameters(self,op):
        for widget in self.param_frame.winfo_children():widget.destroy()
        names={'emit_source':[('forward_tiles','Ô phía trước (0–4)'),('column_offset','Lệch cột (−2…2)'),('lifetime_ticks','Tồn tại bao lâu (nhịp object)')],
            'ordinary_invisible':[('duration_ticks','Thời lượng bảo vệ (nhịp trạng thái)')],'barrier':[('kind','Loại lá chắn (0–2)'),('strength','Độ bền (trống = giữ mẫu gốc)')],
            'gauge_rate':[('step_per_update','Bước gauge (0–16384)')],
            'conditional_drain':[('threshold_hp','Ngưỡng HP mục tiêu (0–1000)'),('hp_per_update','HP mỗi lần cập nhật object (1–1000)')]}.get(op['op'],[])
        for i,(key,label) in enumerate(names):
            self.params[key].set(str(op[key]) if key in op else '')
            ttk.Label(self.param_frame,text=label).grid(row=i,column=0,sticky='w',pady=3);ttk.Entry(self.param_frame,textvariable=self.params[key],width=10).grid(row=i,column=1,sticky='w',padx=8)
        self.hit.pack_forget()
        if op['op']=='emit_source':self.hit.pack(fill='both',expand=True);self.hit.load(op['hit'])
        if op['op']=='conditional_drain':
            ttk.Label(self.param_frame,text='Chọn mục tiêu còn sống có HP ≤ ngưỡng khi bắt đầu. 0 không chọn mục tiêu.\nSau thời gian chuẩn bị native, hút HP theo từng lần cập nhật object; hiệu ứng tiếp tục sau khi action kết thúc.\nĐiều kiện bảo vệ native vẫn áp dụng. Thao tác này không dùng các ô damage / trạng thái của nguồn va chạm.',wraplength=560).grid(row=len(names),column=0,columnspan=2,sticky='w',pady=(8,0))

    def change_mode(self,event=None):
        try:self.commit()
        except ValueError as e:self.error(e);self.mode_var.set(MODE_ACTION if self.draft.mode=='action' else MODE_NATIVE);return
        self.draft.mode='action' if self.mode_var.get()==MODE_ACTION else 'native';self.refresh()

    def change_donor(self,event=None):
        try:self.commit()
        except ValueError as e:self.error(e);self.donor_var.set(str(self.draft.native_donor));return
        self.draft.native_donor=int(self.donor_var.get());self.donor_choice_var.set(card_label(self.draft.native_donor));self.refresh()

    def choose_donor_label(self,event=None):
        self.donor_var.set(str(int(self.donor_choice_var.get().split(' — ',1)[0])));self.change_donor()

    def change_operation(self,event=None):
        if self.selected is None:return
        kind=self.operations[self.kind.get()];self.draft.rows[self.selected]['operation']=default_operation(kind);self.load_parameters(self.draft.rows[self.selected]['operation'])
        self.preview_row()

    def add_row(self):
        try:self.commit()
        except ValueError as e:return self.error(e)
        tick=max([r['tick'] for r in self.draft.rows],default=-3)+3;self.draft.rows.append(dict(tick=tick,operation=default_operation()))
        self.finish.set(str(max(int(self.finish.get()),tick+3)));self.refresh(len(self.draft.rows)-1)

    def remove_row(self):
        if self.selected is None:return
        index=self.selected;self.draft.rows.pop(index);self.refresh(max(0,index-1))

    def move_row(self,direction):
        if self.draft.mode!='action' or self.selected is None:return
        try:self.commit()
        except ValueError as e:return self.error(e)
        index=self.selected;order=self.ordered_indices();position=order.index(index)+direction
        if 0<=position<len(order):
            other=order[position]
            if self.draft.rows[index]['tick']!=self.draft.rows[other]['tick']:return
            self.draft.rows[index],self.draft.rows[other]=self.draft.rows[other],self.draft.rows[index];self.refresh(other)

    def can_upgrade_backend(self):
        from native_type95_source import DEFINITIONS
        old=self.loaded_advanced
        try:self.library.component('object.source.scene_player_identity')
        except KeyError:return False
        return (self.draft.mode=='native' and DONORS[self.draft.native_donor][0] in DEFINITIONS
            and old.get('status')==SOURCE_STATUS and old.get('source_identity')=='captured_factory'
            and old.get('family')==DONORS[self.draft.native_donor][0] and 'owner_scope' not in old)

    def apply(self,*,upgrade_backend=False):
        try:
            self.commit()
            if upgrade_backend and not self.can_upgrade_backend():raise ValueError('This summon backend does not need an update.')
            if self.app.romdata is None:raise ValueError('Mở ROM BA trong cửa sổ chính trước khi áp dụng vào card. Bản nháp ở đây vẫn được giữ.')
            from editor_core import verify_rom
            if ('RJ' if verify_rom(self.app.romdata)=='CRRJ' else 'BA')!=self.draft.variant:raise ValueError('Select the card again after changing ROM variants.')
            if int(self.app.id_var.get())!=self.card_id:raise ValueError('Card ID trong cửa sổ chính đã đổi. Mở lại trình soạn cho card đó.')
            if not upgrade_backend and (self.draft.mode=='native' or self.loaded_advanced) and not self.is_dirty():return True
            self.draft.finish_tick=int(self.finish.get());self.draft.template=int(self.template.get()) if self.template.get().strip() else None
            candidate=deepcopy(self.app.project)
            if candidate.get('native_composite') is not None or candidate.get('action_plan') is not None:
                if not self.replace_legacy.get():raise ValueError('Project đang bật chuỗi cũ. Đánh dấu thay cấu hình chuỗi cũ nếu bạn muốn dùng hành vi đang soạn.')
                candidate.pop('native_composite',None);candidate.pop('action_plan',None)
            result,_=self.draft.prepare(self.library,candidate,self.card_id);entry=result['cards'][str(self.card_id)]
            old_project=self.app.project;old_text=self.app.advanced.get('1.0','end-1c');old_donor=self.app.donor_var.get()
            self.app.advanced.configure(state='normal');self.app.advanced.delete('1.0','end');self.app.advanced.insert('1.0',json.dumps(entry['advanced'],ensure_ascii=False,indent=2))
            self.app.donor_var.set('' if entry.get('effect_donor') is None else str(entry['effect_donor']));self.app.project=candidate
            if not self.app.stage_card():
                self.app.project=old_project;self.app.advanced.delete('1.0','end');self.app.advanced.insert('1.0',old_text);self.app.donor_var.set(old_donor);return
            self.app.sync_native_controls();self.app.sync_pipeline_controls();self.app.tabs.select(self)
            self.saved_state=self.draft_state()
            self.loaded_advanced=deepcopy(entry['advanced']);self.upgrade_backend.pack_forget()
            self.app.info(f'Đã lưu hiệu ứng ID{self.card_id} vào project trong bộ nhớ. Có thể tiếp tục sửa hoặc chọn card khác.');return True
        except (ValueError,KeyError) as e:self.error(e)

    def draft_state(self):
        return json.dumps(dict(mode=self.draft.mode,donor=self.draft.native_donor,entries=self.entries(),finish=self.finish.get(),template=self.template.get()),sort_keys=True)

    def is_dirty(self):
        self.commit();return self.draft_state()!=self.saved_state
