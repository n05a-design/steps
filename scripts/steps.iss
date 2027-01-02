[Setup]
AppId=SHAYE.STEPS.Dev
AppName=STEPS Dev
AppVersion={#Version}
DefaultDirName={localappdata}\Programs\STEPS Dev
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
OutputBaseFilename=STEPS-{#Version}-windows-setup
UninstallDisplayIcon={app}\STEPS.exe
[Files]
Source: "{#Payload}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
[Icons]
Name: "{userprograms}\STEPS Dev"; Filename: "{app}\STEPS.exe"
