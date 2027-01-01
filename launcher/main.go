//go:build windows
package main

import (
 "fmt"
 "os"
 "os/exec"
 "path/filepath"
 "syscall"
 "time"
 "unsafe"
)

var messageBox = syscall.NewLazyDLL("user32.dll").NewProc("MessageBoxW")

func alert(s string) {
 title,_:=syscall.UTF16PtrFromString("ASK by IXAD")
 text,_:=syscall.UTF16PtrFromString(s)
 messageBox.Call(0,uintptr(unsafe.Pointer(text)),uintptr(unsafe.Pointer(title)),0x10)
}
func exists(p string) bool { i,e:=os.Stat(p);return e==nil && !i.IsDir() }
func main() {
 self,e:=os.Executable()
 if e!=nil {alert("Cannot find the ASK installation folder.");return}
 root:=filepath.Dir(self)
 if !exists(filepath.Join(root,"run.py")) {
  alert("Extract the complete ASK project. ASK.exe must stay in the same folder as run.py and web.");return
 }
 python:=filepath.Join(root,".venv","Scripts","python.exe")
 args:=[]string{"-m","desktop.main"}
 if !exists(python) {
  if py,err:=exec.LookPath("py.exe");err==nil {
   python=py;args=append([]string{"-3"},args...)
  } else if py,err:=exec.LookPath("python.exe");err==nil {
   python=py
  } else {alert("Python was not found. Install Python and run SETUP_WINDOWS.bat first.");return}
 }
 logDir:=filepath.Join(root,"data")
 if e=os.MkdirAll(logDir,0700);e!=nil{alert("Cannot write to ASK folder. Extract it to a writable folder such as Documents.");return}
 logFile,e:=os.OpenFile(filepath.Join(logDir,"desktop.log"),os.O_CREATE|os.O_WRONLY|os.O_APPEND,0600)
 if e!=nil {alert("Cannot open desktop.log.");return}
 defer logFile.Close()
 fmt.Fprintln(logFile,"ASK launcher start",time.Now().Format(time.RFC3339))
 c:=exec.Command(python,args...)
 c.Dir=root;c.Stdout=logFile;c.Stderr=logFile
 c.SysProcAttr=&syscall.SysProcAttr{HideWindow:true,CreationFlags:0x08000000}
 if e=c.Run();e!=nil{fmt.Fprintln(logFile,e);alert("ASK could not start. Run SETUP_WINDOWS.bat first, or check data\\desktop.log for details.")}
}
