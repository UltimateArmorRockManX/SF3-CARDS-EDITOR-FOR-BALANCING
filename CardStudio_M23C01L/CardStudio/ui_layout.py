"""Compact Tk layouts and pointer-local scrolling for editor forms."""
import tkinter as tk
from tkinter import ttk

def enable_dpi_awareness():
    import os
    if os.name=='nt':
        import ctypes
        try:ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError,OSError):pass


class ScrollFrame(ttk.Frame):
    def __init__(self,parent,*,fill_height=False,**kw):
        super().__init__(parent,**kw)
        self.fill_height=fill_height
        self.canvas=tk.Canvas(self,width=1,height=1,highlightthickness=0,takefocus=False)
        self.bar=ttk.Scrollbar(self,orient='vertical',command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.bar.set)
        self.bar.pack(side='right',fill='y');self.canvas.pack(side='left',fill='both',expand=True)
        self.body=ttk.Frame(self.canvas)
        self.item=self.canvas.create_window((0,0),window=self.body,anchor='nw')
        self.body.bind('<Configure>',self._layout,add='+')
        self.canvas.bind('<Configure>',self._layout,add='+')

    def _layout(self,event=None):
        width=max(1,self.canvas.winfo_width())
        def wrap(parent):
            for child in parent.winfo_children():
                if isinstance(child,ScrollFrame):continue
                if isinstance(child,ttk.Label):
                    limit=getattr(child,'_layout_wrap_limit',int(float(str(child.cget('wraplength') or 0))))
                    if limit:
                        child._layout_wrap_limit=limit
                        target=min(limit,max(120,width-24))
                        if int(float(str(child.cget('wraplength'))))!=target:child.configure(wraplength=target)
                wrap(child)
        wrap(self.body)
        options=dict(width=width)
        if self.fill_height:options['height']=max(self.body.winfo_reqheight(),self.canvas.winfo_height())
        self.canvas.itemconfigure(self.item,**options)
        self.canvas.configure(scrollregion=self.canvas.bbox('all'))


def install_scrolling(root):
    """Route wheel input to the nearest scrollable viewport under the pointer.

    Native controls retain their values: scrolling over a combo/spinbox scrolls
    the form rather than accidentally changing a card or numeric setting.
    Inner text/lists scroll first; at an edge the surrounding form can scroll.
    """
    tag='CardStudioWheel'+str(id(root));residual={}
    def route(event):
        widget=event.widget
        if getattr(event,'x_root',-1)>=0 and getattr(event,'y_root',-1)>=0:
            widget=root.winfo_containing(event.x_root,event.y_root) or widget
        if getattr(event,'num',None) in (4,5):amount=-3 if event.num==4 else 3
        elif getattr(event,'delta',0):
            amount=-event.delta/40
        else:amount=0
        while widget is not None:
            if isinstance(widget,(tk.Canvas,tk.Text,tk.Listbox,ttk.Treeview)):
                try:
                    first,last=widget.yview()
                    if (amount<0 and first>0) or (amount>0 and last<1):
                        value=residual.get(str(widget),0)+amount;units=int(value)
                        residual[str(widget)]=value-units
                        if units:widget.yview_scroll(units,'units')
                        return 'break'
                except tk.TclError:pass
            widget=getattr(widget,'master',None)
        return 'break'
    def register(event):
        widget=event.widget
        if tag not in widget.bindtags():widget.bindtags((tag,*widget.bindtags()))
    for sequence in ('<MouseWheel>','<Button-4>','<Button-5>'):root.bind_class(tag,sequence,route)
    root.bind('<Map>',register,add='+')
    root.scroll_wheel=route


def fit_window(root):
    width=min(1180,max(900,root.winfo_screenwidth()-64))
    height=min(760,max(560,root.winfo_screenheight()-120))
    x=max(12,(root.winfo_screenwidth()-width)//2)
    y=max(12,(root.winfo_screenheight()-height)//2-24)
    root.geometry(f'{width}x{height}+{x}+{y}');root.minsize(900,560)
