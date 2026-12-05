"""Offline Tk presentation translations; project values never pass through a translator.

Labels use translated display variables. Combo boxes keep a separate raw variable,
so their existing validation and enum mappings continue to see the original values.
"""
from functools import lru_cache
import json, os, re, weakref, unicodedata
from pathlib import Path
import tkinter as tk
from tkinter import ttk

LANGUAGES={'en':'English','vi':'Tiếng Việt','es':'Español','fr':'Français','ja':'日本語','zh-CN':'简体中文'}
_language='en'
_installed=False
_rendering=False
_widgets=weakref.WeakSet()
_menus=weakref.WeakSet()
_notebooks=weakref.WeakSet()
_trees=weakref.WeakSet()
_windows=weakref.WeakSet()
_reports=weakref.WeakSet()

@lru_cache(maxsize=1)
def catalog():
    path=Path(__file__).with_name('ui_languages.json')
    data=json.loads(path.read_text(encoding='utf-8'))
    if data.get('schema')!='sf3-ui-languages-v1':raise ValueError('Invalid UI language catalog')
    return data['translations']

@lru_cache(maxsize=8)
def _phrases(language):
    rows=dict(catalog().get('en',{}));rows.update(catalog().get(language,{}))
    # Vietnamese also uses Latin-1 letters (e.g. Mù, Xóa, Tên). Checking
    # U+0100 and above alone left those labels and f-string fragments behind.
    keys=[s for s in rows if s.strip() and any(ord(c)>127 and 'LATIN' in unicodedata.name(c,'') and c.isalpha() for c in s)]
    return re.compile('|'.join(r'(?<!\w)'+re.escape(s)+r'(?!\w)' if len(s.strip())==1 else re.escape(s) for s in sorted(keys,key=len,reverse=True))),rows

def tr(text,language=None):
    if not isinstance(text,str):return text
    language=language or _language
    if not text:return text
    if language=='vi':
        rows=catalog().get('vi',{})
        return rows.get(text,text)
    pattern,rows=_phrases(language)
    if text in rows:return rows[text]
    return pattern.sub(lambda m:rows[m.group(0)],text)

def settings_path():
    override=os.environ.get('SF3_CARDSTUDIO_SETTINGS')
    if override:return Path(override)
    base=Path(os.environ.get('LOCALAPPDATA') or os.environ.get('XDG_CONFIG_HOME') or Path.home()/'.config')
    return base/'SF3CardStudio'/'settings.json'

def saved_language():
    try:
        value=json.loads(settings_path().read_text(encoding='utf-8')).get('ui_language','en')
        return value if value in LANGUAGES else 'en'
    except (OSError,ValueError,TypeError,AttributeError):return 'en'

def current_language():return _language

def set_language(language,persist=True):
    global _language,_rendering
    if language not in LANGUAGES:raise ValueError('Unsupported interface language: '+str(language))
    _language=language
    if persist:
        path=settings_path()
        try:
            path.parent.mkdir(parents=True,exist_ok=True)
            old=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
            if not isinstance(old,dict):old={}
        except (OSError,ValueError):old={}
        old['ui_language']=language
        try:
            path.parent.mkdir(parents=True,exist_ok=True)
            temporary=path.with_suffix('.json.tmp');temporary.write_text(json.dumps(old,indent=2)+'\n',encoding='utf-8')
            temporary.replace(path)
        except OSError:pass # Read-only installations still allow changing this session.
    _rendering=True
    try:
        for widget in list(_widgets):
            try:
                if not widget.winfo_exists():continue
                for key,value in getattr(widget,'_i18n_labels',{}).items():widget.configure(**{key:tr(value)})
                proxy=getattr(widget,'_i18n_proxy',None)
                if proxy:proxy.refresh()
            except tk.TclError:continue
        for menu in list(_menus):
            for index,label in getattr(menu,'_i18n_entries',{}).items():
                try:menu.entryconfigure(index,label=tr(label))
                except tk.TclError:pass
        for book in list(_notebooks):
            for tab,label in getattr(book,'_i18n_tabs',{}).items():
                try:book.tab(tab,text=tr(label))
                except tk.TclError:pass
        for tree in list(_trees):
            try:
                for col,label in getattr(tree,'_i18n_headings',{}).items():tree.heading(col,text=tr(label))
                for iid,row in getattr(tree,'_i18n_rows',{}).items():
                    if tree.exists(iid):tree.item(iid,**{k:tuple(tr(str(v)) for v in val) if k=='values' else tr(val) for k,val in row.items()})
            except tk.TclError:pass
        for window in list(_windows):
            try:window.title(tr(window._i18n_title))
            except tk.TclError:pass
        for widget in list(_reports):
            try:
                state=widget.cget('state');position=widget.yview()
                widget.configure(state='normal');_text_delete(widget,'1.0','end')
                _text_insert(widget,'1.0',tr(getattr(widget,'_i18n_report_source','')))
                widget.configure(state=state)
                if position:widget.yview_moveto(position[0])
            except tk.TclError:pass
    finally:_rendering=False

class _DisplayVariable:
    def __init__(self,widget,raw,combo=False):
        self.widget=weakref.ref(widget);self.raw=raw if isinstance(raw,tk.Variable) else tk.StringVar(master=widget,name=str(raw))
        self.display=tk.StringVar(master=widget);self.combo=combo;self.values=();self.busy=False
        self.raw_trace=self.raw.trace_add('write',self.from_raw)
        self.display_trace=self.display.trace_add('write',self.to_raw) if combo else None
        def bind_cleanup():
            try:
                if widget.winfo_exists():widget.bind('<Destroy>',self.close,add='+')
            except tk.TclError:pass
        widget.after_idle(bind_cleanup);self.from_raw()
    def from_raw(self,*_):
        if self.busy:return
        self.busy=True
        try:self.display.set(tr(self.raw.get()))
        finally:self.busy=False
    def to_raw(self,*_):
        if self.busy:return
        self.busy=True
        try:
            value=self.display.get()
            # Prefer the current raw value when translated labels collide.
            original=self.raw.get()
            if tr(original)==value:return
            value=next((s for s in self.values if tr(s)==value),value)
            self.raw.set(value)
        finally:self.busy=False
    def refresh(self):
        widget=self.widget()
        if self.combo and widget:widget.configure(values=tuple(tr(v) for v in self.values))
        self.from_raw()
    def close(self,event):
        if event.widget is not self.widget():return
        try:self.raw.trace_remove('write',self.raw_trace)
        except tk.TclError:pass

def report_text(widget):
    """Opt a read-only report into translation. Never use on card text or JSON editors."""
    widget._i18n_report_source='';_reports.add(widget);return widget

def install(language=None):
    global _installed,_language,_text_insert,_text_delete
    if language is not None:_language=language
    if _installed:return
    _installed=True
    original_options=tk.Misc._options
    def options(widget,cnf,kw=None):
        values=tk._cnfmerge((cnf,kw)) if kw else dict(cnf)
        if not values:return original_options(widget,values)
        values=dict(values)
        if not _rendering:
            special=isinstance(widget,(tk.Menu,ttk.Notebook,ttk.Treeview))
            for key in ('text','label','title','message','detail'):
                if key in values and isinstance(values[key],str):
                    if key=='text' and not special:
                        if not hasattr(widget,'_i18n_labels'):widget._i18n_labels={}
                        widget._i18n_labels[key]=values[key];_widgets.add(widget)
                    values[key]=tr(values[key])
            combo=isinstance(widget,ttk.Combobox)
            display_only=isinstance(widget,(ttk.Label,tk.Label))
            if (combo or display_only) and values.get('textvariable'):
                proxy=getattr(widget,'_i18n_proxy',None)
                if proxy is None or str(proxy.raw)!=str(values['textvariable']):
                    proxy=_DisplayVariable(widget,values['textvariable'],combo)
                    widget._i18n_proxy=proxy;_widgets.add(widget)
                values['textvariable']=proxy.display
            if combo and 'values' in values:
                proxy=getattr(widget,'_i18n_proxy',None)
                if proxy:
                    seq=values['values'];proxy.values=tuple(str(s) for s in (widget.tk.splitlist(seq) if isinstance(seq,str) else seq))
                    values['values']=tuple(tr(s) for s in proxy.values)
        return original_options(widget,values)
    tk.Misc._options=options
    old_title=tk.Wm.wm_title
    def title(widget,string=None):
        if string is not None and not _rendering:widget._i18n_title=string;_windows.add(widget);string=tr(string)
        return old_title(widget,string)
    tk.Wm.title=tk.Wm.wm_title=title
    old_add=tk.Menu.add;old_entry=tk.Menu.entryconfigure
    def add(menu,itemType,cnf={},**kw):
        raw=dict(cnf,**kw);result=old_add(menu,itemType,cnf,**kw)
        if 'label' in raw:
            if not hasattr(menu,'_i18n_entries'):menu._i18n_entries={}
            menu._i18n_entries[menu.index('end')]=raw['label'];_menus.add(menu)
        return result
    def entry(menu,index,cnf=None,**kw):
        raw=dict(cnf or {},**kw)
        if 'label' in raw and not _rendering:
            if not hasattr(menu,'_i18n_entries'):menu._i18n_entries={}
            menu._i18n_entries[menu.index(index)]=raw['label'];_menus.add(menu)
        return old_entry(menu,index,cnf,**kw)
    tk.Menu.add=add;tk.Menu.entryconfigure=tk.Menu.entryconfig=entry
    def remember_tab(book,child,kw):
        if 'text' in kw and not _rendering:
            if not hasattr(book,'_i18n_tabs'):book._i18n_tabs={}
            key=str(child)
            if key.isdecimal():key=book.tabs()[int(key)]
            book._i18n_tabs[key]=kw['text'];_notebooks.add(book)
    old_book_add=ttk.Notebook.add;old_book_insert=ttk.Notebook.insert;old_tab=ttk.Notebook.tab
    def tab_options(kw):
        # ttk tab/heading commands format options directly; they never call
        # Misc._options, unlike ordinary widget labels and configure().
        return dict(kw,text=tr(kw['text'])) if 'text' in kw and not _rendering else kw
    def book_add(book,child,**kw):remember_tab(book,child,kw);return old_book_add(book,child,**tab_options(kw))
    def book_insert(book,pos,child,**kw):remember_tab(book,child,kw);return old_book_insert(book,pos,child,**tab_options(kw))
    def tab(book,tab_id,option=None,**kw):remember_tab(book,tab_id,kw);return old_tab(book,tab_id,option,**tab_options(kw))
    ttk.Notebook.add=book_add;ttk.Notebook.insert=book_insert;ttk.Notebook.tab=tab
    old_heading=ttk.Treeview.heading;old_insert=ttk.Treeview.insert;old_item=ttk.Treeview.item;old_delete=ttk.Treeview.delete
    def heading(tree,column,option=None,**kw):
        if 'text' in kw and not _rendering:
            if not hasattr(tree,'_i18n_headings'):tree._i18n_headings={}
            tree._i18n_headings[column]=kw['text'];_trees.add(tree)
        return old_heading(tree,column,option,**tab_options(kw))
    def tree_insert(tree,parent,index,iid=None,**kw):
        raw={k:kw[k] for k in ('text','values') if k in kw}
        shown={k:tuple(tr(str(v)) for v in value) if k=='values' else tr(value) for k,value in raw.items()}
        result=old_insert(tree,parent,index,iid,**dict(kw,**shown))
        if not hasattr(tree,'_i18n_rows'):tree._i18n_rows={}
        tree._i18n_rows[result]=raw;_trees.add(tree);return result
    def item(tree,item,option=None,**kw):
        if kw and not _rendering:
            raw={k:kw[k] for k in ('text','values') if k in kw}
            if not hasattr(tree,'_i18n_rows'):tree._i18n_rows={}
            tree._i18n_rows.setdefault(item,{}).update(raw);_trees.add(tree)
            kw=dict(kw,**{k:tuple(tr(str(v)) for v in value) if k=='values' else tr(value) for k,value in raw.items()})
        result=old_item(tree,item,option,**kw)
        if not kw:
            raw=getattr(tree,'_i18n_rows',{}).get(item,{})
            if option in raw:return raw[option]
            if isinstance(result,dict):result.update(raw)
        return result
    def tree_delete(tree,*items):
        rows=getattr(tree,'_i18n_rows',{})
        def forget(iid):
            for child in tree.get_children(iid):forget(child)
            rows.pop(iid,None)
        for iid in items:forget(iid)
        return old_delete(tree,*items)
    ttk.Treeview.heading=heading;ttk.Treeview.insert=tree_insert;ttk.Treeview.item=item;ttk.Treeview.delete=tree_delete
    _text_insert=tk.Text.insert;_text_delete=tk.Text.delete
    def text_insert(widget,index,chars,*args):
        if widget in _reports and not _rendering:
            raw=str(chars)
            if str(index)=='1.0':widget._i18n_report_source=raw
            else:widget._i18n_report_source+=raw
            chars=tr(raw)
        return _text_insert(widget,index,chars,*args)
    def text_delete(widget,index1,index2=None):
        if widget in _reports and str(index1)=='1.0' and str(index2)=='end' and not _rendering:widget._i18n_report_source=''
        return _text_delete(widget,index1,index2)
    tk.Text.insert=text_insert;tk.Text.delete=text_delete
