#define AppName "Student Grade Manager"
#define AppVersion "1.0.0"
#define AppExe "StudentGradeManager.exe"

[Setup]
AppId={{E725CBFA-4A8D-4E29-AD5B-8A3BE91A3198}
AppName={#AppName}
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\StudentGradeManager
DefaultGroupName={#AppName}
PrivilegesRequired=lowest
OutputDir=..\release_output\setup
OutputBaseFilename=StudentGradeManager_Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\{#AppExe}
DisableProgramGroupPage=yes
CloseApplications=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"

[Files]
Source: "..\release_output\dist\StudentGradeManager\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"
Name: "{userdesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Launch Student Grade Manager"; Flags: nowait postinstall skipifsilent
