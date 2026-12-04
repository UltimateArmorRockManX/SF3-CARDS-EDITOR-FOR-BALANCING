"""Minimal conservative Nintendo DS NitroFS reader and append-only builder.

Targets the user-supplied CRBJ/CRRJ Japanese revision 1 ROMs. Does not
rearrange or renumber legacy files. Built solely with the Python stdlib.
"""
from __future__ import annotations
import struct
from pathlib import Path
from dataclasses import dataclass


def u16(data, offset): return struct.unpack_from('<H', data, offset)[0]
def u32(data, offset): return struct.unpack_from('<I', data, offset)[0]
def align4(n): return (n+3)&~3


def crc16_nintendo(data):
    crc=0xffff
    for value in data:
        crc ^= value
        for _ in range(8):
            crc=(crc>>1)^ (0xa001 if crc&1 else 0)
    return crc


@dataclass
class DirEntry:
    dir_id: int
    start: int
    first_id: int
    parent: int
    subtable: bytes


class NDS:
    def __init__(self, source: bytes):
        self.source=source
        self.game_code=source[0x0c:0x10].decode('ascii')
        self.revision=source[0x1e]
        if (self.game_code,self.revision) not in {('CRBJ',1),('CRRJ',1)}:
            raise ValueError(f'Unsupported ROM: {self.game_code}, rev {self.revision}. Refusing to patch.')
        self.fnt_off=u32(source,0x40);self.fnt_size=u32(source,0x44)
        self.fat_off=u32(source,0x48);self.fat_size=u32(source,0x4c)
        if self.fat_size%8:raise ValueError('Misaligned FAT')
        self.fat=[struct.unpack_from('<II',source,self.fat_off+8*i) for i in range(self.fat_size//8)]
        for a,b in self.fat:
            if a>b or b>len(source):raise ValueError('FAT outside ROM')
        self.fnt=source[self.fnt_off:self.fnt_off+self.fnt_size]
        count=u16(self.fnt,6)
        self.dirs=[]
        for i in range(count):
            start,first,parent=struct.unpack_from('<IHH',self.fnt,i*8)
            j=start
            while True:
                if j>=len(self.fnt): raise ValueError('FNT unterminated')
                n=self.fnt[j];j+=1
                if not n:break
                j+=(n&0x7f) + (2 if n&0x80 else 0)
            self.dirs.append(DirEntry(0xf000+i,start,first,parent,self.fnt[start:j]))
        self.files={}
        visited=set()
        def walk(i,prefix):
            if i in visited:raise ValueError('Cyclic directory')
            visited.add(i)
            d=self.dirs[i-0xf000];j=0;next_id=d.first_id
            sub=d.subtable
            while sub[j]:
                c=sub[j];j+=1
                name=sub[j:j+(c&0x7f)].decode('ascii');j+=c&0x7f
                if c&0x80:
                    child=u16(sub,j);j+=2
                    walk(child,prefix+name+'/')
                else:
                    self.files[prefix+name]=next_id
                    next_id+=1
        walk(0xf000,'')
        if len(set(self.files.values()))!=len(self.files):raise ValueError('Duplicate named file ID')
        if any(fid>=len(self.fat) for fid in self.files.values()):raise ValueError('Named file beyond FAT')

    def get_file(self,name):
        a,b=self.fat[self.files[name]]
        return self.source[a:b]

    def _build_fnt_with_mod(self,names,append_to_mod=False):
        if 'mod/manifest.bin' in self.files or any(name.startswith('mod/') for name in self.files):
            if not append_to_mod:
                raise ValueError('The original ROM already has a mod directory')
            # Append only to the existing final mod directory. Its legacy file
            # IDs must already end at FAT length; no directory/file renumbering.
            existing={k:v for k,v in self.files.items() if k.startswith('mod/')}
            d=self.dirs[-1]
            if (any('/' in k[4:] for k in existing) or
                    sorted(existing.values())!=list(range(d.first_id,len(self.fat)))):
                raise ValueError('Existing mod directory is not the final contiguous file range')
            if len(self.fat)+len(names)>0xffff:raise ValueError('FAT ID overflow')
            extra=bytearray()
            for name in names:
                if not name or len(name)>127 or '/' in name or '\\' in name or any(ord(c)>127 for c in name):
                    raise ValueError('Invalid appended mod filename')
                if 'mod/'+name in self.files:raise ValueError('Mod filename already exists')
                extra.append(len(name));extra.extend(name.encode('ascii'))
            parts=[x.subtable for x in self.dirs]
            parts[-1]=parts[-1][:-1]+bytes(extra)+b'\0'
            table=bytearray(8*len(parts));cursor=len(table)
            for i,part in enumerate(parts):
                old=self.dirs[i]
                struct.pack_into('<IHH',table,8*i,cursor,old.first_id,old.parent)
                table.extend(part);cursor+=len(part)
            return bytes(table)
        if len(self.dirs)>=0x0fff:raise ValueError('Too many directories')
        if not names: raise ValueError('mod directory empty')
        if len(self.fat)+len(names)>0xffff:raise ValueError('FAT ID overflow')
        dirs=list(self.dirs)
        assert dirs[0].parent==len(dirs)
        sub=list(d.subtable for d in dirs)
        new_id=0xf000+len(dirs)
        sub[0]=sub[0][:-1]+bytes([0x80+3])+b'mod'+struct.pack('<H',new_id)+b'\0'
        new_sub=bytearray()
        for name in names:
            if not name or len(name)>127 or '/' in name or '\\' in name or any(ord(c)>127 for c in name):
                raise ValueError(f'Invalid filename: {name!r}')
            new_sub.append(len(name));new_sub.extend(name.encode('ascii'))
        new_sub.append(0)
        sub.append(bytes(new_sub))
        table=bytearray(8*len(sub));cur=len(table)
        for i,part in enumerate(sub):
            old=dirs[i] if i<len(dirs) else None
            first=old.first_id if old else len(self.fat)
            parent=old.parent if old and i>0 else (len(sub) if i==0 else 0xf000)
            struct.pack_into('<IHH',table,8*i,cur,first,parent)
            table.extend(part);cur+=len(part)
        return bytes(table)

    def build(self,replacements=None,mod_files=None,append_to_mod=False):
        replacements=replacements or {}
        mod_files=mod_files or {}
        if not replacements and not mod_files:return self.source
        for name in replacements:
            if name not in self.files:raise ValueError(f'Unknown legacy file: {name}')
        if not all(k.startswith('mod/') for k in mod_files):
            raise ValueError('New files must be located under mod/')
        name_to_file={k[4:]:v for k,v in mod_files.items()}
        if len(name_to_file)!=len(mod_files):raise ValueError('Duplicate mod names')
        order=sorted(name_to_file)
        data=bytearray(self.source)
        end_of_data=max(u32(data,0x80),self.fnt_off+self.fnt_size,self.fat_off+self.fat_size,max(b for _,b in self.fat))
        cursor=align4(end_of_data)
        def place(blob):
            nonlocal cursor,data
            cursor=align4(cursor)
            a=cursor;b=a+len(blob)
            if b>len(data):data.extend(b'\xff'*(b-len(data)))
            data[a:b]=blob;cursor=b
            return a,b
        fat=list(self.fat)
        for name,blob in sorted(replacements.items()):
            if not isinstance(blob,bytes):raise TypeError(name)
            fid=self.files[name]
            if blob!=self.get_file(name):fat[fid]=place(blob)
        if mod_files:
            fnt=self._build_fnt_with_mod(order,append_to_mod=append_to_mod)
            fnt_off,_=place(fnt)
            for name in order:
                blob=name_to_file[name]
                if not isinstance(blob,bytes):raise TypeError(name)
                fat.append(place(blob))
            new_fat=b''.join(struct.pack('<II',*x) for x in fat)
            fat_off,_=place(new_fat)
            struct.pack_into('<II',data,0x40,fnt_off,len(fnt))
            struct.pack_into('<II',data,0x48,fat_off,len(new_fat))
        else:
            fat_off,_=place(b''.join(struct.pack('<II',*x) for x in fat))
            struct.pack_into('<II',data,0x48,fat_off,len(fat)*8)
        used=align4(cursor)
        struct.pack_into('<I',data,0x80,used)
        capacity=128*1024
        cap_exp=0
        while capacity<max(used,len(self.source)):
            capacity*=2;cap_exp+=1
        if cap_exp>255:raise ValueError('ROM capacity out of range')
        data[0x14]=cap_exp
        if len(data)<capacity:data.extend(b'\xff'*(capacity-len(data)))
        struct.pack_into('<H',data,0x15e,crc16_nintendo(data[:0x15e]))
        result=bytes(data)
        parsed=NDS(result)
        if [parsed.get_file(x) for x in self.files]!=[replacements.get(x,self.get_file(x)) for x in self.files]:
            raise AssertionError('Original files changed unexpectedly')
        if len(parsed.fat)!=len(self.fat)+len(mod_files):raise AssertionError('Unexpected FAT count')
        if mod_files and any(parsed.get_file(k)!=v for k,v in mod_files.items()):
            raise AssertionError('New NitroFS content mismatch')
        if u16(result,0x15e)!=crc16_nintendo(result[:0x15e]):
            raise AssertionError('Header CRC mismatch')
        return result


def rom_report(nds):
    return {'game_code':nds.game_code,'revision':nds.revision,'file_count':len(nds.fat),
            'named_files':len(nds.files),'dirs':len(nds.dirs),
            'files':{k:{'file_id':v,'size':nds.fat[v][1]-nds.fat[v][0]} for k,v in nds.files.items()}}
