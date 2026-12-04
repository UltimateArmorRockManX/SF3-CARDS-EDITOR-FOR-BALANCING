"""Opt-in ASCII fixed-text localization; story files and commands stay native."""
from functools import lru_cache
import hashlib,json
from pathlib import Path
from legacy.nds import NDS
from legacy.sfarc import SFArc
from legacy.sf3text import raw_entry,decrypt_msg,msg_records,get_script,rewrite_msg

MODE='vi_ascii_fixed_v1'
ENGLISH_MODE='en_ascii_fixed_v1'
MODES={MODE:'localization_vi_ascii.json',ENGLISH_MODE:'localization_en_ascii.json'}
STATIC='datbin/jpn/mess_static.bin'
SUB='datbin/jpn/mess_sub.bin'
PACK=Path(__file__).with_name('localization_vi_ascii.json')

def digest_text(text):return hashlib.sha256(text.encode('utf-8')).hexdigest()

def validate_mode(project):
    value=project.get('localization')
    if value is not None and (not isinstance(value,str) or value not in MODES):raise ValueError('Unsupported fixed-text localization pack')
    return value in MODES

@lru_cache(maxsize=2)
def load_pack(mode=MODE):
    if mode not in MODES:raise ValueError('Unsupported fixed-text localization pack')
    d=json.loads(Path(__file__).with_name(MODES[mode]).read_text(encoding='utf-8'))
    expected='sf3-vi-ascii-fixed-v1' if mode==MODE else 'sf3-en-ascii-fixed-v1'
    if d.get('schema')!=expected:raise ValueError('Invalid fixed-text pack')
    return d

def card_text(card,entry=None,mode=MODE):
    entry=entry or {};d=load_pack(mode);result={}
    if str(card) in d['names'] and 'name' not in entry:result['name']=d['names'][str(card)]['text']
    for row in d['card_descriptions']:
        if card in row['ids'] and 'description' not in entry:result['description']=row['text'];break
    return result

def _plain(codec,text,columns,rows):
    if not isinstance(text,str) or not text or any(ord(x)>127 for x in text):raise ValueError('Localization must be nonempty ASCII')
    lines=text.split('\n')
    if len(lines)>rows or any(len(s)>columns for s in lines):raise ValueError('Localization exceeds fixed layout budget: '+repr(text))
    return codec.encode_text(text)

def apply_fixed_text(raw,project,codec):
    if not validate_mode(project):return raw,None
    mode=project['localization'];pack=load_pack(mode);fs=NDS(raw);changes={};changed=[];kept=0
    targets=[]
    for key,row in pack['names'].items():
        card=int(key)
        if not 1<=card<=397:raise ValueError('Localization cannot create custom card slots')
        if 'name' not in project['cards'].get(key,{}):targets.append((STATIC,15,card,row,10,1))
    for row in pack['card_descriptions']:
        for card in row['ids']:
            if not 1<=card<=397:raise ValueError('Invalid native description ID')
            if 'description' not in project['cards'].get(str(card),{}):targets.append((SUB,1,card,row,12,3))
    for row in pack.get('ability_names',[]):targets.append((STATIC,13,row['script'],row,10,1))
    for row in pack.get('ability_descriptions',[]):targets.append((SUB,7,row['script'],row,12,3))
    # Menu coordinates are explicitly reviewed. Never scan-and-replace story text.
    allowed=set(pack['menu_groups'])
    for row in pack['menus']:
        if row['group'] not in allowed or row['group'] in (1,40,41):raise ValueError('Menu group outside reviewed scope')
        path=row.get('file',SUB)
        if path not in (STATIC,SUB) or path==STATIC and row['group'] not in (17,18):raise ValueError('Menu file outside fixed-text scope')
        if path==SUB and row['group']==17 and row['script']>35:raise ValueError('Sidequest dialogue remains deferred')
        targets.append((path,row['group'],row['script'],row,row['columns'],row['rows']))
    archives={p:SFArc(fs.get_file(p)) for p in {t[0] for t in targets}}
    scripts={};seen=set()
    for path,group,index,row,columns,lines in targets:
        key=(path,group,index,row.get('segment'))
        if key in seen:raise ValueError('Duplicate localization target')
        seen.add(key);gkey=(path,group)
        if gkey not in scripts:
            source=raw_entry(archives[path].entries[group]);dec=decrypt_msg(source)
            scripts[gkey]=(source,dec,{})
        source,dec,replaced=scripts[gkey];original=get_script(dec,index)
        tokens=codec.tokenize(replaced.get(index,original))
        if 'segment' in row:
            segment=row['segment']
            if not 0<=segment<len(tokens) or tokens[segment]['kind']!='text':raise ValueError('Menu segment no longer matches')
            tok=tokens[segment];current=tok['value'];encoded=_plain(codec,row['text'],columns,lines)
            if current==row['text']:kept+=1;continue
            if digest_text(current)!=row['source_sha256']:raise ValueError(f'Menu text changed outside pack: {group}/{index}/{segment}')
            tok['hex']=encoded.hex();new=b''.join(bytes.fromhex(t['hex']) for t in tokens)
        else:
            def safe(t):
                return t['kind']=='text' or t['kind']=='command' and t['name']=='end' or path==STATIC and t['kind']=='symbol' and t['value'] in ('[V3]','[GX]')
            if not all(safe(t) for t in tokens):raise ValueError(f'Card text contains unexpected commands: {group}/{index}')
            current=''.join(t['value'] for t in tokens if t['kind'] in ('text','symbol')).strip()
            encoded=_plain(codec,row['text'],columns,lines)
            if current==row['text']:kept+=1;continue
            if digest_text(current)!=row['source_sha256']:raise ValueError(f'Card text changed outside pack: {group}/{index}')
            new=encoded+b'\0\0'
        replaced[index]=new;changed.append(key)
    for (path,group),(source,dec,replaced) in scripts.items():
        if not replaced:continue
        new=rewrite_msg(source,replaced);check=decrypt_msg(new)
        for index in range(len(msg_records(dec))):
            before=get_script(dec,index);after=get_script(check,index)
            if index not in replaced:
                if before!=after:raise AssertionError('Unselected text changed')
            elif any(t[0]==path and t[1]==group and t[2]==index and 'segment' in t[3] for t in targets):
                def control(blob):return [(t['kind'],t['hex']) for t in codec.tokenize(blob) if t['kind']!='text']
                if control(before)!=control(after):raise AssertionError('Menu commands/variables/symbols changed')
        changes.setdefault(path,{})[group]=new
    replacements={p:archives[p].replace_raw(entries) for p,entries in changes.items()}
    result=fs.build(replacements=replacements) if replacements else raw
    final=NDS(result)
    for path in fs.files:
        if path not in replacements and final.get_file(path)!=fs.get_file(path):raise AssertionError('Non-localized resource changed: '+path)
    return result,dict(mode=mode,changed_targets=len(changed),already_translated=kept,
        changed_files=sorted(replacements),story_and_other_files_byte_exact=True,
        menu_commands_variables_symbols_preserved=True,card_overrides_have_priority=True,
        accented_font_added=False,gameplay_timing_tested=False)
