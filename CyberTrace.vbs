' Double-click to start CyberTrace as a normal app (no black windows).
Set sh = CreateObject("WScript.Shell"): Set fso = CreateObject("Scripting.FileSystemObject")
root = fso.GetParentFolderName(WScript.ScriptFullName)
pyw = root & "\backend\.venv\Scripts\pythonw.exe"
If Not fso.FileExists(pyw) Then
  MsgBox "Setup has not been run yet." & vbCrLf & "Double-click setup.bat once, then open CyberTrace again.", 48, "CyberTrace"
Else
  sh.CurrentDirectory = root & "\backend"
  sh.Run """" & pyw & """ launcher.py", 0, False
End If
