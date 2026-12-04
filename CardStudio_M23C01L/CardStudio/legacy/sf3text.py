"""Conservative SF3 JP Rev.01 MSG localization pipeline.

Command definitions and glyph map are imported from TextPet (see upstream license).
Localized text is a code-unit sequence, not Unicode rendered directly in the ROM.
No font changes are performed by this module.
"""
from __future__ import annotations
from dataclasses import dataclass
import hashlib, json, re, struct
from pathlib import Path

from nds import NDS
from sfarc import SFArc
from msg import decompress_lz11


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


@dataclass(frozen=True)
class Command:
    name: str
    mask: bytes
    base: bytes


class ScriptCodec:
    def __init__(self, ini_path: Path, table_path: Path):
        self.commands = []
        sections = re.split(r'(?m)^\[Command\]\s*$', ini_path.read_text(encoding='utf-8-sig'))[1:]
        for section in sections:
            head = re.split(r'(?m)^\[(?:Parameter|Data|Length|Command|Extension)\]\s*$', section)[0]
            info = dict((k.strip(), v.strip()) for k,v in re.findall(r'(?m)^\s*(name|mask|base)\s*=\s*([^\n#]+)',head))
            if not all(x in info for x in ('name','mask','base')):
                raise ValueError('Missing command definition')
            mask=bytes.fromhex(info['mask']);base=bytes.fromhex(info['base'])
            if len(mask)<len(base):raise ValueError('Invalid command mask: '+info['name'])
            base=base.ljust(len(mask),b'\0')
            self.commands.append(Command(info['name'],mask,base))
        self.commands.sort(key=lambda c:(-sum(int(b).bit_count() for b in c.mask),-len(c.mask)))
        self.by_first={}
        for cmd in self.commands:
            for i in (cmd.base[0],):
                self.by_first.setdefault(i,[]).append(cmd)
        self.decode_table={};self.encode_table={}
        for line in table_path.read_text(encoding='utf-8-sig').splitlines():
            if '=' not in line or line.startswith('#'):continue
            key,value=line.split('=',1)
            if not re.fullmatch('[0-9A-Fa-f]{4}',key):continue
            try:raw=bytes.fromhex(key)
            except ValueError:continue
            # The original table contains encoded literal shortcuts like \\n and [zenny].
            if value=='\\n':value='\n'
            elif value.startswith('\\') and len(value)==2: value=value[1:]
            if not value:continue
            self.decode_table[raw]=value
            self.encode_table.setdefault(value,raw)
        self.encodable_single={k:v for k,v in self.encode_table.items() if len(k)==1}

    def _command_at(self,raw,pos):
        if pos>=len(raw):return None
        for cmd in self.by_first.get(raw[pos],[]):
            part=raw[pos:pos+len(cmd.mask)]
            if len(part)!=len(cmd.mask):continue
            if all((x&m)==b for x,m,b in zip(part,cmd.mask,cmd.base)):
                return cmd
        return None

    def tokenize(self,raw):
        """Byte-exact, conservative lexer. Opaque command bytes never become text."""
        result=[];pos=0
        while pos<len(raw):
            cmd=self._command_at(raw,pos)
            if cmd:
                width=len(cmd.mask)
                result.append({'kind':'command','name':cmd.name,'offset':pos,'hex':raw[pos:pos+width].hex()})
                pos+=width;continue
            pair=raw[pos:pos+2]
            if len(pair)==2 and pair in self.decode_table:
                val=self.decode_table[pair]
                # Reserved symbolic glyphs cannot safely be modified as prose.
                kind='text' if len(val)==1 and (val=='\n' or not (val.startswith('[') and val.endswith(']'))) else 'symbol'
                result.append({'kind':kind,'offset':pos,'hex':pair.hex(),'value':val})
                pos+=2;continue
            step=2 if pos+1<len(raw) else 1
            result.append({'kind':'opaque','offset':pos,'hex':raw[pos:pos+step].hex()})
            pos+=step
        # Merge runs for translators without merging across commands or opaque bytes.
        merged=[]
        for item in result:
            if item['kind']=='text' and merged and merged[-1]['kind']=='text' and merged[-1]['offset']+len(bytes.fromhex(merged[-1]['hex']))==item['offset']:
                merged[-1]['hex']+=item['hex'];merged[-1]['value']+=item['value']
            else:merged.append(item.copy())
        assert b''.join(bytes.fromhex(t['hex']) for t in merged)==raw
        return merged

    def encode_text(self, text):
        out=bytearray()
        for c in text:
            if c not in self.encodable_single:
                raise ValueError(f'Unmapped glyph {c!r} (U+{ord(c):04X}); font extension is not implemented')
            out.extend(self.encodable_single[c])
        return bytes(out)


def msg_records(payload):
    if len(payload)<12 or payload[:4]!=b' GSM':raise ValueError('Not a SF3 MSG')
    count=struct.unpack_from('<H',payload,6)[0]
    if not count or len(payload)<12+4*count:raise ValueError('Invalid MSG count')
    records=[]
    for i in range(count):
        offset=struct.unpack_from('<H',payload,12+4*i)[0]
        size=(struct.unpack_from('<H',payload,14+4*i)[0]+1)*2
        if offset<12+4*count or offset+size>len(payload):raise ValueError('Invalid MSG record range')
        records.append((offset,size))
    return records


def decrypt_msg(payload):
    intervals=msg_records(payload)
    start=min(a for a,_ in intervals);end=max(a+b for a,b in intervals)
    buf=bytearray(payload)
    for i in range(start,end):buf[i]^=0x55
    return bytes(buf)


def get_script(msg, script_index):
    off,size=msg_records(msg)[script_index]
    return msg[off:off+size]


def rewrite_msg(payload, changed_scripts):
    """Preserve original MSG prefix and untouched scripts exactly after decrypt/re-encrypt.

    Reject shared script ranges; scripts with nonstandard padding or trailing data are
    preserved when unchanged, but modified MSG is rebuilt using TextPet header rules.
    """
    if not changed_scripts:return payload
    records=msg_records(payload)
    if len({a for a,_ in records})!=len(records):raise ValueError('Aliased scripts not editable')
    ordered=sorted(records)
    if any(a+size>ordered[i+1][0] for i,(a,size) in enumerate(ordered[:-1])):
        raise ValueError('Overlapping scripts not editable')
    decoded=decrypt_msg(payload)
    scripts=[decoded[a:a+s] for a,s in records]
    for ix,data in changed_scripts.items():
        if not isinstance(ix,int) or not 0<=ix<len(scripts):raise ValueError('Invalid script index')
        if len(data)%2:raise ValueError('Script byte count must be even')
        if len(data)<2:raise ValueError('Script cannot be empty')
        scripts[ix]=data
    cursor=12+len(records)*4
    if cursor>0xffff:raise ValueError('MSG table exceeds u16')
    output=bytearray(cursor)
    output[:6]=payload[:6]
    struct.pack_into('<H',output,6,len(records))
    output[10:12]=payload[10:12]
    maxsize=0
    for ix,script in enumerate(scripts):
        if cursor>0xffff:raise ValueError('MSG offset exceeds u16')
        if len(script)>131072:raise ValueError('MSG script too long')
        size_units=(len(script)-1)//2
        maxsize=max(maxsize,size_units)
        struct.pack_into('<HH',output,12+4*ix,cursor,size_units)
        output.extend(x^0x55 for x in script)
        cursor+=len(script)
    if maxsize>0xffff:raise ValueError('MSG max script size overflow')
    struct.pack_into('<H',output,8,maxsize)
    if len(msg_records(output))!=len(records):raise AssertionError('MSG rebuild invalid')
    return bytes(output)


def raw_entry(entry):
    b=decompress_lz11(entry.payload) if entry.compressed else entry.payload[:entry.raw_size]
    if len(b)!=entry.raw_size:raise ValueError('Entry decoded size mismatch')
    return b


def scan_rom(rom_bytes,codec):
    """Yield all editable text segments. Non-text script bytes are not discarded."""
    rom=NDS(rom_bytes)
    for path in sorted(x for x in rom.files if x.startswith('datbin/jpn/mess_')):
        arc=SFArc(rom.get_file(path))
        for entry_id,ent in enumerate(arc.entries):
            if not ent.raw_size:continue
            encoded=raw_entry(ent)
            decoded=decrypt_msg(encoded)
            for script_id in range(len(msg_records(encoded))):
                raw=get_script(decoded,script_id)
                toks=codec.tokenize(raw)
                for tok_id,tok in enumerate(toks):
                    if tok['kind']!='text' or not tok['value'].strip():continue
                    yield {'key':f'{path}#{entry_id:03d}:{script_id:03d}:{tok_id:03d}',
                           'file':path,'archive_entry':entry_id,'script':script_id,
                           'segment':tok_id,'source':tok['value'], 'translation':'',
                           'source_hex':tok['hex'],'script_sha256':digest(raw),
                           'status':'untranslated'}


def apply_translations(rom_bytes,lines,codec):
    """Only status=approved is imported. Strict per-segment consistency checks."""
    original=NDS(rom_bytes)
    selected={};skipped=0
    for row in lines:
        if row.get('status')!='approved':skipped+=1;continue
        translation=row.get('translation')
        if not isinstance(translation,str) or not translation:
            raise ValueError('Approved translation is empty: '+str(row.get('key')))
        path=row['file'];entry=row['archive_entry'];script=row['script'];tok=row['segment']
        if path not in original.files or not path.startswith('datbin/jpn/mess_'):
            raise ValueError('Invalid MSG path')
        key=(path,entry,script,tok)
        if key in selected:raise ValueError('Duplicate approved translation '+str(key))
        selected[key]=row
    if not selected:return rom_bytes,{'approved':0,'skipped':skipped,'changed_files':0}
    groups={}
    for (path,ent,script,tok),row in selected.items():
        groups.setdefault(path,{}).setdefault(ent,{}).setdefault(script,{})[tok]=row
    replacements={}
    changed_count=0
    for path,entries in groups.items():
        arc=SFArc(original.get_file(path));entry_updates={}
        for ent_ix,script_changes in entries.items():
            if ent_ix<0 or ent_ix>=len(arc.entries):raise ValueError('Invalid archive entry')
            source=raw_entry(arc.entries[ent_ix]);decoded=decrypt_msg(source)
            script_new={}
            for script_ix,changes in script_changes.items():
                raw=get_script(decoded,script_ix)
                toks=codec.tokenize(raw)
                for t_ix,row in changes.items():
                    if t_ix<0 or t_ix>=len(toks):raise ValueError('Invalid segment')
                    token=toks[t_ix]
                    if token['kind']!='text' or not token['value'].strip():raise ValueError('Not translatable token')
                    if digest(raw)!=row['script_sha256'] or token['hex']!=row['source_hex'] or token['value']!=row['source']:
                        raise ValueError('Stale or mismatched translation: '+row['key'])
                    encoded=codec.encode_text(row['translation'])
                    token['hex']=encoded.hex()
                    token['value']=row['translation']
                    changed_count+=1
                result=b''.join(bytes.fromhex(t['hex']) for t in toks)
                if result!=raw:script_new[script_ix]=result
            if script_new:entry_updates[ent_ix]=rewrite_msg(source,script_new)
        if entry_updates:
            replacements[path]=arc.replace_raw(entry_updates)
    if not replacements:return rom_bytes,{'approved':len(selected),'skipped':skipped,'changed_segments':changed_count,'changed_files':0}
    rom_out=original.build(replacements=replacements)
    check=NDS(rom_out)
    for f in original.files:
        if f not in replacements and check.get_file(f)!=original.get_file(f):raise AssertionError('Legacy file unexpectedly changed')
    for f,contents in replacements.items():
        if check.get_file(f)!=contents:raise AssertionError('MSG replacement mismatch')
    return rom_out,{'approved':len(selected),'skipped':skipped,'changed_segments':changed_count,'changed_files':len(replacements)}


def load_jsonl(path):
    with open(path,encoding='utf-8') as f:
        for line_num,line in enumerate(f,1):
            if not line.strip():continue
            try: yield json.loads(line)
            except json.JSONDecodeError as ex:raise ValueError(f'Invalid JSONL row {line_num}: {ex}') from ex
