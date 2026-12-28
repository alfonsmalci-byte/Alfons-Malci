#!/usr/bin/env python3
"""QA-only process-local x86_64 Linux BPF socket denial for disposable Termux.
No permission widening, no system change, no ARM claim. Failure stays held.
"""
import ctypes,errno,os,socket,sys

class FilterHeld(RuntimeError):pass

def install():
    if os.uname().machine!="x86_64":raise FilterHeld("x86_64 QA only")
    with open("/proc/self/exe","rb") as f:raw=f.read(64)
    if len(raw)!=64 or raw[:7]!=b"\x7fELF\x02\x01\x01" or int.from_bytes(raw[18:20],"little")!=62:raise FilterHeld("ELF")
    class Filter(ctypes.Structure):
        _fields_=[("code",ctypes.c_ushort),("jt",ctypes.c_ubyte),("jf",ctypes.c_ubyte),("k",ctypes.c_uint32)]
    class Program(ctypes.Structure):
        _fields_=[("len",ctypes.c_ushort),("filter",ctypes.POINTER(Filter))]
    # seccomp_data.arch offset4, nr offset0. Fail closed non-x86 and x32.
    reject=0x00050000|errno.EPERM
    rules=[(0x20,0,0,4),(0x15,1,0,0xc000003e),(0x06,0,0,reject),(0x20,0,0,0),(0x35,0,1,0x40000000),(0x06,0,0,reject)]
    # x86_64 sockets and connected send/receive, plus io_uring network bypass.
    for n in (41,42,43,44,45,46,47,48,49,50,51,52,53,54,55,288,299,307,425,426,427):
        rules.extend(((0x15,0,1,n),(0x06,0,0,reject)))
    rules.append((0x06,0,0,0x7fff0000))
    array=(Filter*len(rules))(*(Filter(*r) for r in rules));p=Program(len(rules),array)
    libc=ctypes.CDLL(None,use_errno=True);fn=libc.prctl
    fn.argtypes=(ctypes.c_int,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong,ctypes.c_ulong);fn.restype=ctypes.c_int
    if fn(38,1,0,0,0)!=0 or fn(22,2,ctypes.addressof(p),0,0)!=0:raise FilterHeld("seccomp unavailable")
    for domain in (socket.AF_INET,socket.AF_INET6,socket.AF_UNIX):
        try:s=socket.socket(domain)
        except OSError as e:
            if e.errno!=errno.EPERM:raise FilterHeld("actual denial unproved")
        else:s.close();raise FilterHeld("socket permitted")
    return True

if __name__=="__main__":
    print("HELD_QA_LIBRARY_ONLY");raise SystemExit(2)
