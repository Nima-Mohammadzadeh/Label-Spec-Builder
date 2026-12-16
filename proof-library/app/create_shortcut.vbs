Option Explicit
Dim shell, fso, app, base, shortcut
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
app = fso.GetParentFolderName(WScript.ScriptFullName)
base = fso.GetParentFolderName(app)
Set shortcut = shell.CreateShortcut(fso.BuildPath(shell.SpecialFolders("Desktop"), "Proof Library.lnk"))
shortcut.TargetPath = fso.BuildPath(base, "Launch_Proof_Library.bat")
shortcut.Arguments = "--start"
shortcut.WorkingDirectory = base
shortcut.IconLocation = fso.BuildPath(app, "assets\proof_library.ico") & ",0"
shortcut.Description = "Proof Library - start the host and open the workspace"
shortcut.Save
WScript.Echo "Proof Library desktop shortcut created."
