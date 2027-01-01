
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

openVerb:
.short 111,112,101,110 ,0
pythonPath:
.short 46,118,101,110,118,92,83,99,114,105,112,116,115,92,112,121,116,104,111,110,119,46,101,120,101 ,0
parameters:
.short 45,109,32,100,101,115,107,116,111,112,46,109,97,105,110 ,0
titleText:
.short 65,83,75,32,98,121,32,73,88,65,68 ,0
errorText:
.short 65,83,75,32,99,111,117,108,100,32,110,111,116,32,108,97,117,110,99,104,46,32,69,120,116,114,97,99,116,32,116,104,101,32,99,111,109,112,108,101,116,101,32,112,114,111,106,101,99,116,44,32,114,117,110,32,83,69,84,85,80,95,87,73,78,68,79,87,83,46,98,97,116,44,32,97,110,100,32,107,101,101,112,32,65,83,75,46,101,120,101,32,110,101,120,116,32,116,111,32,114,117,110,46,112,121,46 ,0

.org 0x1000
imports:
.long ilt0-entry+0x1000,0,0,dll0-entry+0x1000,iat0-entry+0x1000
.long ilt1-entry+0x1000,0,0,dll1-entry+0x1000,iat1-entry+0x1000
.long ilt2-entry+0x1000,0,0,dll2-entry+0x1000,iat2-entry+0x1000
.long 0,0,0,0,0
importsEnd:
.balign 8
ilt0:
.quad hintGetModuleFileNameW-entry+0x1000
.quad hintSetCurrentDirectoryW-entry+0x1000
.quad hintGetFileAttributesW-entry+0x1000
.quad hintExitProcess-entry+0x1000
.quad 0
ilt1:
.quad hintShellExecuteW-entry+0x1000
.quad 0
ilt2:
.quad hintMessageBoxW-entry+0x1000
.quad 0
iatStart:
iat0:
iatGetModuleFileNameW:
.quad hintGetModuleFileNameW-entry+0x1000
iatSetCurrentDirectoryW:
.quad hintSetCurrentDirectoryW-entry+0x1000
iatGetFileAttributesW:
.quad hintGetFileAttributesW-entry+0x1000
iatExitProcess:
.quad hintExitProcess-entry+0x1000
.quad 0
iat1:
iatShellExecuteW:
.quad hintShellExecuteW-entry+0x1000
.quad 0
iat2:
iatMessageBoxW:
.quad hintMessageBoxW-entry+0x1000
.quad 0
iatEnd:
dll0:
.asciz "KERNEL32.dll"
.balign 2
hintGetModuleFileNameW:
.short 0
.asciz "GetModuleFileNameW"
.balign 2
hintSetCurrentDirectoryW:
.short 0
.asciz "SetCurrentDirectoryW"
.balign 2
hintGetFileAttributesW:
.short 0
.asciz "GetFileAttributesW"
.balign 2
hintExitProcess:
.short 0
.asciz "ExitProcess"
dll1:
.asciz "SHELL32.dll"
.balign 2
hintShellExecuteW:
.short 0
.asciz "ShellExecuteW"
dll2:
.asciz "USER32.dll"
.balign 2
hintMessageBoxW:
.short 0
.asciz "MessageBoxW"
.org 0x2000
directory:
.zero 2048
