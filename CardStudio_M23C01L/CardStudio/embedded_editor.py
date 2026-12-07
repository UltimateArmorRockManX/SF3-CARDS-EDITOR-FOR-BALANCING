"""Notebook forms: keep editing in one application window."""
import tkinter as tk
from tkinter import ttk
from ui_layout import ScrollFrame


class EmbeddedEditor(ttk.Frame):
    def __init__(self,app,*,scrollable=True):
        self.editor_app=app
        super().__init__(app.tabs)
        self.actions=ttk.Frame(self);self.actions.pack(side='bottom',fill='x')
        if scrollable:
            self.viewport=ScrollFrame(self,fill_height=True);self.viewport.pack(fill='both',expand=True)
            self.content=self.viewport.body
        else:self.content=self
        app.tabs.add(self,text='Chỉnh card');app.tabs.select(self)

    def title(self,value):
        labels={'EffectEditor':'Hiệu ứng','RecoveryEditor':'Hồi HP',
            'SelectedModifierEditor':'Card hỗ trợ','CardPicker':'Chọn card'}
        label=labels.get(type(self).__name__,'Chỉnh card')
        card=getattr(self,'card_id',None)
        self.editor_app.tabs.tab(self,text=label+(f' ID{card}' if card else ''))

    # Kept for callers of the former window API; these forms have no new window.
    def geometry(self,*_):pass
    def minsize(self,*_):pass
    def transient(self,*_):pass
    def withdraw(self):pass
    def lift(self,*_):self.editor_app.tabs.select(self)

    def destroy(self):
        try:self.editor_app.tabs.forget(self)
        except tk.TclError:pass
        super().destroy()
