"""Focused compact-window and wheel checks; optional owned ROM stays in RAM."""
import argparse,json,os,sys,unittest
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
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

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--rom',type=Path);parser.add_argument('--captures',type=Path);args=parser.parse_args()
    if args.rom:
        from editor_core import prepare_rom
        ROM=prepare_rom(args.rom.read_bytes())[0]
    if args.captures:CAPTURES=args.captures;CAPTURES.mkdir(parents=True,exist_ok=True)
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(LayoutChecks))
    raise SystemExit(0 if result.wasSuccessful() else 1)
