from pathlib import Path
def metadata(ds):
 o=bytearray()
 for b in ds:
  for i in range(0,len(b)-8,2048):
   if b[i:i+4]!=b'\x10\x08\x00\x00':continue
   while i+4<=len(b):
    n=int.from_bytes(b[i+1:i+4],'little')
    if n<4 or i+n>len(b) or b[i]==240:break
    if b[i]==3:o.extend(b[i:i+n])
    i+=n
 return o
