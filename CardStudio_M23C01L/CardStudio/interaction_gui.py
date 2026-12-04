"""Read-only conditional-card interaction investigator tab for Card Studio M22."""
from __future__ import annotations
import json
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from card_interactions import parse_ids, evaluate, save_draft, FAMILIES

SAMPLES={
 'Edogiri — 1 card':('96','96'),
 'Edogiri — 2 variants':('96,97','96,97'),
 'Edogiri — 3 variants':('96,97,98','96,97,98'),
 'Edogiri — X + 2 variants':('304,96,98','304,96,98'),
 'Jack NOT boosted — Virgo only visible':('163,160','163'),
 'Queen NOT boosted — Jack only visible':('160,163','160'),
 'Jack + Queen both selected — boosted':('163,160','163,160'),
 'Jack alone':('163','163'),
}

def render_interaction_tab(studio):
    tab=studio.tab_interactions
    ttk.Label(tab,text='M22-B — Tương tác giữa card (nghiên cứu, KHÔNG vá ROM)',
              font=('Arial',12,'bold')).pack(anchor='w')
    ttk.Label(tab,text='Dữ liệu giả thuyết đối chiếu guide + người chơi; chưa truy được handler trong ARM9.',
              foreground='#934').pack(anchor='w',pady=(4,8))
    desc=ttk.LabelFrame(tab,text='Nhóm ID JP Rev.01 đã nhận diện',padding=8)
    desc.pack(fill='x')
    for group,ids in FAMILIES.items():
        ttk.Label(desc,text=f'{group}: '+', '.join(map(str,ids))).pack(anchor='w')
    frm=ttk.Frame(tab);frm.pack(fill='x',pady=(8,5))
    sample=tk.StringVar(value='Edogiri — 3 variants')
    ttk.Label(frm,text='Kịch bản').grid(row=0,column=0,sticky='w')
    cb=ttk.Combobox(frm,textvariable=sample,values=list(SAMPLES),width=40,state='readonly')
    cb.grid(row=0,column=1,columnspan=2,sticky='ew',padx=4)
    visible=tk.StringVar(value='96,97,98')
    selected=tk.StringVar(value='96,97,98')
    ttk.Label(frm,text='Tất cả card hiện trên Custom Screen').grid(row=1,column=0,sticky='w',pady=4)
    ttk.Entry(frm,textvariable=visible,width=45).grid(row=1,column=1,columnspan=2,sticky='ew',padx=4)
    ttk.Label(frm,text='Card đã chọn ĐƯA VÀO BATTLE, theo thứ tự').grid(row=2,column=0,sticky='w',pady=4)
    ttk.Entry(frm,textvariable=selected,width=45).grid(row=2,column=1,columnspan=2,sticky='ew',padx=4)
    frm.columnconfigure(1,weight=1)
    out=tk.Text(tab,wrap='word',font=('Consolas',10));out.pack(fill='both',expand=True,pady=(4,5))
    state={'report':None}
    def choose(*_):
        a,b=SAMPLES[sample.get()];visible.set(a);selected.set(b);preview()
    def preview():
        try:
            report=evaluate(parse_ids(visible.get()),parse_ids(selected.get()))
            state['report']=report
            out.delete('1.0','end')
            out.insert('1.0',json.dumps(report,ensure_ascii=False,indent=2))
            studio.info('M22-B: Đã tính giả thuyết tương tác; KHÔNG ghi vào ROM')
        except Exception as e:
            state['report']=None
            messagebox.showerror('Dữ liệu thử nghiệm không hợp lệ',str(e),parent=studio)
    def save():
        if not state['report']:return messagebox.showwarning('Chưa có dữ liệu','Chạy xem trước trước khi lưu',parent=studio)
        p=filedialog.asksaveasfilename(parent=studio,title='Lưu kịch bản khảo sát (không ghi ROM)',defaultextension='.json',initialfile='M22B_INTERACTION_DRAFT.json',filetypes=[('JSON','*.json')])
        if p:save_draft(Path(p),state['report']);studio.info('Đã lưu kịch bản JSON nghiên cứu, không ghi ROM')
    line=ttk.Frame(tab);line.pack(fill='x')
    ttk.Button(line,text='Xem trước điều kiện',command=preview).pack(side='left')
    ttk.Button(line,text='Lưu kịch bản JSON...',command=save).pack(side='left',padx=5)
    cb.bind('<<ComboboxSelected>>',choose)
    studio.interaction_visible=visible;studio.interaction_selected=selected;studio.interaction_result=out
    studio.preview_interaction=preview;studio.interaction_state=state
    preview()
