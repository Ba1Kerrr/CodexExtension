[Setup]
AppId=CodexExtension.WindowsHostMCP
AppName=CodexExtension Windows Host MCP
AppVersion={#Version}
AppPublisher=CodexExtension
DefaultDirName={localappdata}\Programs\CodexExtension\Windows Host MCP
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputBaseFilename=CodexExtension-Windows-x64-Setup
Compression=lzma2
SolidCompression=yes

[Files]
Source: "{#RuntimeDir}\*"; DestDir: "{app}\.venv\Scripts"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#PluginDir}\*.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PluginDir}\Import-Navicat.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PluginDir}\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PluginDir}\connections.example.json"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#PluginDir}\.env.example"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{userprograms}\ChatGPT Host MCP"; Filename: "{app}\.venv\Scripts\pythonw.exe"; Parameters: """{app}\launcher.py"" --launch"; WorkingDir: "{app}"
Name: "{userstartup}\ChatGPT Host MCP Monitor"; Filename: "{app}\.venv\Scripts\pythonw.exe"; Parameters: """{app}\launcher.py"" --stay"; WorkingDir: "{app}"

[Run]
Filename: "{app}\.venv\Scripts\pythonw.exe"; Parameters: """{app}\launcher.py"" --stay"; WorkingDir: "{app}"; Description: "Start the ChatGPT Host MCP monitor"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurStepChanged(CurStep: TSetupStep);
var
  ResultCode: Integer;
begin
  if CurStep = ssPostInstall then
  begin
    if not Exec(ExpandConstant('{app}\.venv\Scripts\python.exe'),
      AddQuotes(ExpandConstant('{app}\configure.py')) + ' --register',
      ExpandConstant('{app}'), SW_HIDE, ewWaitUntilTerminated, ResultCode) then
      RaiseException('Could not start bundled Python.');
    if ResultCode <> 0 then
      RaiseException('Codex registration failed. Run configure.py --register with the bundled Python for details.');
  end;
end;
