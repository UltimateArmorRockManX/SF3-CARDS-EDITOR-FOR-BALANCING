"""Keep card selection inside the editor notebook form."""
import tkinter as tk
from tkinter import ttk
from card_names import card_label
from copy import deepcopy
import base64,json


class ProjectSession:
    """Working edits are separate from the last opened/saved project snapshot."""

    def reset_edit_session(self):
        self._saved_project=deepcopy(self.project)
        self._card_form_baseline=None

    def card_form_state(self):
        return dict(name=self.name_var.get(),damage=self.power_var.get(),
            description=self.desc.get('1.0','end-1c'),donor=self.donor_var.get(),
            advanced=self.advanced.get('1.0','end-1c'),card_class=self.card_class_var.get(),
            white=self.white_card_var.get(),element=self.element_var.get(),
            attributes={k:v.get() for k,v in self.card_attribute_vars.items()},art=self.art_png)

    def remember_card_form(self):
        self._card_form_baseline=self.card_form_state()

    def stage_form_draft(self):
        """Capture changed fields only; reading a form must not create overrides."""
        old=getattr(self,'_card_form_baseline',None)
        if old is None or self.loaded_card_id is None or not self.rom_editable:return True
        now=self.card_form_state()
        if now==old:return True
        from editor_core import validate_project,codec
        card=str(self.loaded_card_id)
        if card=='399' and self.custom_slot_empty():return True
        candidate=deepcopy(self.project);entry=candidate['cards'].setdefault(card,{})
        if now['name']!=old['name']:
            entry['name']=now['name'].strip();codec().encode_text(entry['name'])
        if now['description']!=old['description']:
            entry['description']=now['description'].rstrip('\n');codec().encode_text(entry['description'])
        if now['damage']!=old['damage']:entry['damage']=int(now['damage'])
        if now['donor']!=old['donor']:
            if now['donor'].strip():entry['effect_donor']=int(now['donor'])
            else:entry.pop('effect_donor',None)
        if now['advanced']!=old['advanced']:
            value=json.loads(now['advanced']) if now['advanced'].strip() else {}
            if value:entry['advanced']=value
            else:entry.pop('advanced',None)
        if any(now[k]!=old[k] for k in ('card_class','white','element','attributes')):
            entry.update(self.card_type_changes(int(card),entry))
        if now['art']!=old['art']:
            if now['art']:entry['art_png_b64']=base64.b64encode(now['art']).decode('ascii')
            else:entry.pop('art_png_b64',None)
        validate_project(candidate);self.validate_source_library(candidate)
        self.project=candidate;self.remember_card_form()
        return True

    def flush_current_card(self):
        """Collect both the card-data form and its embedded effect editor."""
        if getattr(self,'_collecting_edits',False):return True
        self._collecting_edits=True
        try:
            if self.loaded_card_id is not None:self.id_var.set(str(self.loaded_card_id))
            self.stage_form_draft()
            dialog=getattr(self,'effect_editor',None)
            if dialog is not None and dialog.winfo_exists() and dialog.is_dirty():
                if not dialog.apply():return False
            self.remember_card_form()
            return True
        except (ValueError,KeyError,TypeError) as exc:
            self.error(exc);return False
        finally:self._collecting_edits=False

    def pending_cards(self):
        saved=getattr(self,'_saved_project',self.project).get('cards',{})
        cards=self.project.get('cards',{})
        pending={k for k in saved.keys()|cards.keys() if saved.get(k)!=cards.get(k) or (k in saved)!=(k in cards)}
        old=getattr(self,'_card_form_baseline',None)
        if self.loaded_card_id is not None:
            if old is not None and old!=self.card_form_state():pending.add(str(self.loaded_card_id))
            dialog=getattr(self,'effect_editor',None)
            if dialog is not None and dialog.winfo_exists():
                try:
                    if dialog.is_dirty():pending.add(str(dialog.card_id))
                except (ValueError,KeyError):pending.add(str(dialog.card_id))
        return pending

    def has_unsaved_changes(self):
        return self.project!=getattr(self,'_saved_project',self.project) or bool(self.pending_cards())

    def update_edit_status(self):
        from ui_i18n import tr
        count=len(self.pending_cards())
        text=tr('Unsaved: {count} cards').format(count=count) if count else tr('Unsaved project settings') if self.has_unsaved_changes() else tr('All changes saved')
        self.edit_status_var.set(text)
        self._edit_status_after=self.after(500,self.update_edit_status)

    def destroy(self):
        timer=getattr(self,'_edit_status_after',None)
        if timer is not None:
            self.after_cancel(timer);self._edit_status_after=None
        super().destroy()

    def _reload_session_views(self,reopen=False):
        self.close_card_forms();self._card_form_baseline=None
        self.experimental_var.set(self.project.get('experimental_extended',False))
        self.sync_native_controls();self.sync_pipeline_controls();self.load_card();self.damage_editor.refresh()
        if reopen and not (self.loaded_card_id==399 and self.custom_slot_empty()):self.open_effect_editor()

    def discard_current_card(self):
        if self.loaded_card_id is None:return
        card=str(self.loaded_card_id);saved=self._saved_project['cards']
        if card in saved:self.project['cards'][card]=deepcopy(saved[card])
        else:self.project['cards'].pop(card,None)
        dialog=getattr(self,'effect_editor',None)
        reopen=dialog is not None and dialog.winfo_exists() and self.tabs.select()==str(dialog)
        self.id_var.set(card);self._reload_session_views(reopen)
        from ui_i18n import tr
        self.info(tr('Reverted {card} to the last saved or opened project.').format(card=card_label(int(card))))

    def discard_all_changes(self):
        dialog=getattr(self,'effect_editor',None)
        reopen=dialog is not None and dialog.winfo_exists() and self.tabs.select()==str(dialog)
        self.project=deepcopy(self._saved_project);self._reload_session_views(reopen)
        self.info('Reverted all edits to the last saved or opened project.')

    def close_active_editor(self,dialog):
        if self.flush_current_card():dialog.destroy()

    def confirm_session_change(self):
        if not self.has_unsaved_changes():return True
        from tkinter import messagebox
        from ui_i18n import tr
        answer=messagebox.askyesnocancel(tr('Unsaved changes'),
            tr('Save all edits before continuing?\nYes: save project. No: discard edits. Cancel: keep editing.'),parent=self)
        return self.save_project() if answer is True else answer is False

    def request_close(self):
        if self.confirm_session_change():self.destroy()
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
