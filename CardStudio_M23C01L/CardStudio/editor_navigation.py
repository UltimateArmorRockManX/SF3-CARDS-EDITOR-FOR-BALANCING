"""Keep card selection inside the editor notebook form."""
import tkinter as tk
from tkinter import ttk
from card_names import card_label
def add_card_navigation(parent,app,card_id):
    # The application selector stays visible above every embedded editor.
    # Reuse it rather than repeating a second card toolbar in each form.
    if hasattr(app,'card_choice_var'):return app.card_choice_var
    bar=ttk.Frame(parent);bar.pack(fill='x',pady=(0,8))
    ttk.Label(bar,text='Card đang sửa').pack(side='left')
    choice=tk.StringVar(value=card_label(card_id))
    box=ttk.Combobox(bar,textvariable=choice,values=app.card_labels,width=36);box.pack(side='left',padx=7)
    def choose(*_):
        text=choice.get().split(' — ',1)[0].strip()
        if text.isdecimal():app.switch_effect_card(int(text))
        else:app.info('Chọn ID và tên card trong danh sách.')
    box.bind('<<ComboboxSelected>>',choose);box.bind('<Return>',choose)
    for text,delta in [('‹',-1),('›',1)]:
        ttk.Button(bar,text=text,width=3,command=lambda d=delta:app.switch_effect_card(max(1,min(406,card_id+d)))).pack(side='left',padx=2)
    ttk.Label(bar,text='Ô đang sửa được lưu vào project khi đổi card.',foreground='#456').pack(side='left',padx=8)
    return choice
