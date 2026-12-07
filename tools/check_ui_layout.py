"""Focused compact-window and wheel checks; optional owned ROM stays in RAM."""
import argparse,json,os,sys,unittest
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'CardStudio_M23C01L/CardStudio'))
from ui_layout import enable_dpi_awareness,ScrollFrame,install_scrolling
enable_dpi_awareness()
import tkinter as tk
from tkinter import ttk

ROM=None
CAPTURES=None

class LayoutChecks(unittest.TestCase):
    def test_wheel_scrolls_the_form_without_changing_a_combo_value(self):
        root=tk.Tk();root.geometry('420x240+20+20');install_scrolling(root)
        try:
            frame=ScrollFrame(root);frame.pack(fill='both',expand=True)
            value=tk.StringVar(value='A');box=ttk.Combobox(frame.body,textvariable=value,values=['A','B'],state='readonly');box.pack()
            ttk.Label(frame.body,text='Scrollable content\n'*70).pack();root.update()
            before=frame.canvas.yview();box.event_generate('<MouseWheel>',delta=-120,x=3,y=3);root.update()
            self.assertEqual(value.get(),'A');self.assertGreater(frame.canvas.yview()[0],before[0])
            frame.canvas.yview_moveto(.5);root.update();before=frame.canvas.yview()[0]
            for _ in range(4):root.scroll_wheel(SimpleNamespace(widget=box,delta=15,num=None,x_root=-1,y_root=-1))
            self.assertLess(frame.canvas.yview()[0],before)
        finally:root.destroy()

    def test_primary_tabs_and_language_switch_at_small_window(self):
        from card_studio import CardStudio
        from ui_i18n import set_language,tr
        app=CardStudio();app.geometry('900x560+20+20');errors=[];app.report_callback_exception=lambda *args:errors.append(str(args))
        try:
            app.update();before=deepcopy(app.project)
            self.assertNotIn('M22',app.status_var.get())
            self.assertEqual(app.tabs.tab(app.tab_trial,'state'),'normal')
            self.assertEqual(app.tabs.tab(app.tab_native,'state'),'hidden')
            for language in ('en','vi','es','fr','ja','zh-CN'):
                set_language(language,persist=False);app.update()
                self.assertEqual(app.tabs.tab(app.tab_data,'text'),tr('Dữ liệu card'))
                self.assertEqual(app.project,before)
            set_language('en',persist=False);self.assertFalse(errors)
            self.assertLessEqual(app.footer.winfo_y()+app.footer.winfo_height(),app.winfo_height())
        finally:app.destroy()

    def test_all_hit_sections_and_apply_remain_reachable(self):
        if ROM is None:self.skipTest('Use --rom for real card forms')
        from card_studio import CardStudio
        from editor_core import empty_project
        app=CardStudio();errors=[];app.report_callback_exception=lambda *args:errors.append(str(args));app.error=lambda e:errors.append(str(e))
        try:
            app.romdata=ROM;app.rom_var.set('Memory-only card preview');app.project=empty_project();app.id_var.set('1');app.load_card();form=app.open_effect_editor()
            for width,height in ((900,560),(1000,660),(1180,760)):
                app.geometry(f'{width}x{height}+20+20');app.update()
                self.assertLessEqual(form.actions.winfo_y()+form.actions.winfo_height(),form.winfo_height())
                for key,body in form.hit.pages.items():
                    form.hit.sections.select(body.master.master);app.update()
                    self.assertTrue(body.winfo_ismapped(),key)
                form.hit.sections.select(form.hit.pages['damage'].master.master);app.update()
                if CAPTURES:
                    from PIL import ImageGrab
                    ImageGrab.grab(bbox=(app.winfo_rootx(),app.winfo_rooty(),app.winfo_rootx()+width,app.winfo_rooty()+height)).save(CAPTURES/f'effects_{width}x{height}.png')
            before=deepcopy(app.project);self.assertTrue(form.apply());self.assertEqual(app.project,before);self.assertFalse(errors)
        finally:app.destroy()

    def test_edit_and_export_preserve_per_hit_data_and_support_forms(self):
        if ROM is None:self.skipTest('Use --rom for real card forms')
        from card_studio import CardStudio
        from editor_core import empty_project,patch_rom
        from native_module import inspect_module
        app=CardStudio();errors=[];app.report_callback_exception=lambda *args:errors.append(str(args));app.error=lambda e:errors.append(str(e))
        try:
            app.romdata=ROM;app.project=empty_project();app.id_var.set('1');app.load_card();form=app.open_effect_editor()
            form.hit.power.set('33');self.assertTrue(form.apply(),errors)
            self.assertEqual(app.project['cards']['1']['advanced']['multi_hit']['hits'],[dict(power=33)])
            from effect_editor import TRI
            form.hit.flags['break'].set(TRI[1]);self.assertTrue(form.apply(),errors)
            def combos(widget):
                return int(isinstance(widget,ttk.Combobox))+sum(combos(w) for w in widget.winfo_children())
            self.assertEqual(combos(form.hit.pages['guards']),6)
            raw,_=patch_rom(ROM,app.project);self.assertEqual(inspect_module(raw)['programs'][0]['hits'],[dict(power=33,**{'break':True})])
            form.destroy();app.effect_editor=None
            for card in (119,124,150,205,271):
                app.id_var.set(str(card));app.load_card();form=app.open_effect_editor();app.geometry('1000x660+20+20');app.update()
                self.assertIsNotNone(form,errors);self.assertTrue(form.content.winfo_exists())
                before=deepcopy(app.project);self.assertTrue(form.apply());self.assertEqual(app.project,before)
                form.destroy();app.effect_editor=None
            self.assertFalse(errors)
        finally:app.destroy()

class SessionChecks(unittest.TestCase):
    def setUp(self):
        if ROM is None:self.skipTest('Use --rom for card draft checks')
        from card_studio import CardStudio
        self.app=CardStudio();self.errors=[]
        self.app.error=lambda error:self.errors.append(str(error))
        self.app.romdata=ROM;self.app.rompath=Path('owned.nds')
        self.app.id_var.set('1');self.app.load_card()
        self.addCleanup(self.app.destroy)

    def choose(self,card):
        self.app.card_choice_var.set(str(card));self.app.choose_card_label()

    def save(self):
        had_path=self.app.projectpath is not None
        with patch('card_studio.filedialog.asksaveasfilename',return_value='memory-project.json') as prompt,patch.object(Path,'write_text') as write,patch.object(Path,'replace'):
            self.assertTrue(self.app.save_project(),self.errors)
            self.assertEqual(prompt.call_count,0 if had_path else 1)
            return json.loads(write.call_args.args[0])

    def test_multiple_cards_and_active_hit_saved_together_without_apply(self):
        app=self.app;original=deepcopy(app.project)
        first=app.open_effect_editor();first.hit.power.set('33')
        self.choose(2);second=app.effect_editor;second.hit.power.set('47')
        self.assertEqual(app.pending_cards(),{'1','2'})
        saved=self.save()
        self.assertEqual(saved['cards']['1']['advanced']['multi_hit']['hits'],[dict(power=33)])
        self.assertEqual(saved['cards']['2']['advanced']['multi_hit']['hits'],[dict(power=47)])
        self.assertFalse(app.has_unsaved_changes());self.assertNotEqual(saved,original)
        second.hit.power.set('51');app.discard_current_card()
        self.assertEqual(app.project,saved);self.assertFalse(app.has_unsaved_changes())
        self.assertFalse(self.errors)

    def test_metadata_switch_and_revert_one_preserves_other_cards(self):
        app=self.app;app.power_var.set('31');self.choose(2)
        app.power_var.set('42');app.white_card_var.set(not app.white_card_var.get());self.choose(1)
        self.assertEqual(app.project['cards']['1'],dict(damage=31))
        self.assertEqual(app.project['cards']['2']['damage'],42)
        second=deepcopy(app.project['cards']['2'])
        app.power_var.set('99');app.discard_current_card()
        self.assertNotIn('1',app.project['cards']);self.assertEqual(app.project['cards']['2'],second)
        self.assertEqual(app.pending_cards(),{'2'})
        app.discard_all_changes();self.assertFalse(app.project['cards']);self.assertFalse(app.has_unsaved_changes())
        self.assertFalse(self.errors)

    def test_untouched_forms_do_not_create_overrides_and_invalid_input_blocks_navigation(self):
        app=self.app;self.choose(2);self.choose(1)
        app.open_effect_editor();self.assertFalse(self.save()['cards'])
        app.power_var.set('bad damage');self.choose(2)
        self.assertEqual(app.loaded_card_id,1);self.assertEqual(app.id_var.get(),'1')
        with patch('card_studio.filedialog.asksaveasfilename') as prompt:
            self.assertFalse(app.save_project());prompt.assert_not_called()
        self.assertFalse(app.project['cards']);self.assertTrue(self.errors)
        app.discard_all_changes();self.assertFalse(app.has_unsaved_changes())
        form=app.open_effect_editor();form.hit.power.set('invalid')
        self.choose(2);self.assertEqual(app.loaded_card_id,1)
        app.discard_all_changes();self.assertFalse(app.has_unsaved_changes())

    def test_save_failure_keeps_drafts_and_success_updates_revert_snapshot(self):
        app=self.app;app.power_var.set('39')
        with patch('card_studio.filedialog.asksaveasfilename',return_value='memory-project.json'),patch.object(Path,'write_text',side_effect=OSError('Read only')):
            self.assertFalse(app.save_project())
        self.assertTrue(app.has_unsaved_changes());self.assertFalse(app._saved_project['cards'])
        saved=self.save();app.power_var.set('41');self.choose(2);app.power_var.set('52')
        app.discard_all_changes();self.assertEqual(app.project,saved)
        self.choose(1);self.assertEqual(app.power_var.get(),'39');self.assertFalse(app.has_unsaved_changes())

    def test_support_and_close_collect_drafts_and_export_collects_active_hit(self):
        app=self.app;self.choose(149);support=app.open_effect_editor()
        support.values['paralysis_ticks'].set('45');self.choose(1)
        self.assertEqual(app.project['cards']['149']['selected_modifier']['paralysis_ticks'],45)
        form=app.effect_editor;form.hit.power.set('35');app.close_active_editor(form)
        self.assertEqual(app.project['cards']['1']['advanced']['multi_hit']['hits'][0]['power'],35)
        form=app.open_effect_editor();form.hit.power.set('36')
        with patch('card_studio.filedialog.asksaveasfilename',return_value=''):
            app.export_rom()
        self.assertEqual(app.project['cards']['1']['advanced']['multi_hit']['hits'][0]['power'],36)
        self.assertFalse(self.errors)

    def test_unsaved_exit_and_open_offer_save_discard_or_cancel(self):
        app=self.app;app.power_var.set('33')
        with patch('tkinter.messagebox.askyesnocancel',return_value=None):self.assertFalse(app.confirm_session_change())
        self.assertTrue(app.has_unsaved_changes())
        with patch('tkinter.messagebox.askyesnocancel',return_value=False):self.assertTrue(app.confirm_session_change())
        with patch('tkinter.messagebox.askyesnocancel',return_value=True),patch.object(app,'save_project',return_value=False):self.assertFalse(app.confirm_session_change())
        self.assertFalse(self.errors)

    def test_bulk_damage_and_new_custom_card_share_revert_boundaries(self):
        app=self.app;app.power_var.set('32');self.choose(2)
        form=app.open_effect_editor();form.hit.power.set('37')
        app.damage_editor.refresh();app.damage_editor.tree.selection_set(('1','2'));app.damage_editor.damage.set('46')
        app.damage_editor.apply()
        self.assertEqual(app.project['cards']['1']['damage'],46)
        self.assertEqual(app.project['cards']['2']['damage'],46)
        self.assertEqual(app.project['cards']['2']['advanced']['multi_hit']['hits'][0]['power'],37)
        app.create_custom_card();self.assertIn('399',app.pending_cards())
        app.discard_current_card();self.assertNotIn('399',app.project['cards'])
        self.assertEqual(app.pending_cards(),{'1','2'})
        app.discard_all_changes();self.assertFalse(app.has_unsaved_changes());self.assertFalse(self.errors)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--rom',type=Path);parser.add_argument('--captures',type=Path);args=parser.parse_args()
    if args.rom:
        from editor_core import prepare_rom
        ROM=prepare_rom(args.rom.read_bytes())[0]
    if args.captures:CAPTURES=args.captures;CAPTURES.mkdir(parents=True,exist_ok=True)
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]))
    raise SystemExit(0 if result.wasSuccessful() else 1)
