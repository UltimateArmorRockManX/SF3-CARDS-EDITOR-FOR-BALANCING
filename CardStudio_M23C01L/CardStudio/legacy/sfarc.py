"""Star Force resource container reader. Zero-change roundtrip and raw append.

Does not implement compression. Newly appended entries must be raw, not LZ11.
"""
import struct
from dataclasses import dataclass

@dataclass
class Entry:
    payload:bytes
    raw_size:int
    compressed:bool


class SFArc:
    def __init__(self,source):
        self.source=source
        size=struct.unpack_from('<I',source)[0]
        if not 0<size<=len(source) or size%8:raise ValueError('Invalid archive header')
        records=[struct.unpack_from('<II',source,i*8) for i in range(size//8)]
        if records[0][0]!=size:raise ValueError('Invalid first file offset')
        self.entries=[]
        for i,(offset,lengthflag) in enumerate(records):
            limit=records[i+1][0] if i+1<len(records) else len(source)
            raw_size=lengthflag&0x7fffffff
            if not size<=offset<=limit<=len(source):raise ValueError('Invalid archive record boundaries')
            compressed=bool(lengthflag>>31)
            if not compressed and raw_size>limit-offset:raise ValueError('Uncompressed record overrun')
            self.entries.append(Entry(source[offset:limit],raw_size,compressed))

    def unchanged(self):return self.source

    def replace_raw(self, changes):
        """Rebuild only when replacing resources; original entry indices are stable.

        Updated compressed entries are stored uncompressed; unchanged compressed
        payloads remain byte-for-byte unchanged (including original padding).
        """
        if not changes:return self.source
        entries=list(self.entries)
        for ix,blob in changes.items():
            if not isinstance(ix,int) or not 0<=ix<len(entries):raise ValueError('Invalid archive index')
            if not isinstance(blob,bytes) or not blob:raise ValueError('Replacement must be nonempty bytes')
            if entries[ix].raw_size==0:raise ValueError('Cannot replace sentinel')
            entries[ix]=Entry(blob,len(blob),False)
        return self._pack(entries)

    @staticmethod
    def _pack(records):
        if not records:raise ValueError('Empty resource table')
        packed=bytearray(8*len(records))
        cursor=len(packed)
        for i,item in enumerate(records):
            while cursor%4:
                packed.append(0);cursor+=1
            struct.pack_into('<II',packed,i*8,cursor,item.raw_size | (0x80000000 if item.compressed else 0))
            packed.extend(item.payload);cursor+=len(item.payload)
        return bytes(packed)

    def add_raw(self,blob):
        # Most SF3 archives end in an empty sentinel; put data BEFORE sentinel.
        if not isinstance(blob,bytes) or not blob:raise ValueError('New data must be nonempty bytes')
        records=list(self.entries)
        sentinel=records.pop() if records[-1].raw_size==0 and len(records[-1].payload)==0 else None
        records.append(Entry(blob,len(blob),False))
        if sentinel is not None:records.append(sentinel)
        return self._pack(records)
