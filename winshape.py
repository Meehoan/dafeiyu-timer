"""Clip the rectangular Windows window to its actual artwork.
A color key alone can be altered by a compositor; transparent source
pixels must not occupy a native window region at all.
"""
import ctypes
import struct
from ctypes import wintypes

class WindowShape:
    def __init__(self, root, width, height, anchor, size):
        self.root=root; self.width=width; self.height=height
        self.offset=(anchor[0]-size[0]//2, anchor[1]-size[1]//2)
        self.user=ctypes.WinDLL("user32",use_last_error=True)
        self.gdi=ctypes.WinDLL("gdi32",use_last_error=True)
        self.user.GetParent.argtypes=[wintypes.HWND]; self.user.GetParent.restype=wintypes.HWND
        self.user.SetWindowRgn.argtypes=[wintypes.HWND,wintypes.HRGN,wintypes.BOOL]; self.user.SetWindowRgn.restype=ctypes.c_int
        self.gdi.ExtCreateRegion.argtypes=[ctypes.c_void_p,wintypes.DWORD,ctypes.c_void_p]; self.gdi.ExtCreateRegion.restype=wintypes.HRGN
        self.gdi.DeleteObject.argtypes=[wintypes.HGDIOBJ]
        self.user.GetWindowRect.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.RECT)]
        self.cache={}
    def apply(self,runs,speech=False):
        hwnd=self.user.GetParent(self.root.winfo_id())
        if not hwnd or not self.root.winfo_ismapped(): return
        rc=wintypes.RECT()
        if not self.user.GetWindowRect(hwnd,ctypes.byref(rc)): return
        w=rc.right-rc.left; h=rc.bottom-rc.top
        key=(id(runs),speech,w,h)
        data=self.cache.get(key)
        if data is None:
            ox,oy=self.offset
            sx=w/self.width; sy=h/self.height
            # Stable timer rectangle; transparent color key retains rounded corners.
            # Merge overlapping speech/character rows into sorted disjoint bands.
            rows={}
            for x1,y1,x2,y2 in [(67,5,173,43)]+([(24,45,216,78)] if speech else [])+[(a+ox,b+oy,c+ox,d+oy) for a,b,c,d in runs]:
                for y in range(max(0,round(y1*sy)),min(h,round(y2*sy))):
                    rows.setdefault(y,[]).append((max(0,round(x1*sx)),min(w,round(x2*sx))))
            rects=[]
            for y,spans in sorted(rows.items()):
                merged=[]
                for x1,x2 in sorted(spans):
                    if x2<=x1: continue
                    if merged and x1<=merged[-1][1]: merged[-1]=(merged[-1][0],max(merged[-1][1],x2))
                    else: merged.append((x1,x2))
                rects.extend((a,y,b,y+1) for a,b in merged)
            if not rects: return
            header=struct.pack("<IIIIiiii",32,1,len(rects),len(rects)*16,0,0,w,h)
            data=header+b"".join(struct.pack("<iiii",*r) for r in rects)
            self.cache[key]=data
        buf=ctypes.create_string_buffer(data)
        region=self.gdi.ExtCreateRegion(None,len(data),buf)
        if region and not self.user.SetWindowRgn(hwnd,region,True): self.gdi.DeleteObject(region)
