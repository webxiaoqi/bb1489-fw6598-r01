"""Read PNG chunks, verify CRCs and remove local path/date tags without re-encoding pixels.
Only used for freshly generated files in the render workflow. Python 3.10+ standard library.
"""
from pathlib import Path
import struct,zlib,hashlib,re
def inspect(p,wh=(1920,1080),depth=16,strip=False):
    p=Path(p);raw=p.read_bytes()
    if raw[:8]!=b'\x89PNG\r\n\x1a\n':raise ValueError(p)
    out=[raw[:8]] if strip else []
    pos=8;stream=hashlib.sha256();frame=None;flags=set();tags={};removed=[]
    while pos<len(raw):
        n,kind=struct.unpack_from('>I4s',raw,pos);end=pos+12+n
        if end>len(raw):raise ValueError('truncated: '+p.name)
        body=raw[pos+8:end-4];crc=struct.unpack_from('>I',raw,end-4)[0]
        if (zlib.crc32(body,zlib.crc32(kind))&0xffffffff)!=crc:raise ValueError('CRC: '+p.name)
        keep=True
        if kind==b'IHDR':
            dim=struct.unpack('>IIBB',body[:10])
            if dim!=(*wh,depth,2):raise ValueError((p.name,dim))
        elif kind==b'IDAT':stream.update(body)
        elif kind in {b'tEXt',b'iTXt',b'zTXt'}:
            name,_,data=body.partition(b'\0')
            if name in [b'File',b'Date',b'Note',b'Hostname',b'Artist',b'Copyright'] and strip:
                keep=False;removed.append(name.decode('ascii'))
            else:
                if re.search(rb'(?i)Users[\\/]|(?<!\w)[a-z]:[\\/]|AppData|\.feishu\.cn|pan\.baidu|@[\w.]+\.[a-z]+',data):raise ValueError('Path or private tag: '+p.name)
                tags[name.decode('utf8','replace')]=data.decode('utf8','replace')
                if name==b'Frame':frame=int(data)
        elif kind==b'eXIf':
            if re.search(rb'(?i)Users[\\/]|[a-z]:[\\/]|AppData|\.feishu\.cn|pan\.baidu',body):raise ValueError('EXIF path: '+p.name)
        if strip and keep:out.append(raw[pos:end])
        flags.add(kind);pos=end
        if kind==b'IEND':break
    if not {b'IHDR',b'IDAT',b'IEND'}<=flags or pos!=len(raw):raise ValueError(p.name)
    if strip and removed:
        fresh=p.with_name(p.name+'.clean')
        fresh.write_bytes(b''.join(out))
        result=inspect(fresh,wh,depth,False)
        if result[0]!=stream.hexdigest():raise ValueError(p.name)
        fresh.replace(p)
    return stream.hexdigest(),frame,tags
