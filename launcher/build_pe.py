"""Build the small Windows x64 GUI launcher from auditable GNU assembly.

Run on a machine with GNU as and objcopy. The app is not bundled in the EXE:
it launches the existing project venv's pythonw.exe in the installation folder.
"""
import struct, subprocess, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def wide(s):
    return ".short "+",".join(str(ord(c)) for c in s)+" ,0"
asm=r'''
.intel_syntax noprefix
.text
.global entry
entry:
 sub rsp, 0x48
 xor ecx, ecx
 lea rdx, [rip+directory]
 mov r8d, 1024
 call QWORD PTR [rip+iatGetModuleFileNameW]
 test eax,eax
 jz fail
 cmp eax,1024
 jae fail
 lea rdx,[rip+directory]
 mov ecx,eax
scan:
 test ecx,ecx
 jz fail
 dec ecx
 cmp WORD PTR [rdx+rcx*2],92
 jne scan
 mov WORD PTR [rdx+rcx*2+2],0
 lea rcx,[rip+directory]
 call QWORD PTR [rip+iatSetCurrentDirectoryW]
 test eax,eax
 jz fail
 lea rcx,[rip+pythonPath]
 call QWORD PTR [rip+iatGetFileAttributesW]
 cmp eax,-1
 je fail
 # ShellExecuteW(NULL, "open", relative pythonw, "-m desktop.main", folder, SW_SHOWNORMAL)
 xor ecx,ecx
 lea rdx,[rip+openVerb]
 lea r8,[rip+pythonPath]
 lea r9,[rip+parameters]
 lea rax,[rip+directory]
 mov QWORD PTR [rsp+0x20],rax
 mov QWORD PTR [rsp+0x28],1
 call QWORD PTR [rip+iatShellExecuteW]
 cmp rax,32
 jbe fail
 xor ecx,ecx
 call QWORD PTR [rip+iatExitProcess]
fail:
 xor ecx,ecx
 lea rdx,[rip+errorText]
 lea r8,[rip+titleText]
 mov r9d,16
 call QWORD PTR [rip+iatMessageBoxW]
 mov ecx,1
 call QWORD PTR [rip+iatExitProcess]
'''
asm+="\nopenVerb:\n"+wide("open")+"\npythonPath:\n"+wide(r".venv\Scripts\pythonw.exe")+"\nparameters:\n"+wide("-m desktop.main")+"\ntitleText:\n"+wide("ASK by IXAD")+"\nerrorText:\n"+wide("ASK could not launch. Extract the complete project, run SETUP_WINDOWS.bat, and keep ASK.exe next to run.py.")+"\n"
asm+="\n.org 0x1000\nimports:\n"
libraries=[("KERNEL32.dll",["GetModuleFileNameW","SetCurrentDirectoryW","GetFileAttributesW","ExitProcess"]),("SHELL32.dll",["ShellExecuteW"]),("USER32.dll",["MessageBoxW"])]
def rva(label): return f"{label}-entry+0x1000"
for i,(_,names) in enumerate(libraries):
    asm+=f".long {rva('ilt'+str(i))},0,0,{rva('dll'+str(i))},{rva('iat'+str(i))}\n"
asm+=".long 0,0,0,0,0\nimportsEnd:\n.balign 8\n"
for i,(_,names) in enumerate(libraries):
    asm+=f"ilt{i}:\n"
    for n in names: asm+=f".quad {rva('hint'+n)}\n"
    asm+=".quad 0\n"
asm+="iatStart:\n"
for i,(_,names) in enumerate(libraries):
    asm+=f"iat{i}:\n"
    for n in names: asm+=f"iat{n}:\n.quad {rva('hint'+n)}\n"
    asm+=".quad 0\n"
asm+="iatEnd:\n"
for i,(dll,names) in enumerate(libraries):
    asm+=f'dll{i}:\n.asciz "{dll}"\n'
    for n in names: asm+=f'.balign 2\nhint{n}:\n.short 0\n.asciz "{n}"\n'
asm+=".org 0x2000\ndirectory:\n.zero 2048\n"
(ROOT/"launcher"/"ask.s").write_text(asm)
with tempfile.TemporaryDirectory() as t:
    obj=Path(t)/"ask.o"; raw=Path(t)/"ask.bin"
    subprocess.run(["as","--64","-o",str(obj),str(ROOT/"launcher"/"ask.s")],check=True)
    subprocess.run(["objcopy","-O","binary","-j",".text",str(obj),str(raw)],check=True)
    code=raw.read_bytes()
    # Symbol values are offsets into the raw contiguous assembly image.
    symbols={}
    for line in subprocess.check_output(["nm","-n",str(obj)],text=True).splitlines():
        fields=line.split()
        if len(fields)==3: symbols[fields[2]]=int(fields[0],16)
    # Verify all calls/data references have been resolved at assembly time.
    relocs=subprocess.check_output(["objdump","-r",str(obj)],text=True)
    assert "R_X86_64" not in relocs,relocs
def p(fmt,*v):return struct.pack("<"+fmt,*v)
def align(n,a):return (n+a-1)//a*a
headers_size=0x200
sections=[(b".text",0x1000,code[:0x1000],0x60000020),(b".idata",0x2000,code[0x1000:0x2000],0xC0000040),(b".data",0x3000,code[0x2000:],0xC0000040)]
dos=bytearray(0x80);dos[:2]=b"MZ";struct.pack_into("<I",dos,0x3c,0x80)
coff=p("HHIIIHH",0x8664,len(sections),0,0,0,240,0x0022)
# PE32+ optional header, GUI subsystem (2); fixed image without relocation-dependent references.
opt=p("HBBIIIIIQIIHHHHHHIIIIHHQQQQII",0x20b,0,0,0x1000,0x1800,0,0x1000,0x1000,0x140000000,0x1000,0x200,6,0,0,0,6,0,0,0x4000,headers_size,0,2,0x0100,0x100000,0x1000,0x100000,0x1000,0,16)
assert len(opt)==112
dirs=[(0,0)]*16
dirs[1]=(symbols["imports"]+0x1000,symbols["importsEnd"]-symbols["imports"])
dirs[12]=(symbols["iatStart"]+0x1000,symbols["iatEnd"]-symbols["iatStart"])
opt+=b"".join(p("II",*d) for d in dirs)
assert len(opt)==240
head=bytes(dos)+b"PE\0\0"+coff+opt
offset=headers_size
parts=[]
for name,rva_,data,flags in sections:
    size=align(len(data),0x200)
    head+=p("8sIIIIIIHHI",name,len(data),rva_,size,offset,0,0,0,0,flags)
    parts.append(data.ljust(size,b"\0"));offset+=size
assert len(head)<=headers_size
out=ROOT/"ASK.exe"
out.write_bytes(head.ljust(headers_size,b"\0")+b"".join(parts))
print(f"Built {out.name}: {out.stat().st_size} bytes")
