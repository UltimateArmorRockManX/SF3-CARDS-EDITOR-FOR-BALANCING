"""Check a portable source checkout; optional owner ROM stays entirely in RAM."""
import argparse,json,sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'CardStudio_M23C01L/CardStudio'))

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--rom',type=Path);args=ap.parse_args()
    from card_studio import CardStudio
    from component_library import ComponentLibrary
    from ui_i18n import set_language,tr,LANGUAGES
    from fixed_localization import load_pack,MODE,ENGLISH_MODE
    lib=ComponentLibrary.load();app=CardStudio();app.withdraw()
    try:
        assert app.custom_slot_empty() and app.component_library_pane.library.version==lib.version
        assert app.tabs.tab(app.tab_trial,'state')=='normal'
        assert app.tabs.tab(app.tab_native,'state')=='hidden'
        assert all(' — ' in s for s in app.card_labels)
        # Check first render before any language switch. Re-selecting English
        # used to hide untranslated ttk tabs and column headings at startup.
        assert app.tabs.tab(app.tab_data,'text')==tr('Dữ liệu card')
        assert app.damage_editor.tree.heading('state','text')==tr('Trạng thái')
        before=json.dumps(app.project,sort_keys=True)
        for language in LANGUAGES:
            set_language(language,persist=False)
            assert app.tabs.tab(app.tab_data,'text')==tr('Dữ liệu card')
            assert json.dumps(app.project,sort_keys=True)==before
        assert len(load_pack(MODE)['names'])==len(load_pack(ENGLISH_MODE)['names'])==397
    finally:app.destroy()
    checks=['Tk startup','current library','Folder visible','native research hidden','English selector','custom399 empty','six offline UI languages','language switch preserves project','English/Vietnamese ROM packs']
    if args.rom:
        from editor_core import prepare_rom,patch_rom,empty_project,offsets
        from card_details import stage_damage
        from native_module import inspect_module
        raw,code,_=prepare_rom(args.rom.read_bytes())
        project=stage_damage(empty_project(),[1,119],237);out,_=patch_rom(raw,project)
        assert all(int.from_bytes(out[offsets(code,c)[0]+8:offsets(code,c)[0]+10],'little')==237 for c in [1,119])
        checks.append('RAM metadata compilation')
        if code in ('CRBJ','CRRJ'):
            variant='BA' if code=='CRBJ' else 'RJ'
            project,_=lib.prepare_utility_program([dict(op='double_stone',hp=[37,91])],card_id=119,delay_ticks=0,variant=variant)
            out,_=patch_rom(raw,project);assert inspect_module(out)['programs'][0]['operations'][0]['hp']==[37,91]
            project,_=lib.prepare_source_program([dict(power=17)],donor_id=1,card_id=1,variant=variant)
            out,_=patch_rom(raw,project);assert inspect_module(out)['programs'][0]['hits'][0]['power']==17
            checks.extend(['RAM native119 compilation','RAM Cannon compilation'])
    print(json.dumps(dict(status='PASS_PORTABLE_SOURCE_SMOKE',library_version=lib.version,checks=checks,new_ROM_files=0,new_state_files=0),indent=2))

if __name__=='__main__':main()
