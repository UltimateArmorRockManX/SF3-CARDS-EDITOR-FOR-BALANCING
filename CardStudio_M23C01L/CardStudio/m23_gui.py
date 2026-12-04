"""Tk tab for M23 research preview. Never writes a ROM or .sav."""
from __future__ import annotations
import json
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from pathlib import Path
from m23_state_engine import evaluate_snapshot,evaluate_composition,damage_from_observed_hits

PRESETS={
 'Bushido — 3 visible, 1 committed: no bonus': {'snapshot':{'visible_ids':[96,97,98],'selected_ids':[96],'active_id':96}},
 'Wingblade — RRL': {'snapshot':{'visible_ids':[196],'selected_ids':[196],'active_id':196,'secret_input':'RRL'}},
 'Smile Coin — 1111 HP':{'snapshot':{'visible_ids':[41],'selected_ids':[41],'active_id':41,'user_hp':1111}},
 'Jack/Queen — both committed':{'snapshot':{'visible_ids':[160,163],'selected_ids':[160,163],'active_id':160}},
 'Earth Thunder — entity cap':{'snapshot':{'visible_ids':[1],'selected_ids':[1],'active_id':1,'card_alias':'earth thunder','alive_thunderballs':8}},
 'Card Revive — Wingblade input':{'snapshot':{'visible_ids':[1],'selected_ids':[1],'active_id':1,'card_alias':'card revive','last_used':{'id':196,'owner':'self','secret_input':'LLR'}}},
}


def render_m23_tab(studio):
    pane=studio.tab_m23
    ttk.Label(pane,text='M23 — Battle State & Conditional Effect Lab',font=('Arial',12,'bold')).pack(anchor='w')
    ttk.Label(pane,text='Chỉ card đã chọn ĐƯA VÀO BATTLE mới kích hoạt. Chưa vá handler/animation vào ROM.',foreground='#943').pack(anchor='w',pady=3)
    controls=ttk.Frame(pane);controls.pack(fill='x',pady=6)
    choice=tk.StringVar(value=next(iter(PRESETS)))
    combo=ttk.Combobox(controls,textvariable=choice,state='readonly',values=list(PRESETS),width=35)
    combo.pack(side='left')
    ed=ttk.Frame(pane);ed.pack(fill='both',expand=True)
    left=ttk.Frame(ed);left.pack(side='left',fill='both',expand=True)
    right=ttk.Frame(ed);right.pack(side='left',fill='both',expand=True,padx=(10,0))
    ttk.Label(left,text='Snapshot / Composer JSON (có thể chỉnh)').pack(anchor='w')
    input_text=tk.Text(left,font=('Consolas',9),height=22,wrap='none');input_text.pack(fill='both',expand=True)
    ttk.Label(right,text='Giả thuyết kích hoạt / tổng hit *ứng viên*').pack(anchor='w')
    output=tk.Text(right,font=('Consolas',9),height=22,wrap='word',state='disabled');output.pack(fill='both',expand=True)
    summary=tk.StringVar(value='Chỉ xem trước. Số hit không chứng minh đã trúng mục tiêu.')
    ttk.Label(pane,textvariable=summary,foreground='#356').pack(anchor='w',pady=5)
    timeline=tk.Canvas(pane,height=80,background='#f4f5f5',highlightthickness=1,highlightbackground='#aaa')
    timeline.pack(fill='x',pady=4)
    def render_timeline(phases):
        timeline.delete('all')
        if not phases:
            timeline.create_text(12,32,anchor='w',text='Chưa có phases; mở ví dụ Composer JSON để thấy timeline.')
            return
        end=max(p['start_frame']+p['duration_frames'] for p in phases)
        width=max(400,timeline.winfo_width()-24);usable=width-60
        for i,p in enumerate(phases):
            y=10+(i%3)*23;x0=48+int(usable*p['start_frame']/max(1,end));x1=x0+max(5,int(usable*p['duration_frames']/max(1,end)))
            timeline.create_rectangle(x0,y,x1,y+17,outline='#345',fill=('#bfd7e8' if i%2==0 else '#dceac9'))
            timeline.create_text(x0+3,y+9,text=p['key'][:20],anchor='w',font=('Arial',8))
        timeline.create_text(4,9,anchor='w',text='Frame',font=('Arial',8))
    def load_preset(*_):
        input_text.delete('1.0','end');input_text.insert('1.0',json.dumps(PRESETS[choice.get()],indent=2,ensure_ascii=False))
    def read_json():return json.loads(input_text.get('1.0','end'))
    def calculate():
        try:
            data=read_json()
            if not isinstance(data,dict) or 'snapshot' not in data:raise ValueError('JSON cần có snapshot')
            h=evaluate_snapshot(data['snapshot'],bushido_count_mode=data.get('bushido_count_mode','selected'),smile_cap_mode=data.get('smile_cap_mode','both'))
            result={'hypotheses':h}
            phases=[]
            if 'composition' in data:
                c=evaluate_composition(data['composition'],data['snapshot'])
                phases=c['phases'];result['composition']=c
                if 'observed_hits' in data:result['observations']=damage_from_observed_hits(c,data['observed_hits'])
            output.configure(state='normal');output.delete('1.0','end');output.insert('1.0',json.dumps(result,indent=2,ensure_ascii=False));output.configure(state='disabled')
            render_timeline(phases)
            summary.set(f"{len(h['hypotheses'])} nhóm giả thuyết; {len(phases)} pha; {sum(p['hit_count_candidate'] for p in phases)} hit *ứng viên*. Battle native: CHƯA XÁC MINH.")
        except Exception as ex:messagebox.showerror('M23 JSON/condition',str(ex),parent=studio)
    def load_file():
        fn=filedialog.askopenfilename(parent=studio,filetypes=[('JSON', '*.json')])
        if not fn:return
        try:
            txt=Path(fn).read_text(encoding='utf-8-sig');json.loads(txt)
            input_text.delete('1.0','end');input_text.insert('1.0',txt)
        except Exception as exc:messagebox.showerror('M23 file',str(exc),parent=studio)
    def save_file():
        try:val=read_json()
        except Exception as exc:return messagebox.showerror('M23 JSON',str(exc),parent=studio)
        fn=filedialog.asksaveasfilename(parent=studio,defaultextension='.json',filetypes=[('JSON','*.json')])
        if fn:
            path=Path(fn)
            if path.suffix.lower()!='.json':return messagebox.showerror('M23','Chỉ cho phép file JSON',parent=studio)
            path.write_text(json.dumps(val,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    ttk.Button(controls,text='Nạp ví dụ',command=load_preset).pack(side='left',padx=5)
    ttk.Button(controls,text='Mở JSON...',command=load_file).pack(side='left',padx=5)
    ttk.Button(controls,text='Lưu JSON...',command=save_file).pack(side='left',padx=5)
    ttk.Button(controls,text='Xem kết quả',command=calculate).pack(side='left',padx=5)
    load_preset();calculate()
