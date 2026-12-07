#!/usr/bin/env python3
"""SF3 CardStudio: damage, bounded native effects and inline editing forms."""
from __future__ import annotations
import base64, json, sys, traceback
from copy import deepcopy
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from m23_gui import render_m23_tab
from editor_core import empty_project, read_card, patch_rom, build_files, codec, effect_catalog
from editor_core import decode_indexed_png, CardArchive, sha, verify_rom, validate_project, prepare_rom
from managed_rom import load_managed, write_same_path, restore_original
from folder_cheats import generate_trial_code, make_instructions
from interaction_gui import render_interaction_tab
from card_names import card_label
from card_types import CLASS_LABELS,ELEMENT_LABELS,effective_type,effective_card_attributes
from ui_i18n import install, saved_language, set_language, LANGUAGES, report_text
from editor_navigation import ProjectSession

AUTHOR_CREDIT='UltimateArmorRockManX'

def new_editor_project():
    project=empty_project();project['empty_custom_slot']=True;return project

class CardStudio(ProjectSession,tk.Tk):
    def __init__(self):
        from ui_layout import enable_dpi_awareness
        enable_dpi_awareness()
        super().__init__()
        install(saved_language())
        style=ttk.Style(self)
        if 'vista' in style.theme_names():style.theme_use('vista')
        style.configure('TButton',padding=(9,5))
        style.configure('.',font=('Segoe UI',9))
        style.configure('TNotebook.Tab',padding=(12,6))
        style.configure('Treeview',rowheight=25)
        self.title('SF3 CardStudio 0.3')
        from ui_layout import fit_window,install_scrolling
        fit_window(self);install_scrolling(self)
        self.option_add('*Font',('Segoe UI',9))
        self.rompath=None;self.romdata=None;self.project=new_editor_project();self.baseline_path=None
        self.loaded_card_id=None
        self.rom_editable=True
        self.projectpath=None;self.art_png=None;self.thumb=None;self.disk_sha=None;self.source_kind=None
        self.id_var=tk.StringVar(value='399');self.name_var=tk.StringVar()
        self.card_choice_var=tk.StringVar(value=card_label(399))
        self.card_labels=[card_label(i) for i in range(1,407)]
        self.power_var=tk.StringVar();self.donor_var=tk.StringVar();self.art_var=tk.StringVar(value='Chưa chọn PNG')
        self.card_class_var=tk.StringVar(value='Standard');self.white_card_var=tk.BooleanVar(value=False)
        self.element_var=tk.StringVar(value=ELEMENT_LABELS['none'])
        self.card_attribute_vars={key:tk.BooleanVar(value=False) for key in ('sword','wind','break')}
        self.rom_var=tk.StringVar(value='ROM: chưa nạp. Có thể mở file .nds bất kỳ để nhận diện.')
        self.status_var=tk.StringVar(value='Sẵn sàng. Mở ROM để bắt đầu.')
        self.notice_var=tk.StringVar()
        self.localization_var=tk.BooleanVar(value=False)
        self.rom_language_var=tk.StringVar(value='original')
        self.ui_language_var=tk.StringVar(value=LANGUAGES[saved_language()])
        self.library_version_var=tk.StringVar(value='Đang nạp thư viện hiệu ứng…')
        self.edit_status_var=tk.StringVar()
        self.experimental_var=tk.BooleanVar(value=False)
        self.advanced_tools_var=tk.BooleanVar(value=False)
        self.trial_card_var=tk.StringVar(value='400')
        self.trial_choice_var=tk.StringVar(value=card_label(400))
        self.trial_count_var=tk.StringVar(value='1')
        self.trial_folder_var=tk.StringVar(value='1')
        self.trial_start_var=tk.StringVar(value='1')
        self.trial_generated=None
        self.m22_cards=[];self.m22_motions=[];self.m22_models=[]
        self._render();self._set_fields(False)
        self.reset_edit_session();self.update_edit_status()
        self.protocol('WM_DELETE_WINDOW',self.request_close)
        self.status_var.set('Sẵn sàng. Mở ROM để bắt đầu.')
        self.bind('<Control-o>',lambda _:self.open_rom())
        self.bind('<Control-s>',lambda _:self.save_project())
        self.bind('<Control-e>',lambda _:self.open_effect_editor())

    def _render(self):
        outer=ttk.Frame(self,padding=8);outer.pack(fill='both',expand=True)
        head=ttk.Frame(outer);head.pack(fill='x')
        ttk.Button(head,text='Mở ROM .nds...',command=self.open_rom).pack(side='left')
        ttk.Button(head,text='Mở project...',command=self.open_project).pack(side='left',padx=5)
        ttk.Button(head,text='Lưu project...',command=self.save_project).pack(side='left',padx=5)
        ttk.Button(head,text='Xuất ROM / BPS...',command=self.export_rom).pack(side='right')
        tools=ttk.Menubutton(head,text='Công cụ ▾');tools.pack(side='right',padx=5)
        language_line=ttk.Frame(outer);language_line.pack(fill='x',pady=(6,0))
        ttk.Label(language_line,text='Language').pack(side='left')
        language_box=ttk.Combobox(language_line,textvariable=self.ui_language_var,
            values=list(LANGUAGES.values()),state='readonly',width=15)
        language_box.pack(side='left',padx=(7,20))
        language_box.bind('<<ComboboxSelected>>',self.change_ui_language)
        ttk.Label(language_line,text='ROM text').pack(side='left')
        self.rom_language_labels={'original':'Original (Japanese)','en':'English','vi':'Vietnamese (ASCII)'}
        self.rom_language_choice=tk.StringVar(value=self.rom_language_labels['original'])
        rom_language_box=ttk.Combobox(language_line,textvariable=self.rom_language_choice,
            values=list(self.rom_language_labels.values()),state='readonly',width=21)
        rom_language_box.pack(side='left',padx=7)
        rom_language_box.bind('<<ComboboxSelected>>',self.change_rom_language)
        self.tools_menu=tk.Menu(tools,tearoff=False);tools.configure(menu=self.tools_menu)
        self.tools_menu.add_command(label='Lưu đè ROM đang mở…',command=self.overwrite_rom)
        self.tools_menu.add_command(label='Khôi phục ROM từ backup…',command=self.restore_rom)
        self.tools_menu.add_separator()
        self.tools_menu.add_command(label='Danh sách card đã sửa…',command=self.choose_card)
        self.tools_menu.add_command(label='Save project as...',command=lambda:self.save_project(save_as=True))
        self.tools_menu.add_checkbutton(label='Cho phép ID398, 400–406 (thử nghiệm)',variable=self.experimental_var,command=self.toggle_experimental)
        self.tools_menu.add_checkbutton(label='Hiện công cụ nghiên cứu cũ',variable=self.advanced_tools_var,command=self.toggle_advanced_tools)
        self.tools_menu.add_separator()
        self.tools_menu.add_command(label='Phiên bản và vị trí ứng dụng',command=self.show_app_location)
        ttk.Label(language_line,textvariable=self.rom_var,foreground='#345',width=38,anchor='e').pack(side='right',fill='x',expand=True)
        nav=ttk.Frame(outer);nav.pack(fill='x',pady=4)
        ttk.Label(nav,text='Tìm card / ID').pack(side='left')
        self.card_choice=ttk.Combobox(nav,textvariable=self.card_choice_var,values=self.card_labels,width=26)
        self.card_choice.pack(side='left',padx=7,fill='x',expand=True)
        self.card_choice.bind('<<ComboboxSelected>>',self.choose_card_label)
        self.card_choice.bind('<Return>',self.choose_card_label)
        self.card_choice.bind('<KeyRelease>',self.filter_card_labels)
        ttk.Button(nav,text='New card (399)',command=self.create_custom_card).pack(side='right')
        effect_bar=nav
        ttk.Button(effect_bar,text='Edit effects',command=self.open_effect_editor).pack(side='left')
        extra=ttk.Menubutton(effect_bar,text='More',width=7);extra.pack(side='left',padx=6)
        menu=tk.Menu(extra,tearoff=False);extra.configure(menu=menu)
        menu.add_command(label='Hồi HP',command=self.open_recovery_editor)
        menu.add_command(label='Hỗ trợ / thay đổi ô sân',command=self.open_support_editor)
        menu.add_command(label='Tăng sức mạnh card đã chọn trước',command=self.open_selected_modifier_editor)
        self.notice_label=ttk.Label(outer,textvariable=self.notice_var,foreground='#a12828',wraplength=1050)
        self.tabs=ttk.Notebook(outer);self.tabs.pack(fill='both',expand=True,pady=(8,8))
        self.tab_data=ttk.Frame(self.tabs,padding=15);self.tabs.add(self.tab_data,text='Dữ liệu card')
        self.tab_effect=ttk.Frame(self.tabs,padding=15);self.tabs.add(self.tab_effect,text='Hiệu ứng & combo')
        self.tab_report=ttk.Frame(self.tabs,padding=15);self.tabs.add(self.tab_report,text='Hướng dẫn / giới hạn')
        self.tab_trial=ttk.Frame(self.tabs,padding=15);self.tabs.add(self.tab_trial,text='Cấp card vào Folder')
        self.tab_research=ttk.Frame(self.tabs,padding=10);self.tabs.add(self.tab_research,text='M22 Motion / Effect')
        self.tab_interactions=ttk.Frame(self.tabs,padding=10);self.tabs.add(self.tab_interactions,text='M22 Card Interactions')
        self.tab_m23=ttk.Frame(self.tabs,padding=10);self.tabs.add(self.tab_m23,text='M23 Battle Composer')
        self.tab_native=ttk.Frame(self.tabs,padding=10);self.tabs.add(self.tab_native,text='Legacy Native (BA)')
        self.tab_pipeline=ttk.Frame(self.tabs,padding=10);self.tabs.add(self.tab_pipeline,text='Chuỗi hành động')
        self.tab_components=ttk.Frame(self.tabs,padding=10);self.tabs.add(self.tab_components,text='Thư viện thành phần')
        self.tab_damage=ttk.Frame(self.tabs,padding=12);self.tabs.insert(1,self.tab_damage,text='Damage hàng loạt')
        from damage_editor import DamageEditor
        self.damage_editor=DamageEditor(self.tab_damage,self);self.damage_editor.pack(fill='both',expand=True)
        self.tab_current_effect=ttk.Frame(self.tabs,padding=12);self.tabs.insert(2,self.tab_current_effect,text='Hiệu ứng hiện tại')
        self.tabs.insert(3,self.tab_trial)
        effect_scroll=ttk.Scrollbar(self.tab_current_effect,orient='vertical')
        self.current_effect=tk.Text(self.tab_current_effect,wrap='word',font=('Segoe UI',11),yscrollcommand=effect_scroll.set)
        report_text(self.current_effect)
        effect_scroll.configure(command=self.current_effect.yview);effect_scroll.pack(side='right',fill='y');self.current_effect.pack(fill='both',expand=True)
        self.current_effect.configure(state='disabled')
        from ui_layout import ScrollFrame
        self.data_viewport=ScrollFrame(self.tab_data,fill_height=True);self.data_viewport.pack(fill='both',expand=True)
        d=self.data_viewport.body;d.columnconfigure(1,weight=1)
        ttk.Label(d,text='Tên card (font JP có ký tự Latin)').grid(row=0,column=0,sticky='w',pady=7)
        self.name=ttk.Entry(d,textvariable=self.name_var,width=40);self.name.grid(row=0,column=1,sticky='ew')
        ttk.Label(d,text='Sát thương cơ sở (0–65535)').grid(row=1,column=0,sticky='w',pady=7)
        props=ttk.Frame(d);props.grid(row=1,column=1,sticky='ew')
        self.power=ttk.Entry(props,textvariable=self.power_var,width=9);self.power.pack(side='left')
        ttk.Label(props,text='Loại card').pack(side='left',padx=(16,5))
        self.card_class_box=ttk.Combobox(props,textvariable=self.card_class_var,values=list(CLASS_LABELS.values()),width=10,state='readonly');self.card_class_box.pack(side='left')
        self.white_card_check=ttk.Checkbutton(props,text='White Card',variable=self.white_card_var);self.white_card_check.pack(side='left',padx=10)
        ttk.Button(props,text='Lưu chỉ số card',command=self.stage_damage_only).pack(side='right')
        ttk.Label(d,text='Hệ chính / biểu tượng card').grid(row=2,column=0,sticky='w',pady=7)
        element_line=ttk.Frame(d);element_line.grid(row=2,column=1,sticky='ew')
        self.element_box=ttk.Combobox(element_line,textvariable=self.element_var,values=list(ELEMENT_LABELS.values()),width=22,state='readonly');self.element_box.pack(side='left')
        ttk.Button(element_line,text='Nhiều hệ / Kiếm / Gió / Break…',command=self.open_effect_editor).pack(side='left',padx=12)
        ttk.Label(d,text='Thuộc tính card (chọn nhiều)').grid(row=3,column=0,sticky='w',pady=7)
        attributes=ttk.Frame(d);attributes.grid(row=3,column=1,sticky='w');self.card_attribute_checks=[]
        for key,label in [('sword','Kiếm (Sword)'),('wind','Gió (Wind)'),('break','Phá (Break)')]:
            box=ttk.Checkbutton(attributes,text=label,variable=self.card_attribute_vars[key]);box.pack(side='left',padx=(0,16));self.card_attribute_checks.append(box)
        ttk.Label(d,text='White vẫn thuộc Standard / Mega / Giga; được chọn tự do khi không bị đè trong Custom.',wraplength=900).grid(row=9,column=0,columnspan=2,sticky='w',pady=(0,5))
        ttk.Label(d,text='Description (in-game card preview: 3 lines, 12 characters per line)').grid(row=4,column=0,columnspan=2,sticky='w',pady=(10,3))
        details=ttk.Frame(d);details.grid(row=5,column=0,columnspan=2,sticky='nsew')
        details.columnconfigure(0,weight=1);details.rowconfigure(0,weight=1)
        self.desc=tk.Text(details,height=5,wrap='word');self.desc.grid(row=0,column=0,sticky='nsew')
        d.rowconfigure(5,weight=1)
        artwork=ttk.Frame(details);artwork.grid(row=0,column=1,sticky='n',padx=(16,0))
        ttk.Label(artwork,text='Ảnh trong ROM · NDS').pack(anchor='w',pady=(0,4))
        self.preview=tk.Label(artwork,text='64×64',width=24,height=11,relief='groove')
        self.preview.pack(anchor='w')
        artline=ttk.Frame(d);artline.grid(row=6,column=0,columnspan=2,sticky='w',pady=(6,4))
        ttk.Label(artline,text='Ảnh riêng (ID399):').pack(side='left',padx=(0,8))
        self.art_btn=ttk.Button(artline,text='Chọn ảnh PNG...',command=self.choose_art);self.art_btn.pack(side='left')
        ttk.Label(artline,textvariable=self.art_var).pack(side='left',padx=10)
        e=self.tab_effect;e.columnconfigure(1,weight=1)
        ttk.Label(e,text='Kế thừa effect row từ card gốc ID').grid(row=0,column=0,sticky='w')
        self.donor=ttk.Entry(e,textvariable=self.donor_var,width=12);self.donor.grid(row=0,column=1,sticky='w',padx=10)
        ttk.Button(e,text='Danh mục 397 mẫu...',command=self.choose_donor).grid(row=0,column=1,sticky='e')
        ttk.Label(e,text='Kế thừa metadata chiến đấu và effect của donor; giữ ảnh/palette của card. Combo/secret input cần kiểm chứng riêng.',foreground='#844').grid(row=1,column=0,columnspan=2,sticky='w',pady=(5,12))
        ttk.Label(e,text='Advanced JSON — các chương trình nguồn BA đã đăng ký có backend thử nghiệm; mẫu nghiên cứu chỉ lưu project').grid(row=2,column=0,columnspan=2,sticky='w')
        self.advanced=tk.Text(e,wrap='none',height=16,font=('Consolas',10));self.advanced.grid(row=3,column=0,columnspan=2,sticky='nsew',pady=6)
        e.rowconfigure(3,weight=1)
        b=ttk.Frame(e);b.grid(row=4,column=0,columnspan=2,sticky='w',pady=5)
        ttk.Button(b,text='Per-hit Vulcan (thử nghiệm)',command=lambda:self.insert_advanced('multi')).pack(side='left')
        ttk.Button(b,text='Hit nguồn / pha (thử nghiệm)',command=lambda:self.insert_advanced('source')).pack(side='left',padx=6)
        ttk.Button(b,text='Thao tác hỗ trợ (thử nghiệm)',command=lambda:self.insert_advanced('utility')).pack(side='left',padx=6)
        ttk.Button(b,text='Action theo thời gian (thử nghiệm)',command=lambda:self.insert_advanced('authored_action')).pack(side='left',padx=6)
        ttk.Button(b,text='Mẫu LLR / RRL',command=lambda:self.insert_advanced('combo')).pack(side='left',padx=6)
        ttk.Button(e,text='Mẫu Attack Panel có thời hạn (thử nghiệm)',
            command=lambda:self.insert_advanced('panel_duration')).grid(row=5,column=0,columnspan=2,sticky='w',pady=5)
        ttk.Button(e,text='Nguồn va chạm mới (thử nghiệm)',command=lambda:self.insert_advanced('authored_source')).grid(row=6,column=0,columnspan=2,sticky='w',pady=5)
        self.known=tk.Text(self.tab_report,wrap='word',height=22)
        report_text(self.known)
        self.known.pack(fill='both',expand=True)
        self.known.configure(state='disabled')
        self.known.configure(state='normal');self.known.delete('1.0','end')
        self.known.insert('1.0','Cách dùng\n\n1. Mở ROM .nds bất kỳ. Nếu chưa nhận diện được bố cục, ứng dụng vẫn mở file và báo rõ; chưa ghi card bằng địa chỉ phỏng đoán.\n2. Chỉnh từng card trong Dữ liệu card, hoặc chọn nhiều card tại Damage mọi card. Chỉ lưu damage không thay tên, mô tả hay hiệu ứng.\n3. Hiệu ứng hiện tại hiển thị dữ liệu ROM, các giá trị đã chỉnh và thông tin đã phân tích.\n4. Lưu project để giữ cấu hình; Xuất ROM / BPS hoặc Lưu đè ROM để đưa thay đổi vào game.\n\nMọi card gốc ID1–397 và ô399 sửa được damage cơ sở trên BA/RJ Nhật Rev.01 đã xác minh. ID398/400–406 còn thử nghiệm; ID407 trở lên chưa có đường sử dụng hoàn chỉnh trong game.\n\nDamage riêng trong từng phần đòn ưu tiên hơn damage cơ sở; hệ số và điều kiện riêng của game có thể đổi kết quả. Các hiệu ứng chưa có backend vẫn chỉ là bản thiết kế.\n\nCông cụ nâng cao / nghiên cứu chứa JSON, prototype và dữ liệu kỹ thuật cũ. Chỉnh trực quan động tác, animation, object và vùng va chạm vẫn chưa hoàn tất. Noise / Kaizou Gear đang hoãn.\n\nMốc thời gian: timeline chuỗi hành động ước tính 30 nhịp/giây. Bộ đếm trạng thái và object có đồng hồ riêng, chưa quy đổi chung thành giây.')
        self.known.configure(state='disabled')
        self.render_trial_tab()
        self.render_research_tab()
        render_m23_tab(self)
        self.render_native_composite_tab()
        self.render_action_pipeline_tab()
        render_interaction_tab(self)
        from component_library_gui import ComponentLibraryPane
        self.component_library_pane=ComponentLibraryPane(self.tab_components)
        self.component_library_pane.pack(fill='both',expand=True)
        self.toggle_advanced_tools()
        if self.component_library_pane.library:
            version=self.component_library_pane.library.version
            self.title(f'SF3 CardStudio 0.3 · Library v{version}')
            self.library_version_var.set(f'Thư viện v{version}')
        self.footer=footer=ttk.Frame(outer);footer.pack(side='bottom',fill='x',before=self.tabs)
        self.credit_label=ttk.Label(footer,text=AUTHOR_CREDIT,foreground='#667')
        self.credit_label.pack(side='right',padx=(12,0))
        ttk.Button(footer,text='Revert card',command=self.discard_current_card).pack(side='left')
        ttk.Button(footer,text='Revert all',command=self.discard_all_changes).pack(side='left',padx=5)
        ttk.Label(footer,textvariable=self.edit_status_var,foreground='#875000').pack(side='left',padx=8)
        ttk.Label(footer,textvariable=self.status_var,foreground='#356',wraplength=440).pack(side='left',padx=8,fill='x',expand=True)

    def render_native_composite_tab(self):
        from native_composite import MODES
        t=self.tab_native
        ttk.Label(t,text='M23C composite native - Black Ace M13 (THỬ NGHIỆM)',font=('Arial',12,'bold')).pack(anchor='w',pady=7)
        ttk.Label(t,text='Ghép ID399 = Vulcan Seed (ID246) → Wide Wave (ID57). Mỗi lượt tiêu thụ 1 card.',foreground='#335').pack(anchor='w',pady=4)
        ttk.Label(t,text='01G: native một lần qua replay; 01H/01K: experimental. Phải kiểm tra hook ROM đã lưu. Không hỗ trợ RJ.',foreground='#943').pack(anchor='w',pady=8)
        self.native_mode=tk.StringVar(value='off')
        self.native_damage=tk.StringVar(value='91')
        opts=ttk.Frame(t);opts.pack(fill='x',pady=5)
        ttk.Label(opts,text='Chế độ:').pack(side='left')
        ttk.Combobox(opts,textvariable=self.native_mode,values=('off',)+MODES,state='readonly',width=27).pack(side='left',padx=8)
        ttk.Label(opts,text='Sát thương pha 2:').pack(side='left',padx=(12,0))
        ttk.Entry(opts,textvariable=self.native_damage,width=7).pack(side='left',padx=8)
        ttk.Button(t,text='Áp cấu hình vào project',command=self.stage_native_composite).pack(anchor='w',pady=12)
        ttk.Button(t,text='Kiểm tra patch TRONG file ROM đã lưu (chỉ đọc)',command=self.inspect_disk_native).pack(anchor='w',pady=4)
        ttk.Label(t,text='Để ghi ROM: nạp BA M13 → chọn chế độ → Áp cấu hình → Lưu đè ROM... ở thanh trên.',foreground='#335').pack(anchor='w')
        ttk.Label(t,text='Card Studio sao lưu ROM .cardstudio.base.nds và manifest; sửa lại project rồi Lưu đè ROM để tái tạo.',foreground='#335').pack(anchor='w',pady=5)
        ttk.Label(t,text='Tùy chọn off sẽ gỡ hook bằng cách xây lại từ bản backup, không xóa dữ liệu card khác.',foreground='#335').pack(anchor='w',pady=5)

    def inspect_disk_native(self):
        if not self.rompath:return self.error('Hãy mở ROM trước')
        try:
            from native_rom_audit import inspect_file,format_vietnamese
            report=inspect_file(self.rompath)
            self.show_report('Kiểm tra patch ROM',format_vietnamese(report))
        except Exception as e:self.error(e)

    def sync_native_controls(self):
        config=self.project.get('native_composite')
        self.native_mode.set(config['mode'] if config else 'off')
        self.native_damage.set(str(config['stage2_damage'] if config else 91))

    def stage_native_composite(self):
        if not self.romdata:return self.error('Hãy nạp ROM trước')
        try:
            from native_composite import validate_config
            mode=self.native_mode.get()
            candidate={**self.project,'cards':dict(self.project['cards'])}
            if mode=='off':
                candidate.pop('native_composite',None)
            else:
                if self.romdata[12:16]!=b'CRBJ':raise ValueError('Native M23C hiện chỉ hỗ trợ Black Ace M13')
                existing=dict(candidate['cards'].get('399',{}))
                if existing.get('art_png_b64'):raise ValueError('Hãy bỏ ảnh tùy biến ID399 trước khi bật M23C')
                existing['effect_donor']=246
                candidate['cards']['399']=existing
                config={'mode':mode,'stage2_damage':int(self.native_damage.get())}
                policy=candidate.get('native_composite',{}).get('position_policy')
                if policy is not None:config['position_policy']=policy
                prior_native=candidate.get('native_composite',{})
                if 'stage2_hit' in prior_native:config['stage2_hit']=json.loads(json.dumps(prior_native['stage2_hit']))
                validate_config(config)
                candidate['native_composite']=config
            validate_project(candidate)
            candidate.pop('action_plan',None)  # legacy native controls are the source of truth
            self.project=candidate
            self.sync_pipeline_controls()
            self.info('Đã lưu cấu hình M23C vào project. Cần nhấn Lưu đè ROM... để ghi ra file.')
        except Exception as e:self.error(e)

    def render_action_pipeline_tab(self):
        from pipeline_editor import ActionPipelineEditor
        self.pipeline_editor=ActionPipelineEditor(self.tab_pipeline, self)
        self.pipeline_editor.pack(fill='both',expand=True)

    def sync_pipeline_controls(self):
        if hasattr(self,'pipeline_editor'):
            from action_pipeline import example_plan
            self.pipeline_editor.load(self.project.get('action_plan',example_plan()),
                 from_project='action_plan' in self.project)

    def render_trial_tab(self):
        t=self.tab_trial
        ttk.Label(t,text='Cấp card vào Folder để test — ROM Nhật Rev.01',font=('Arial',12,'bold')).pack(anchor='w',pady=(0,8))
        ttk.Label(t,text='Không ghi trực tiếp .sav / Card Box: thay một số ô Folder, rồi dùng Save trong game.',foreground='#934').pack(anchor='w',pady=(0,12))
        opts=ttk.Frame(t);opts.pack(fill='x')
        cardframe=ttk.Frame(opts);cardframe.pack(side='left',padx=(0,15))
        ttk.Label(cardframe,text='Card để cấp (ID + tên tiếng Anh)').pack(anchor='w')
        box=ttk.Combobox(cardframe,textvariable=self.trial_choice_var,values=self.card_labels,width=35,state='readonly');box.pack()
        box.bind('<<ComboboxSelected>>',lambda _:self.trial_card_var.set(self.trial_choice_var.get().split(' — ',1)[0].lstrip('0')))
        for label,var,values in (
            ('Số bản sao (1–30)',self.trial_count_var,[str(i) for i in range(1,31)]),
            ('Folder (1–3)',self.trial_folder_var,['1','2','3']),
            ('Ô bắt đầu (1–30)',self.trial_start_var,[str(i) for i in range(1,31)])):
            f=ttk.Frame(opts);f.pack(side='left',padx=(0,15))
            ttk.Label(f,text=label).pack(anchor='w')
            ttk.Combobox(f,textvariable=var,values=values,width=12,state='readonly').pack()
        controls=ttk.Frame(t);controls.pack(anchor='w',pady=(12,8))
        ttk.Button(controls,text='Dùng card đang chỉnh',command=self.use_current_folder_card).pack(side='left',padx=(0,8))
        ttk.Button(controls,text='Tạo Action Replay',command=self.generate_folder_cheat).pack(side='left')
        ttk.Button(controls,text='Sao chép mã',command=self.copy_folder_cheat).pack(side='left',padx=6)
        ttk.Button(controls,text='Lưu mã .txt...',command=self.save_folder_cheat).pack(side='left',padx=6)
        self.trial_text=tk.Text(t,wrap='none',height=16,font=('Consolas',10));self.trial_text.pack(fill='both',expand=True)
        report_text(self.trial_text)
        self.trial_text.insert('1.0','Hãy mở ROM trước, sau đó chọn ID và số lượng để tạo mã.\nMỗi card được cấp chiếm một ô và thay thế card cũ ở ô đó.\n')

    def generate_folder_cheat(self):
        if not self.romdata:return self.error('Hãy mở ROM BA/RJ trước')
        try:
            if not self.rom_editable:raise ValueError('Chưa nhận diện được ROM; không dùng địa chỉ Folder BA/RJ cho ROM lạ')
            from editor_core import NDS
            game=NDS(self.romdata).game_code
            out=generate_trial_code(game,int(self.trial_card_var.get()),int(self.trial_count_var.get()),int(self.trial_folder_var.get()),int(self.trial_start_var.get()))
            self.trial_generated=make_instructions(out)
            if str(out.card_id) not in self.project.get('cards', {}) and out.card_id in {398,*range(400,407)}:
                self.trial_generated=('CẢNH BÁO: ID này chưa có dữ liệu sửa trong project đang nạp.\n'
                    'Hãy lưu card vào project và Lưu đè ROM trước khi sử dụng cheat.\n\n'+self.trial_generated)
            self.trial_text.delete('1.0','end');self.trial_text.insert('1.0',self.trial_generated)
            self.info(f'Mã cấp ID{out.card_id} ×{out.count}, Folder{out.folder} (chưa ghi save/RAM)')
        except Exception as e:self.error(e)

    def use_current_folder_card(self):
        card=int(self.id_var.get());self.trial_card_var.set(str(card));self.trial_choice_var.set(card_label(card))

    def copy_folder_cheat(self):
        if not self.trial_generated:return self.error('Hãy tạo mã trước')
        # Copy only Action Replay lines, not the instructions.
        start=self.trial_generated.find('94000130 FFFB0000')
        if start<0:return self.error('Mã Action Replay không hợp lệ')
        text=self.trial_generated[start:].strip()
        self.clipboard_clear();self.clipboard_append(text)
        self.info('Đã sao chép Action Replay vào clipboard')

    def save_folder_cheat(self):
        if not self.trial_generated:return self.error('Hãy tạo mã trước')
        filename=filedialog.asksaveasfilename(defaultextension='.txt',initialfile=f'SF3_ID{self.trial_card_var.get()}_Folder{self.trial_folder_var.get()}_AR.txt',filetypes=[('Text','*.txt')])
        if not filename:return
        try:Path(filename).write_text(self.trial_generated,encoding='utf-8');self.info('Đã lưu mã thử nghiệm')
        except Exception as e:self.error(e)

    def open_effect_editor(self):
        try:
            if self.romdata is not None and not self.rom_editable:raise ValueError('ROM đã mở nhưng chưa nhận diện được bố cục card')
            target=int(self.id_var.get())
            if target==399 and self.custom_slot_empty():
                self.info('ID399 chưa được tạo. Nhấn Tạo card ID399 khi muốn thêm card mới.');return
            dialog=getattr(self,'effect_editor',None)
            if dialog is not None and dialog.winfo_exists():
                if dialog.card_id!=target:return self.switch_effect_card(target)
                dialog.lift();dialog.focus_set();return dialog
            if self.romdata is not None and self.loaded_card_id is not None and self.loaded_card_id!=target:
                self.load_card()
                if self.loaded_card_id!=target:raise ValueError('Chưa nạp được card đích để mở trình soạn')
            self.stage_form_draft()
            from effect_editor import EffectEditor
            from support_editor import SupportEditor,uses_support_editor
            from selected_modifier_editor import SelectedModifierEditor,NATIVE_PLUS_IDS
            from native_parameter_editor import NativeParameterEditor,uses_native_parameter_editor
            from native_bomblyzer_editor import NativeBomblyzerEditor,uses_bomblyzer_editor
            from native_double_stone_editor import NativeDoubleStoneEditor,uses_double_stone_editor
            entry=self.project['cards'].get(str(target),{})
            self.effect_editor=NativeDoubleStoneEditor(self) if uses_double_stone_editor(self,target) else NativeBomblyzerEditor(self) if uses_bomblyzer_editor(self,target) else NativeParameterEditor(self) if uses_native_parameter_editor(self,target) else SelectedModifierEditor(self) if (entry.get('effect_donor',target) in NATIVE_PLUS_IDS or 'element_condition' in entry.get('selected_modifier',{})) and not entry.get('advanced') else SupportEditor(self) if uses_support_editor(self,target) else EffectEditor(self)
            return self.effect_editor
        except (ValueError,KeyError) as e:self.error(e)

    def open_support_editor(self):
        try:
            if not self.romdata or not self.rom_editable:raise ValueError('Mở ROM đọc được bảng card trước.')
            target=int(self.id_var.get())
            from selected_modifier_editor import NATIVE_PLUS_IDS
            entry=self.project['cards'].get(str(target),{})
            if entry.get('effect_donor',target) in NATIVE_PLUS_IDS and not entry.get('advanced'):return self.open_effect_editor()
            if target==399 and self.custom_slot_empty():return self.info('Nhấn Tạo card ID399 trước khi thêm hiệu ứng hỗ trợ.')
            old=getattr(self,'effect_editor',None)
            if old is not None and old.winfo_exists():
                from support_editor import SupportEditor
                if isinstance(old,SupportEditor) and old.card_id==target:old.lift();return old
                if not self.flush_current_card():return
                old.destroy()
            elif not self.flush_current_card():return
            from support_editor import SupportEditor
            self.effect_editor=SupportEditor(self);return self.effect_editor
        except (ValueError,KeyError) as e:self.error(e)

    def switch_effect_card(self,target):
        try:
            if target not in range(1,407):raise ValueError('Chọn ID1–406 trong bảng card đang đọc.')
            dialog=getattr(self,'effect_editor',None);position=None
            if dialog is not None and dialog.winfo_exists():
                if dialog.card_id==target:dialog.lift();return dialog
                if not self.flush_current_card():
                    self.card_choice_var.set(card_label(dialog.card_id));return
                position=self.tabs.index(dialog);dialog.destroy()
            self.id_var.set(str(target));self.load_card()
            result=self.open_effect_editor()
            if result is not None and position is not None:self.tabs.insert(position,result);self.tabs.select(result)
            return result
        except (ValueError,KeyError) as e:self.error(e)

    def show_app_location(self):
        library=self.component_library_pane.library
        self.show_report('Bản CardStudio đang mở',f'Chữ ký: {AUTHOR_CREDIT}\n\nMã nguồn:\n{Path(__file__).resolve()}\n\nThư viện hiệu ứng: v{library.version if library else "chưa nạp"}\n\nMở bằng START_WINDOWS.bat trong cùng thư mục. Thay đổi mã nguồn cần đóng rồi mở lại ứng dụng.')

    def open_selected_modifier_editor(self):
        from selected_modifier_editor import SelectedModifierEditor
        self.selected_modifier_editor=self.open_extra_editor(SelectedModifierEditor)
        return self.selected_modifier_editor

    def open_recovery_editor(self):
        from recovery_editor import RecoveryEditor
        self.recovery_editor=self.open_extra_editor(RecoveryEditor)
        return self.recovery_editor

    def open_extra_editor(self,editor_class):
        try:
            if not self.romdata or not self.rom_editable:raise ValueError('Mở ROM đọc được bảng card trước.')
            target=int(self.id_var.get());dialog=getattr(self,'effect_editor',None)
            if target==399 and self.custom_slot_empty():return self.info('Tạo card ID399 trước khi thêm hiệu ứng.')
            if dialog is not None and dialog.winfo_exists():
                if isinstance(dialog,editor_class) and dialog.card_id==target:dialog.lift();return dialog
                self.id_var.set(str(dialog.card_id))
                if not self.flush_current_card():return
                dialog.destroy();self.id_var.set(str(target))
            if self.loaded_card_id!=target:
                self.load_card()
                if self.loaded_card_id!=target:raise ValueError('Chưa nạp được card đích.')
            self.effect_editor=editor_class(self);return self.effect_editor
        except (ValueError,KeyError) as e:self.error(e)

    def close_card_forms(self):
        for name in ('effect_editor','selected_modifier_editor','recovery_editor','card_picker'):
            dialog=getattr(self,name,None)
            if dialog is not None and dialog.winfo_exists():dialog.destroy()

    def _set_fields(self,allowed):
        for widget in (self.name,self.power,self.donor,self.art_btn,self.desc,self.advanced):
            widget.configure(state='normal' if allowed else 'disabled')
        self.card_class_box.configure(state='readonly' if allowed else 'disabled')
        self.white_card_check.configure(state='normal' if allowed else 'disabled')
        self.element_box.configure(state='readonly' if allowed else 'disabled')
        for box in self.card_attribute_checks:box.configure(state='normal' if allowed else 'disabled')

    def info(self,msg):
        self.notice_var.set('');self.notice_label.pack_forget()
        self.status_var.set(msg);self.update_idletasks()

    def error(self,e):
        self.info('Chưa áp dụng thay đổi. Kiểm tra thông báo phía trên.')
        self.notice_var.set(str(e));self.notice_label.pack(fill='x',before=self.tabs,pady=(4,0))

    def change_ui_language(self,event=None):
        language=next(code for code,label in LANGUAGES.items() if label==self.ui_language_var.get())
        set_language(language)

    def change_rom_language(self,event=None):
        language=next(code for code,label in self.rom_language_labels.items() if label==self.rom_language_choice.get())
        self.set_rom_language(language)

    def toggle_localization(self):
        self.set_rom_language('vi' if self.localization_var.get() else 'original')

    def set_rom_language(self,language):
        from fixed_localization import MODE,ENGLISH_MODE
        if not self.romdata or not self.rom_editable:
            self.localization_var.set(self.project.get('localization')==MODE)
            self.sync_rom_language()
            return self.info('Open a recognized ROM before changing its text language.')
        if not self.flush_current_card():self.sync_rom_language();return
        candidate=dict(self.project)
        if language!='original':candidate['localization']={'vi':MODE,'en':ENGLISH_MODE}[language]
        else:candidate.pop('localization',None)
        try:
            validate_project(candidate);self.project=candidate;self.load_card()
            self.info('ROM text: '+self.rom_language_labels[language]+'. Export to apply. Story dialogue stays unchanged.')
        except (ValueError,KeyError) as e:self.error(e)

    def sync_rom_language(self):
        from fixed_localization import MODE,ENGLISH_MODE
        language={MODE:'vi',ENGLISH_MODE:'en'}.get(self.project.get('localization'),'original')
        self.localization_var.set(language=='vi');self.rom_language_var.set(language)
        self.rom_language_choice.set(self.rom_language_labels[language])

    def show_report(self,title,text):
        self.current_effect.configure(state='normal');self.current_effect.delete('1.0','end')
        self.current_effect.insert('1.0',title+'\n\n'+text);self.current_effect.configure(state='disabled')
        self.tabs.select(self.tab_current_effect);self.info(title)
    def toggle_experimental(self):
        self.project['experimental_extended']=bool(self.experimental_var.get())
        if self.romdata:self.load_card()
        self.damage_editor.refresh()

    def toggle_advanced_tools(self):
        legacy=(self.tab_effect,self.tab_research,self.tab_interactions,
            self.tab_m23,self.tab_native,self.tab_pipeline,self.tab_components)
        for tab in legacy:
            if self.advanced_tools_var.get():self.tabs.add(tab)
            else:self.tabs.hide(tab)
        if self.advanced_tools_var.get() and self.romdata and self.rom_editable and not self.m22_cards:self.load_research()

    def refresh_effect_details(self):
        if not self.romdata or not self.rom_editable or self.loaded_card_id is None:return
        from card_details import describe_card
        text=('ID399 đang trống. Nhấn Tạo card ID399 khi muốn thêm card mới. Mở ROM không tự tạo card Nova Lance.'
            if self.loaded_card_id==399 and self.custom_slot_empty() else describe_card(self.romdata,self.loaded_card_id,self.project,self.component_library_pane.library))
        self.current_effect.configure(state='normal');self.current_effect.delete('1.0','end');self.current_effect.insert('1.0',text);self.current_effect.configure(state='disabled')

    def filter_card_labels(self,event=None):
        if event and event.keysym in ('Return','Up','Down','Tab','Escape'):return
        query=self.card_choice_var.get().strip().casefold()
        self.card_choice.configure(values=[label for label in self.card_labels if query in label.casefold()] or self.card_labels)

    def choose_card_label(self,event=None):
        query=self.card_choice_var.get().strip()
        number=query.split(' — ',1)[0]
        if number.isdecimal():self.id_var.set(str(int(number)));self.load_card();return
        matches=[label for label in self.card_labels if query.casefold() in label.casefold()]
        if len(matches)==1:
            self.card_choice_var.set(matches[0]);self.choose_card_label()
        else:self.info('Gõ tên tiếng Anh rồi chọn một card trong danh sách, hoặc nhập ID.')

    def stage_damage_only(self):
        try:
            if not self.romdata or not self.rom_editable:raise ValueError('Cần ROM đã nhận diện được bố cục card')
            card=int(self.id_var.get())
            if card!=self.loaded_card_id:raise ValueError('Nhấn Nạp ID trước khi chỉnh damage card khác')
            from card_details import stage_damage
            candidate=stage_damage(self.project,[card],int(self.power_var.get()))
            candidate['cards'][str(card)].update(self.card_type_changes(card,self.project['cards'].get(str(card),{})))
            validate_project(candidate);self.project=candidate
            self.refresh_effect_details();self.damage_editor.refresh()
            self.info(f'Đã lưu damage / loại card / White / hệ ID{card} vào project; có thể xuất ROM ngay.')
        except (ValueError,KeyError) as exc:self.error(exc)

    def card_type_changes(self,card,prior,resulting_entry=None):
        selected=next((key for key,label in CLASS_LABELS.items() if label==self.card_class_var.get()),None)
        if selected is None:raise ValueError('Chọn Standard, Mega hoặc Giga')
        white=bool(self.white_card_var.get())
        code=self.romdata[12:16].decode('ascii');current=effective_type(self.romdata,code,card,prior if resulting_entry is None else resulting_entry)
        changes={key:prior[key] for key in ('card_class','white_card','element') if key in prior}
        if 'card_class' in prior or 'white_card' in prior or (selected,white)!=(current['card_class'],current['white_card']):
            changes.update(card_class=selected,white_card=white)
        element=next((key for key,label in ELEMENT_LABELS.items() if label==self.element_var.get()),None)
        if element is None:
            if self.element_var.get()!=f'Chưa nhận diện ({current["native_element"]})':raise ValueError('Chọn hệ nguyên tố cho card')
        elif 'element' in prior or element!=current['element']:changes['element']=element
        attrs=effective_card_attributes(self.romdata,code,card,prior if resulting_entry is None else resulting_entry)
        edits=dict(prior.get('card_attributes',{}))
        for key,var in self.card_attribute_vars.items():
            value=bool(var.get())
            if key in edits or value!=attrs[key]:edits[key]=value
        if edits or 'card_attributes' in prior:changes['card_attributes']=edits
        return changes

    def open_rom(self):
        path=filedialog.askopenfilename(title='Mở ROM bất kỳ',filetypes=[('Nintendo DS ROM','*.nds'),('All files','*.*')])
        if not path:return
        if not self.confirm_session_change():return
        try:
            selected=Path(path)
            try:
                base,oldproject,managed,reference=load_managed(selected,with_baseline_path=True)
                prepared,code,kind=prepare_rom(base)
            except Exception as reason:
                from card_details import inspect_rom
                raw=selected.read_bytes();inspection=inspect_rom(raw)
                self.close_card_forms()
                self.romdata=raw;self.rompath=selected;self.disk_sha=sha(raw);self.source_kind='unrecognized';self.rom_editable=False
                self.project=new_editor_project();self.baseline_path=None;self.experimental_var.set(False);self.loaded_card_id=None;self.art_png=None
                self.projectpath=None;self.reset_edit_session()
                self.localization_var.set(False)
                self.sync_rom_language()
                self._set_fields(False);self.name_var.set('');self.power_var.set('');self.donor_var.set('')
                self.card_class_var.set('');self.white_card_var.set(False)
                self.element_var.set('')
                for var in self.card_attribute_vars.values():var.set(False)
                for widget in (self.desc,self.advanced,self.current_effect):
                    widget.configure(state='normal');widget.delete('1.0','end');widget.configure(state='disabled')
                self.preview.configure(image='',text='Chưa nhận diện bố cục');self.thumb=None
                notice=f'{selected.name} | {inspection["code"]} | {len(raw):,} byte | chưa nhận diện bố cục / chưa khôi phục được project'
                self.rom_var.set(notice);self.sync_native_controls();self.sync_pipeline_controls();self.damage_editor.refresh()
                self.current_effect.configure(state='normal');self.current_effect.insert('1.0',inspection['message']+'\n\n'+str(reason));self.current_effect.configure(state='disabled')
                self.info('Đã mở file. Chưa nhận diện được dữ liệu card; xem thông báo ở Hiệu ứng hiện tại.')
                self.card_choice_var.set('Chưa nhận diện được card');self.tabs.select(self.tab_current_effect)
                return
            self.romdata=prepared;self.rompath=selected
            self.baseline_path=reference;self.game_code=code
            self.rom_editable=True
            self.disk_sha=sha(selected.read_bytes());self.source_kind=kind
            self.project=oldproject if oldproject is not None else new_editor_project()
            self.project.setdefault('empty_custom_slot',True)
            if kind=='recognized_layout' and '399' not in self.project['cards']:
                from rom_layout import reference as layout_reference
                original=layout_reference(code);present=read_card(prepared,399);prototype=read_card(original,399) if original else {}
                if present['name'] and (present['name'],present['raw_effect_hex'],present['damage'])!=(prototype.get('name'),prototype.get('raw_effect_hex'),prototype.get('damage')):
                    self.project['cards']['399']={}
            self.loaded_card_id=None;self.projectpath=None
            self.close_card_forms()
            self.reset_edit_session()
            self.experimental_var.set(self.project.get('experimental_extended',False))
            self.sync_native_controls()
            self.sync_pipeline_controls()
            state='bố cục card đã đọc được' if kind=='recognized_layout' else 'đã khôi phục chỉnh sửa' if oldproject is not None else 'GỐC' if kind=='original' else 'M13'
            self.rom_var.set(f'{selected.name} | {"Black Ace" if code=="CRBJ" else "Red Joker"} | {state}')
            self.load_card()
            self.m22_cards=[];self.m22_motions=[];self.m22_models=[]
            if self.advanced_tools_var.get():self.load_research()
            self.damage_editor.refresh()
            self.info('Đã mở ROM; mọi chỉnh sửa chỉ được ghi khi nhấn Lưu đè ROM hoặc Xuất.')
        except Exception as e:self.error(e)

    def overwrite_rom(self):
        if not self.romdata:return self.error('Mở ROM trước')
        if not self.rom_editable:return self.error('ROM đã mở nhưng chưa nhận diện được bố cục để ghi card')
        if not self.flush_current_card():return
        try:
            if not self.project['cards']:raise ValueError('Phải nhấn Lưu card vào project trước')
            if self.project.get('action_plan') is not None:
                from action_pipeline import compile_plan
                native,report=compile_plan(self.project['action_plan'])
                if native is None:
                    raise ValueError('Chuỗi hành động CHỈ LƯU PROJECT; chưa thể ghi ROM: '+ '; '.join(report['reasons']))
            exp=bool(self.project.get('experimental_extended'))
            warning='Bạn sắp sửa ĐÚNG FILE ROM hiện tại. Card Studio sẽ tạo backup .cardstudio.base.nds (một lần), rồi ghi đè có xác minh. Hãy đóng melonDS trước.'
            if self.source_kind=='original':warning+='\n\nROM gốc sẽ được chuyển sang M13 bằng bản vá chuẩn rồi áp dụng card.'
            if exp:warning+='\n\nCẢNH BÁO: ID400–406 CHƯA ĐƯỢC CHỨNG MINH HOẠT ĐỘNG TRONG GAME.'
            if self.project.get('native_composite'):warning+='\n\nM23C BA-only: 01G chứng minh một lần; 01H/01K chưa nghiệm thu 2 lần. 01K chỉ thêm đếm số lần vào từng pha.'
            if not messagebox.askyesno('Xác nhận ghi đè ROM',warning,icon='warning'):return
            result=write_same_path(self.rompath,self.project,expected_current_sha=self.disk_sha)
            self.disk_sha=result['output_sha256']
            self.baseline_path=Path(result['compile_base'])
            self.info('Đã ghi đè, backup: '+Path(result['backup']).name)
            from native_rom_audit import inspect_file,format_vietnamese
            audit=inspect_file(self.rompath)
            if self.project.get('native_composite') and audit['status']!='COMPOSITE_PATCH_VERIFIED_ON_DISK':
                raise RuntimeError('ROM đã lưu nhưng native hook chưa xác minh được! '+format_vietnamese(audit))
            self.show_report('Đã cập nhật ROM','Đã ghi ROM với checksum và backup.\n\n'+format_vietnamese(audit)+'\n\nHãy đóng hẳn melonDS rồi mở đúng file ROM đã sửa.')
        except Exception as e:self.error(e)

    def restore_rom(self):
        if not self.rompath:return self.error('Mở ROM trước')
        if not self.confirm_session_change():return
        if not messagebox.askyesno('Khôi phục ROM','Khôi phục đúng byte ROM trước khi Card Studio sửa?\nCác chỉnh sửa trong ROM sẽ mất; project JSON vẫn có thể lưu riêng.',icon='warning'):return
        try:
            self.disk_sha=restore_original(self.rompath,expected_current_sha=self.disk_sha)
            base,restored,_,reference=load_managed(self.rompath,with_baseline_path=True)
            self.project=restored if restored is not None else new_editor_project();self.project.setdefault('empty_custom_slot',True)
            self.close_card_forms();self.loaded_card_id=None;self.projectpath=None;self.reset_edit_session()
            self.baseline_path=reference;self.experimental_var.set(self.project.get('experimental_extended',False));self.sync_native_controls();self.sync_pipeline_controls()
            self.romdata,self.game_code,self.source_kind=prepare_rom(base)
            self.load_card();self.info('Đã khôi phục ROM ban đầu: '+self.source_kind)
        except Exception as e:self.error(e)

    def load_card(self):
        from fixed_localization import MODE,card_text
        self.sync_rom_language()
        if not self.romdata or not self.rom_editable:return
        try:
            id=int(self.id_var.get())
            dialog=getattr(self,'effect_editor',None)
            if dialog is not None and dialog.winfo_exists() and dialog.card_id!=id:return self.switch_effect_card(id)
            self.stage_form_draft()
            if id==399 and self.custom_slot_empty():
                self._set_fields(False);self.loaded_card_id=399
                for var in (self.name_var,self.power_var,self.donor_var,self.card_class_var,self.element_var):var.set('')
                self.white_card_var.set(False)
                for var in self.card_attribute_vars.values():var.set(False)
                for widget in (self.desc,self.advanced):
                    widget.configure(state='normal');widget.delete('1.0','end');widget.configure(state='disabled')
                self.art_png=None;self.thumb=None;self.art_var.set('Chưa có card');self.preview.configure(image='',text='ID399 chưa tạo')
                self.remember_card_form()
                self.card_choice_var.set(card_label(399));self.refresh_effect_details();self.info('ID399 đang trống. Nhấn Tạo card ID399 khi muốn thêm.');return
            baseline=read_card(self.romdata,id);entry=self.project['cards'].get(str(id),{})
            display=dict(baseline)
            if self.project.get('localization'):display.update(card_text(id,entry,self.project['localization']))
            self._set_fields(baseline['editable'])
            self.name_var.set(entry.get('name',display['name']))
            from card_details import effective_metadata
            self.power_var.set(str(effective_metadata(self.romdata,id,entry)[2]))
            kind=effective_type(self.romdata,baseline['game'],id,entry)
            self.card_class_var.set(CLASS_LABELS.get(kind['card_class'],'Standard'));self.white_card_var.set(kind['white_card'])
            self.element_var.set(ELEMENT_LABELS.get(kind['element'],f'Chưa nhận diện ({kind["native_element"]})'))
            attrs=effective_card_attributes(self.romdata,baseline['game'],id,entry)
            for key,var in self.card_attribute_vars.items():var.set(attrs[key])
            authored=entry.get('advanced',{}).get('status')=='EXPERIMENTAL_NATIVE_AUTHORED_ACTION'
            self.donor_var.set('' if (authored or id==399) and entry.get('effect_donor') is None else str(entry.get('effect_donor',id if id<398 else 1)))
            self.desc.configure(state='normal');self.desc.delete('1.0','end');self.desc.insert('1.0',entry.get('description',display['description']))
            self.advanced.configure(state='normal');self.advanced.delete('1.0','end')
            advanced=entry.get('advanced',{})
            self.advanced.insert('1.0',json.dumps(advanced,ensure_ascii=False,indent=2))
            self.art_png=base64.b64decode(entry['art_png_b64']) if entry.get('art_png_b64') else None
            self.art_var.set('Ảnh mới đã chọn' if self.art_png else 'Giữ ảnh trong ROM')
            if not baseline['editable'] or (baseline.get('experimental') and not self.experimental_var.get()):self._set_fields(False)
            self.update_preview(id)
            self.loaded_card_id=id
            self.remember_card_form()
            self.card_choice_var.set(card_label(id));self.card_choice.configure(values=self.card_labels)
            self.refresh_effect_details()
            self.info(f'Đã nạp {card_label(id)}'+(' [READ ONLY]' if not baseline['editable'] else ''))
        except Exception as e:
            if self.loaded_card_id is not None:
                self.id_var.set(str(self.loaded_card_id));self.card_choice_var.set(card_label(self.loaded_card_id))
            self.error(e)
    def custom_slot_empty(self):
        return bool(self.project.get('empty_custom_slot')) and '399' not in self.project['cards']

    def create_custom_card(self):
        if not self.romdata or not self.rom_editable:return self.info('Mở ROM đọc được bảng card trước khi thêm card.')
        if '399' not in self.project['cards']:
            self.project['cards']['399']=dict(name='New Card',description='',damage=0,effect_donor=1)
        self.id_var.set('399');self.load_card();self.damage_editor.refresh();self.tabs.select(self.tab_data)
    def update_preview(self,id):
        try:
            if self.art_png:
                img=self.art_png
            else:
                baseline=read_card(self.romdata,id)
                if baseline['image_resource'] is None:raise ValueError('no supported resource')
                from card_art_preview import preview_png
                img=preview_png(CardArchive(self.romdata),baseline['image_resource'],baseline['palette_resource'])
            self.thumb=tk.PhotoImage(data=base64.b64encode(img).decode()).zoom(3,3)
            self.preview.configure(image=self.thumb,text='',width=self.thumb.width(),height=self.thumb.height())
        except Exception:
            self.thumb=None;self.preview.configure(image='',text='Không có preview',width=24,height=11)
    def choose_art(self):
        if int(self.id_var.get())!=399:
            self.error('Artwork resource riêng hiện chỉ được xác minh ở ID399.');return
        path=filedialog.askopenfilename(title='Chọn ảnh',filetypes=[('PNG indexed','*.png')])
        if not path:return
        try:
            img=Path(path).read_bytes();decode_indexed_png(img)
            self.art_png=img;self.art_var.set(Path(path).name)
            self.update_preview(int(self.id_var.get()))
        except Exception as e:self.error(e)
    def choose_donor(self):
        if not self.romdata:return
        try: entries=effect_catalog(self.romdata)
        except Exception as e:return self.error(e)
        win=tk.Toplevel(self);win.title('Danh mục effect donor (dữ liệu gốc)')
        win.geometry('930x550');win.transient(self)
        f=ttk.Frame(win,padding=10);f.pack(fill='both',expand=True)
        q=tk.StringVar();top=ttk.Frame(f);top.pack(fill='x')
        ttk.Label(top,text='Lọc tên/ID/type').pack(side='left')
        ttk.Entry(top,textvariable=q).pack(side='left',fill='x',expand=True,padx=8)
        cols=('id','name','power','type','var','raw')
        tree=ttk.Treeview(f,columns=cols,show='headings',height=18)
        for c,width,title in [('id',60,'ID'),('name',240,'Tên card'),('power',75,'Damage'),('type',120,'Attack Type*'),('var',100,'Effect Var*'),('raw',180,'Raw 8-byte')]:
            tree.heading(c,text=title);tree.column(c,width=width)
        tree.pack(fill='both',expand=True,pady=8)
        def fill(*_):
            needle=q.get().strip().casefold()
            tree.delete(*tree.get_children())
            for v in entries:
                line=f"{v['id']} {v['name']} {v['attack_type_candidate']:02X}".casefold()
                if needle and needle not in line:continue
                tree.insert('','end',iid=str(v['id']),values=(v['id'],v['name'],v['power'],
                     f"0x{v['attack_type_candidate']:02X}",v['effect_variable_candidate'],v['effect_raw_hex']))
        def pick(*_):
            selection=tree.selection()
            if not selection:return
            self.donor_var.set(selection[0]);self.info('Donor ID'+selection[0]+': kế thừa metadata chiến đấu; giữ ảnh/palette của card đang sửa')
            win.destroy()
        q.trace_add('write',fill);fill()
        tree.bind('<Double-1>',pick)
        ttk.Button(f,text='Chọn mẫu đang đánh dấu',command=pick).pack(anchor='e')
        ttk.Label(f,text='* Attack Type và Effect Var là trường ứng viên, KHÔNG đại diện đầy đủ combo/handler.').pack(anchor='w',pady=4)

    def choose_card(self):
        if not self.romdata:return self.error('Mở ROM trước khi chọn card để sửa')
        try:
            from card_picker import CardPicker
            dialog=getattr(self,'card_picker',None)
            if dialog is not None and dialog.winfo_exists():dialog.lift();return dialog
            self.card_picker=CardPicker(self);return self.card_picker
        except Exception as e:return self.error(e)

    def insert_advanced(self,mode):
        if mode=='combo':
            data={'status':'RESEARCH_ONLY','secret_inputs':[{'sequence':'LLR','variant':'left-route','hits':[{'power':91,'element':'unknown','on_hit':'unknown'}]},{'sequence':'RRL','variant':'right-route','hits':[{'power':91,'element':'unknown','on_hit':'unknown'}]}]}
        elif mode=='authored_source':
            library=self.component_library_pane.library
            if not library:return self.error('Chưa nạp thư viện thành phần')
            try:
                steps=[dict(tick=i*3,operations=[dict(op='emit_source',forward_tiles=2,column_offset=0,lifetime_ticks=1,
                    hit=dict(power=11+i,iframe_grant=False,pierce_invulnerability=True,flinch=False,
                        effects=dict(paralysis=dict(duration_ticks=17+i))))]) for i in range(3)]
                project,_=library.prepare_authored_action(steps,finish_tick=9,card_id=int(self.id_var.get()))
                data=project['cards'][self.id_var.get()]['advanced']
            except ValueError as exc:return self.error(exc)
            self.donor_var.set('')
            self.info('Mỗi emit_source tạo một nguồn va chạm ô đơn. forward_tiles theo hướng người dùng card; column_offset chọn cột; lifetime_ticks đếm lần cập nhật nguồn. Sửa hit riêng cho từng nguồn; null kế thừa profile lúc bắt đầu action. Mẫu chưa có hình hoặc animation riêng.')
        elif mode=='authored_action':
            library=self.component_library_pane.library
            if not library:return self.error('Chưa nạp thư viện thành phần')
            try:
                steps=[dict(tick=0,operations=[dict(op='ordinary_invisible',duration_ticks=17)]),
                    dict(tick=3,operations=[dict(op='barrier',kind=1,strength=43)]),
                    dict(tick=6,operations=[dict(op='gauge_rate',step_per_update=256)])]
                project,_=library.prepare_authored_action(steps,finish_tick=9,card_id=int(self.id_var.get()))
                data=project['cards'][self.id_var.get()]['advanced']
            except ValueError as exc:return self.error(exc)
            self.donor_var.set('')
            self.info('Soạn các bước trong steps và thời điểm kết thúc finish_tick. Tick đếm lần cập nhật native. Donor có thể để trống; chọn donor khi muốn nhập metadata chiến đấu. Hiện hỗ trợ Invisible thường, barrier và tốc độ gauge.')
        elif mode in ('utility','panel_duration'):
            library=self.component_library_pane.library
            if not library:return self.error('Chưa nạp thư viện thành phần')
            try:
                operations=([dict(op='panel',kind=9,cells=[[1,4]],duration_ticks=37)] if mode=='panel_duration' else
                    [dict(op='restore_health',amount=37),dict(op='barrier',kind=1,strength=3)])
                project,_=library.prepare_utility_program(operations,card_id=int(self.id_var.get()))
                data=project['cards'][self.id_var.get()]['advanced']
            except ValueError as exc:return self.error(exc)
            self.donor_var.set('126')
            self.info('Attack Panel: duration_ticks đếm cập nhật native; hết hạn thì chuyển về ô thường theo chuyển cảnh native 30 tick.' if mode=='panel_duration' else
                'Thao tác hỗ trợ chạy theo thứ tự và thay bước Recover gốc. Sửa operations trong JSON; độ trễ tính theo tick native. Mode độc lập với chương trình hit và Action Pipeline.')
        elif mode=='source':
            from native_source_program import STATUS,DONORS,FAMILIES,row_policy
            try:donor=int(self.donor_var.get())
            except ValueError:donor=1
            if donor not in DONORS:donor=1
            family,_,count=DONORS[donor]
            library=self.component_library_pane.library
            if FAMILIES[family].get('phase_rows') and not (library and library.summary.get('native_phase_source_backend')):
                donor=1;family,_,count=DONORS[donor]
            if FAMILIES[family].get('library_gate') and not (library and library.summary.get(FAMILIES[family]['library_gate'])):
                donor=1;family,_,count=DONORS[donor]
            if family=='windy_attack' and not (library and library.summary.get('windy_source_role_backend')):
                donor=1;family,_,count=DONORS[donor]
            if FAMILIES[family].get('indirect_single_source') and not (library and library.summary.get('beast_swing_source_backend')):
                donor=1;family,_,count=DONORS[donor]
            if FAMILIES[family].get('constructor_ordinal') and not (library and library.summary.get('vulcan_captured_constructor_backend')):
                donor=1;family,_,count=DONORS[donor]
            if FAMILIES[family].get('controller_phase_emissions') and not (library and library.summary.get('bubble_hook_source_backend')):
                donor=1;family,_,count=DONORS[donor]
            if library:
                # Actual donor bindings below govern parameter extensions; a
                # separate summary flag must not hide a reviewed new member.
                try:library.prepare_source_program([{} for _ in range(count)],donor_id=donor)
                except ValueError:donor=1;family,_,count=DONORS[donor]
            policy=row_policy(family)
            data=dict(status=STATUS,family=family,multi_hit=dict(hit_policy=policy,
                hits=[dict(power=None,iframe_grant=None,pierce_invulnerability=None,flinch=None,effects={}) for _ in range(count)]))
            if library and library.summary.get('captured_factory_identity_backend'):
                data['source_identity']='captured_factory'
            self.donor_var.set(str(donor))
            rows_label='hàng theo vai trò native (0: damage, 1: đẩy gió)' if family=='windy_attack' else 'hàng theo nhánh hiệu ứng (0/1)' if policy=='native_source_role' else 'hàng pha native' if policy=='native_source_phase' else 'hàng nguồn theo thứ tự native'
            if donor==275:rows_label='hàng pha; Big Grenade dùng ba hàng cuối trong các ngữ cảnh đã kiểm chứng'
            self.info(f'BA {family}, donor{donor}: {count} {rows_label}; null kế thừa native. Số hàng không bảo đảm số lần trúng. Mode độc lập với Action Pipeline.')
        else:
            from native_per_hit import STATUS
            data={'status':STATUS,'multi_hit':{'hit_policy':'actual_collision_only',
                'hits':[{'power':None,'iframe_grant':None,'pierce_invulnerability':None,'flinch':None,'effects':{}} for _ in range(9)]}}
            # Existing JSON editor exposes only fields with executable mappings.
            # Null keeps native context; an empty effects map changes no status.
            from native_per_hit import EFFECT_FIELDS, GUARD_REMOVAL_FIELDS
            data['multi_hit']['hits'][0]['effects']={name:{field:None} for name,(_,field,_) in EFFECT_FIELDS.items()}
            data['multi_hit']['hits'][0].update({field:None for field in GUARD_REMOVAL_FIELDS})
            self.donor_var.set('246')
            self.info('BA Vulcan: null kế thừa; effects có duration_ticks riêng, hp_bug dùng level, knockback dùng distance_cells. Status cần allocated_experimental. remove_* gỡ guard trước status cùng hit; blind/confuse và gravity/knockback là từng cặp. false chỉ tắt yêu cầu gỡ. Chưa xác minh mọi ability/trang bị hoặc Invincible.')
        self.advanced.delete('1.0','end');self.advanced.insert('1.0',json.dumps(data,ensure_ascii=False,indent=2))
    def validate_source_library(self,project):
        from native_source_program import project_spec
        from native_authored_action import project_spec as authored_spec
        programmes=project_spec(project)
        authored=authored_spec(project)
        from native_selected_modifier import project_spec as selected_spec
        modifiers=selected_spec(project)
        from native_utility_program import project_spec as utility_spec
        utilities=utility_spec(project)
        if not programmes and not authored and not modifiers and not utilities:return
        library=self.component_library_pane.library
        if library is None:raise ValueError('Chưa nạp được thư viện để kiểm chương trình nguồn')
        from editor_core import verify_rom
        variant='BA' if verify_rom(self.romdata)=='CRBJ' else 'RJ'
        if programmes:
            first=programmes[0]
            library.prepare_source_program(first['hits'],project=project,card_id=first['card_id'],donor_id=first['donor_id'],source_identity=first.get('source_identity','legacy_adjacency'),owner_scope=first.get('owner_scope','local_player'),variant=variant)
        if authored:
            first=authored[0]
            library.prepare_authored_action(first['steps'],finish_tick=first['finish_tick'],project=project,card_id=first['card_id'],variant=variant)
        if modifiers:library._admit_selected_modifiers(project,variant)
        if utilities:
            for p in utilities:library.prepare_utility_program(p['operations'],project=project,variant=variant,card_id=p['card_id'],delay_ticks=p['delay_ticks'],preserve_native_action=p['action_type'] in (36,80,84,91),owner_scope=p.get('owner_scope','local_player'))

    def stage_card(self):
        if not self.romdata:return self.error('Nạp ROM trước')
        try:
            i=int(self.id_var.get());base=read_card(self.romdata,i)
            if not base['editable']:raise ValueError('ID này chỉ được xem; chưa xác minh engine hỗ trợ')
            desc=self.desc.get('1.0','end-1c').rstrip('\n')
            prior=self.project['cards'].get(str(i),{})
            entry=deepcopy(prior);entry.update(name=self.name_var.get().strip(),damage=int(self.power_var.get()),description=desc)
            if 'selected_modifier' in prior:entry['selected_modifier']=dict(prior['selected_modifier'])
            advancedtext=self.advanced.get('1.0','end-1c').strip()
            if advancedtext:entry['advanced']=json.loads(advancedtext)
            if self.donor_var.get().strip():entry['effect_donor']=int(self.donor_var.get())
            elif i in ({398}|set(range(400,407))):raise ValueError('Chọn donor cho ID thử nghiệm này')
            entry.update(self.card_type_changes(i,prior,entry))
            if self.art_png:entry['art_png_b64']=base64.b64encode(self.art_png).decode('ascii')
            candidate={**self.project,'cards':{**self.project['cards'],str(i):entry},'experimental_extended':bool(self.experimental_var.get())}
            validate_project(candidate)
            self.validate_source_library(candidate)
            c=codec();c.encode_text(entry['name']);c.encode_text(entry['description'])
            self.project=candidate
            self.remember_card_form()
            self.refresh_effect_details();self.damage_editor.refresh()
            from native_per_hit import parse_advanced
            capability='Per-hit Vulcan sẽ biên dịch khi xuất ROM BA.' if parse_advanced(entry.get('advanced')) is not None else 'Advanced khác chỉ lưu project.'
            if isinstance(entry.get('advanced'),dict) and entry['advanced'].get('status')=='EXPERIMENTAL_NATIVE_SOURCE_PROGRAM':
                capability='Chương trình nguồn family đã đăng ký sẽ biên dịch khi xuất ROM BA.'
            if entry.get('advanced',{}).get('status')=='EXPERIMENTAL_NATIVE_AUTHORED_ACTION':
                capability='Timeline action mới sẽ biên dịch khi xuất ROM BA; donor là tùy chọn.'
            self.info(f'Đã lưu ID{i} vào project ({len(self.project["cards"])} card). '+capability)
            return True
        except Exception as e:self.error(e);return False
    def open_project(self):
        path=filedialog.askopenfilename(title='Mở project',filetypes=[('SF3 JSON Project','*.json')])
        if not path:return
        try:
            obj=json.loads(Path(path).read_text(encoding='utf-8'));validate_project(obj)
            obj.setdefault('empty_custom_slot',True)
            if not self.confirm_session_change():return
            self.close_card_forms();self._card_form_baseline=None
            self.project=obj;self.projectpath=Path(path);self.experimental_var.set(obj.get('experimental_extended',False));self.sync_native_controls();self.sync_pipeline_controls();self.load_card();self.damage_editor.refresh();self.info('Project: '+str(path))
            self._saved_project=deepcopy(self.project)
        except Exception as e:self.error(e)
    def save_project(self,*,save_as=False):
        if not self.flush_current_card():return False
        path=self.projectpath if self.projectpath and not save_as else filedialog.asksaveasfilename(title='Lưu project',defaultextension='.json',filetypes=[('JSON','*.json')],initialfile=self.projectpath.name if self.projectpath else 'sf3_cards.json')
        if not path:return False
        try:
            validate_project(self.project)
            target=Path(path);temporary=target.with_name(target.name+'.tmp')
            temporary.write_text(json.dumps(self.project,ensure_ascii=False,indent=2),encoding='utf-8');temporary.replace(target)
            self.projectpath=target;self._saved_project=deepcopy(self.project)
            self.info('Đã lưu project '+target.name);return True
        except Exception as e:self.error(e);return False
    def export_rom(self):
        if not self.romdata:return self.error('Mở ROM trước')
        if not self.rom_editable:return self.error('ROM đã mở nhưng chưa nhận diện được bố cục để ghi card')
        if not self.flush_current_card():return
        try:
            # Include the active form as well as edits on previously visited cards.
            if not self.project['cards'] and not self.project.get('localization'):raise ValueError('Hãy lưu card hoặc chọn Việt hóa trong menu Công cụ trước')
            if self.project.get('action_plan') is not None:
                from action_pipeline import compile_plan
                native,report=compile_plan(self.project['action_plan'])
                if native is None:
                    raise ValueError('Chuỗi hành động CHỈ LƯU PROJECT; chưa thể xuất ROM: '+ '; '.join(report['reasons']))
            self.validate_source_library(self.project)
            target=filedialog.asksaveasfilename(title='Xuất ROM thử nghiệm (không ghi đè ROM nguồn)',defaultextension='.nds',initialfile=self.rompath.stem+'_M19_EDIT.nds',filetypes=[('Nintendo DS ROM','*.nds')])
            if not target:return
            dest=Path(target)
            if dest.resolve()==self.rompath.resolve():raise ValueError('Không ghi đè ROM nguồn')
            modified,report=patch_rom(self.romdata,self.project)
            from rom_exports import export_receipt
            report=export_receipt(report,self.project,self.baseline_path or self.rompath,dest)
            dest.write_bytes(modified)
            (dest.parent/(dest.name+'.audit.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
            from editor_core import create_patch,apply_patch
            bps=create_patch(self.romdata,modified)
            if apply_patch(self.romdata,bps)!=modified:raise AssertionError('BPS verify thất bại')
            (dest.with_suffix('.bps')).write_bytes(bps)
            self.info('Đã xuất ROM + BPS + audit. Native M23C ghi vào ROM nếu đã bật; advanced JSON khác vẫn chỉ trong project.')
            capability='Per-hit Vulcan thử nghiệm đã được biên dịch vào ROM.' if report.get('native_per_hit') else 'Advanced khác vẫn là bản thiết kế; xem audit để biết phần đã ghi ROM.'
            if report.get('native_source_programs'):capability='Chương trình nguồn của các family đã đăng ký được biên dịch vào module ROM thử nghiệm.'
            if report.get('native_utility_programs'):capability='Chương trình hỗ trợ theo thứ tự đã được biên dịch vào module ROM thử nghiệm.'
            self.show_report('Đã xuất','Đã tạo ROM, BPS và audit bên cạnh.\n\n'+capability)
        except Exception as e:self.error(e)

    def render_research_tab(self):
        """Evidence-only catalogue; these resource indexes are NOT card IDs."""
        t=self.tab_research
        ttk.Label(t,text='M22 — Điều tra Motion / Effect (CHỈ ĐỌC ROM)',font=('Arial',12,'bold')).pack(anchor='w')
        ttk.Label(t,text='Motion index != Battle Card ID. Chưa giải mã quan hệ card→animation, hitbox hoặc combo.',foreground='#934').pack(anchor='w',pady=(2,8))
        bar=ttk.Frame(t);bar.pack(fill='x',pady=4)
        ttk.Button(bar,text='Nạp danh mục từ ROM',command=self.load_research).pack(side='left')
        ttk.Button(bar,text='Xuất CSV / JSON...',command=self.export_research).pack(side='left',padx=5)
        ttk.Button(bar,text='Tạo phác thảo Composer...',command=self.open_composer).pack(side='left',padx=5)
        self.research_summary_var=tk.StringVar(value='Chưa nạp dữ liệu')
        ttk.Label(t,textvariable=self.research_summary_var,foreground='#356').pack(anchor='w')
        nb=ttk.Notebook(t);nb.pack(fill='both',expand=True,pady=(6,2))
        mtab=ttk.Frame(nb,padding=5);ctab=ttk.Frame(nb,padding=5);modeltab=ttk.Frame(nb,padding=5)
        nb.add(mtab,text='Motion bank');nb.add(modeltab,text='Models / Textures');nb.add(ctab,text='Effect rows (397 card)')
        self.research_filter=tk.StringVar()
        motionbar=ttk.Frame(mtab);motionbar.pack(fill='x')
        ttk.Label(motionbar,text='Tìm index / type / hash').pack(side='left')
        ttk.Entry(motionbar,textvariable=self.research_filter).pack(side='left',fill='x',expand=True,padx=5)
        self.motion_kind_var=tk.StringVar(value='all')
        ttk.Combobox(motionbar,textvariable=self.motion_kind_var,values=['all','joint_animation','texture_transform_animation','texture_pattern_animation','material_animation','unclassified'],state='readonly',width=26).pack(side='left')
        ttk.Button(motionbar,text='Lọc',command=self.filter_motions).pack(side='left',padx=4)
        self.motion_tree=ttk.Treeview(mtab,columns=('index','kind','identifier','bytes','sha'),show='headings',height=10)
        for k,w in [('index',65),('kind',200),('identifier',175),('bytes',70),('sha',170)]:
            self.motion_tree.heading(k,text=k);self.motion_tree.column(k,width=w)
        self.motion_tree.pack(fill='both',expand=True,pady=5)
        self.motion_tree.bind('<<TreeviewSelect>>',self.show_motion_detail)
        self.motion_detail=tk.Text(mtab,height=6,wrap='word',font=('Consolas',9));self.motion_detail.pack(fill='x')
        ttk.Button(mtab,text='Xuất motion đã chọn (raw, không sửa ROM)...',command=self.export_motion).pack(anchor='e',pady=4)
        modelbar=ttk.Frame(modeltab);modelbar.pack(fill='x')
        ttk.Label(modelbar,text='Tìm model index / identifier / BMD0 / BTX0').pack(side='left')
        self.model_filter=tk.StringVar();ttk.Entry(modelbar,textvariable=self.model_filter).pack(side='left',fill='x',expand=True,padx=5)
        ttk.Button(modelbar,text='Lọc',command=self.filter_models).pack(side='left')
        self.model_tree=ttk.Treeview(modeltab,columns=('index','kind','identifier','size','sha'),show='headings',height=12)
        for k,w in [('index',60),('kind',115),('identifier',180),('size',75),('sha',200)]:
            self.model_tree.heading(k,text=k);self.model_tree.column(k,width=w)
        self.model_tree.pack(fill='both',expand=True,pady=5)
        self.model_tree.bind('<<TreeviewSelect>>',self.show_model_detail)
        self.model_detail=tk.Text(modeltab,height=6,wrap='word',font=('Consolas',9));self.model_detail.pack(fill='x')
        cbar=ttk.Frame(ctab);cbar.pack(fill='x')
        ttk.Label(cbar,text='Lọc ID / tên / attack-type (hex)').pack(side='left')
        self.card_filter=tk.StringVar();ttk.Entry(cbar,textvariable=self.card_filter).pack(side='left',fill='x',expand=True,padx=5)
        ttk.Button(cbar,text='Lọc',command=self.filter_cards).pack(side='left')
        self.card_tree=ttk.Treeview(ctab,columns=('id','name','attack','signature','power'),show='headings',height=12)
        for k,w in [('id',65),('name',220),('attack',90),('signature',170),('power',90)]:
            self.card_tree.heading(k,text=k);self.card_tree.column(k,width=w)
        self.card_tree.pack(fill='both',expand=True,pady=5)
        self.card_tree.bind('<<TreeviewSelect>>',self.show_card_detail)
        self.card_detail=tk.Text(ctab,height=6,wrap='word',font=('Consolas',9));self.card_detail.pack(fill='x')
        self.research_filter.trace_add('write',lambda *_:self.filter_motions())
        self.card_filter.trace_add('write',lambda *_:self.filter_cards())
        self.model_filter.trace_add('write',lambda *_:self.filter_models())
        self.motion_kind_var.trace_add('write',lambda *_:self.filter_motions())

    def load_research(self):
        if self.romdata is None:return self.error('Mở ROM trước')
        try:
            from effect_investigator import card_index,motion_index,summarize,model_index,candidate_model_links
            self.m22_cards=card_index(self.romdata)
            self.m22_models=model_index(self.romdata)
            self.m22_motions=candidate_model_links(motion_index(self.romdata),self.m22_models)
            s=summarize(self.m22_cards,self.m22_motions)
            self.research_summary_var.set(f'{s["native_card_rows"]} card / {s["motion_archive_entries"]} motion / {s["distinct_motion_payloads"]} payload khác nhau / {s["candidate_attack_type_group_count"]} attack-type ứng viên / {len(self.m22_models)} model/texture entries')
            self.filter_motions();self.filter_cards();self.filter_models()
            self.info('M22: Đã lập danh mục; chưa có ánh xạ motion→card')
        except Exception as exc:self.error(exc)

    def filter_motions(self):
        if not hasattr(self,'motion_tree'):return
        q=self.research_filter.get().strip().casefold();kind=self.motion_kind_var.get()
        self.motion_tree.delete(*self.motion_tree.get_children())
        for r in self.m22_motions:
            if kind!='all' and r['kind']!=kind:continue
            if q and q not in f'{r["motion_index"]} {r["kind"]} {r["embedded_identifiers"]} {r["sha256"]}'.casefold():continue
            self.motion_tree.insert('','end',iid=str(r['motion_index']),values=(r['motion_index'],r['kind'],r['embedded_identifiers'][:28],r['raw_size'],r['sha256'][:18]))

    def filter_models(self):
        if not hasattr(self,'model_tree'):return
        q=self.model_filter.get().strip().casefold()
        self.model_tree.delete(*self.model_tree.get_children())
        for r in self.m22_models:
            if q and q not in f'{r["model_index"]} {r["kind"]} {r["magic"]} {r["embedded_primary_identifier"]} {r["sha256_unpacked"]}'.casefold():continue
            self.model_tree.insert('','end',iid=str(r['model_index']),values=(r['model_index'],r['kind'],r['embedded_primary_identifier'],r['unpacked_size'],r['sha256_unpacked'][:20]))

    def show_model_detail(self,_evt=None):
        sel=self.model_tree.selection()
        if not sel:return
        r=self.m22_models[int(sel[0])]
        self.model_detail.delete('1.0','end')
        self.model_detail.insert('1.0',json.dumps(r,indent=2,ensure_ascii=False))

    def filter_cards(self):
        if not hasattr(self,'card_tree'):return
        q=self.card_filter.get().strip().casefold()
        self.card_tree.delete(*self.card_tree.get_children())
        for r in self.m22_cards:
            if q and q not in f'{r["card_id"]} {r["name"]} {r["attack_type_candidate"]:02x} {r["effect_raw_hex"]}'.casefold():continue
            self.card_tree.insert('','end',iid=str(r['card_id']),values=(r['card_id'],r['name'],f'0x{r["attack_type_candidate"]:02X}',r['effect_signature'],r['damage']))

    def show_motion_detail(self,_evt=None):
        sel=self.motion_tree.selection()
        if not sel:return
        idx=int(sel[0]);r=self.m22_motions[idx]
        self.motion_detail.delete('1.0','end')
        self.motion_detail.insert('1.0',json.dumps(r,indent=2,ensure_ascii=False))

    def show_card_detail(self,_evt=None):
        sel=self.card_tree.selection()
        if not sel:return
        idx=int(sel[0]);r=self.m22_cards[idx-1]
        self.card_detail.delete('1.0','end')
        self.card_detail.insert('1.0',json.dumps(r,indent=2,ensure_ascii=False))

    def export_research(self):
        if self.romdata is None:return self.error('Mở ROM trước')
        path=filedialog.askdirectory(title='Chọn thư mục chứa CSV/JSON M22')
        if not path:return
        try:
            from effect_investigator import export_indexes
            report=export_indexes(self.romdata,Path(path))
            self.info(f'M22: Đã xuất {len(report["files"])} chỉ mục nghiên cứu (không xuất binary tài nguyên)')
        except Exception as exc:self.error(exc)

    def export_motion(self):
        sel=self.motion_tree.selection()
        if not sel:return self.error('Chọn motion trước')
        try:
            from effect_investigator import raw_motion
            idx=int(sel[0]);payload,record=raw_motion(self.romdata,idx)
            path=filedialog.asksaveasfilename(title='Xuất raw motion',initialfile=f'motion_{idx:04d}{record["extension"]}',defaultextension=record['extension'])
            if not path:return
            Path(path).write_bytes(payload)
            self.info(f'Đã xuất motion {idx}; chưa chứng minh liên quan Battle Card')
        except Exception as exc:self.error(exc)

    def open_composer(self):
        if self.romdata is None:return self.error('Mở ROM trước')
        from effect_investigator import example_composition,validate_composition
        win=tk.Toplevel(self);win.title('M22 — Multi-Phase Composer (bản thiết kế)');win.geometry('780x650')
        frame=ttk.Frame(win,padding=12);frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='KHÔNG GHI VÀO ROM — chỉ thiết kế thứ tự các pha, không tạo hitbox/handler.',foreground='#934').pack(anchor='w')
        plan=example_composition();plan['target_card_id']=int(self.id_var.get())
        phase_list=tk.Listbox(frame,height=7);phase_list.pack(fill='x',pady=7)
        donor=tk.StringVar(value='196');motion=tk.StringVar(value='');buttons=tk.StringVar(value='');damage=tk.StringVar(value='100');wait=tk.StringVar(value='0')
        form=ttk.Frame(frame);form.pack(fill='x')
        for name,var in [('Card donor ID',donor),('Motion indexes (CSV)',motion),('Input (LLR,...)',buttons),('Damage/hit',damage),('Wait frames',wait)]:
            f=ttk.Frame(form);f.pack(side='left',padx=(0,7))
            ttk.Label(f,text=name).pack(anchor='w');ttk.Entry(f,textvariable=var,width=16).pack()
        def fill():
            phase_list.delete(0,'end')
            for p in plan['phases']:
                phase_list.insert('end',f'{p["phase_id"]} | card{p["donor_card_id"]} | motion:{p["motion_indices"]} | input:{p["input_sequence"] or "-"} | dmg:{p["hit_design"][0]["damage"]}')
        def add():
            try:
                idx=[int(x.strip()) for x in motion.get().split(',') if x.strip()]
                p={'phase_id':f'phase_{len(plan["phases"])+1}', 'donor_card_id':int(donor.get()),
                   'motion_indices':idx, 'trigger':'after_previous_phase' if plan['phases'] else 'on_card_use',
                   'input_sequence':buttons.get().upper() or None, 'wait_frames':int(wait.get()),
                   'hit_design':[{'damage':int(damage.get()),'element':'unknown','status':'unknown',
                                  'collision_rule':'actual_hit_only'}]}
                proposal={**plan,'phases':[ *plan['phases'],p ]}
                validate_composition(proposal,len(self.m22_motions) if self.m22_motions else 1749)
                plan['phases'].append(p);fill()
            except Exception as exc:messagebox.showerror('Phác thảo không hợp lệ',str(exc),parent=win)
        def remove():
            if phase_list.curselection() and len(plan['phases'])>1:
                plan['phases'].pop(phase_list.curselection()[0]);fill()
        def save():
            try:
                validate_composition(plan,len(self.m22_motions) if self.m22_motions else 1749)
                path=filedialog.asksaveasfilename(parent=win,title='Lưu thiết kế hiệu ứng (không vá ROM)',defaultextension='.json',initialfile='SF3_M22_COMPOSITION_DRAFT.json',filetypes=[('JSON','*.json')])
                if not path:return
                Path(path).write_text(json.dumps(plan,indent=2,ensure_ascii=False),encoding='utf-8')
                self.info('Đã xuất bản thiết kế JSON; KHÔNG ghi gameplay ROM')
            except Exception as exc:messagebox.showerror('Lỗi',str(exc),parent=win)
        actions=ttk.Frame(frame);actions.pack(fill='x',pady=8)
        ttk.Button(actions,text='Thêm pha',command=add).pack(side='left')
        ttk.Button(actions,text='Xóa pha chọn',command=remove).pack(side='left',padx=6)
        ttk.Button(actions,text='Lưu bản thiết kế JSON...',command=save).pack(side='left',padx=6)
        desc=tk.Text(frame,height=8,wrap='word');desc.pack(fill='both',expand=True)
        desc.insert('1.0','M22 chỉ lưu dữ liệu phác thảo. Chưa có code thực thi theo timeline/hitbox.\n'
                     'Motion index không tự động tương thích model, skeleton hoặc card donor.\n'
                     'Chỉ có damage trên va chạm thật; chưa có cách inject nhiều phase vào ROM.\n'
                     'Để ghép thật cần map card→animation, tạo dispatcher và test trên BA/RJ.')
        desc.configure(state='disabled');fill()

if __name__=='__main__':
    app=CardStudio();app.mainloop()
