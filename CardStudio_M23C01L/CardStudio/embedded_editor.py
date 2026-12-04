"""Notebook forms: keep editing in one application window."""
import tkinter as tk
from tkinter import ttk


class EmbeddedEditor(ttk.Frame):
    def __init__(self,app):
        self.editor_app=app
        super().__init__(app.tabs)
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
