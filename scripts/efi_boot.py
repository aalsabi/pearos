"""Read the ISO's appended EFI partition without mounting it on the host."""
from pathlib import Path
import struct
import uuid

EFI_TYPE=uuid.UUID('c12a7328-f81f-11d2-ba4b-00a0c93ec93b').bytes_le

def extract_efi_image(iso:Path,dest:Path)->Path:
    size=iso.stat().st_size
    with iso.open('rb') as source:
        source.seek(512); header=source.read(92)
        if len(header)!=92 or header[:8]!=b'EFI PART': raise ValueError('ISO has no primary GPT header')
        table=struct.unpack_from('<Q',header,72)[0]*512
        count,entry_size=struct.unpack_from('<II',header,80)
        if not 1<=count<=4096 or not 128<=entry_size<=4096: raise ValueError('Invalid GPT table dimensions')
        if table+count*entry_size>size: raise ValueError('GPT table exceeds ISO')
        source.seek(table)
        for _ in range(count):
            entry=source.read(entry_size)
            if entry[:16]!=EFI_TYPE: continue
            first,last=struct.unpack_from('<QQ',entry,32)
            offset=first*512; length=(last-first+1)*512
            if first>last or length>512*1024*1024 or offset+length>size: raise ValueError('EFI partition exceeds allowed image bounds')
            source.seek(offset)
            with dest.open('wb') as target:
                while length:
                    data=source.read(min(length,1024*1024))
                    if not data: raise ValueError('Truncated EFI partition')
                    target.write(data);length-=len(data)
            return dest
    raise ValueError('No EFI System Partition in ISO')

def read_iso_label(iso:Path)->str:
    with iso.open('rb') as f:
        f.seek(16*2048+40)
        label=f.read(32).decode('ascii').rstrip(' \x00')
    if not label or any(x in label for x in ['"','\n','\r']): raise ValueError('Invalid ISO volume label')
    return label
