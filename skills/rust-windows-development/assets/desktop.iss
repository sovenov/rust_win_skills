; Example for Inno Setup 7. Copy to a disposable packaging directory.
; Put the x86 and x64 editions of the same application in the two folders.
; Replace identity, title, executable and version before using for a real product.
#define ProductId "RustSkills.Catalog.Example"
#define Title "Rust Skills Catalog"
#define Binary "catalog.exe"
#define Version "0.1.0"

[Setup]
AppId={#ProductId}
AppName={#Title}
AppVersion={#Version}
DefaultDirName={localappdata}\Programs\{#Title}
PrivilegesRequired=lowest
MinVersion=10.0.14393
ArchitecturesAllowed=x86compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=out
OutputBaseFilename=Catalog-Setup-{#Version}
WizardStyle=modern
UninstallDisplayIcon={app}\{#Binary}
Compression=lzma2
SolidCompression=yes

[Files]
Source: "x64\{#Binary}"; DestDir: "{app}"; Check: Is64BitInstallMode
Source: "x86\{#Binary}"; DestDir: "{app}"; Check: not Is64BitInstallMode; Flags: solidbreak

[Icons]
Name: "{userprograms}\{#Title}"; Filename: "{app}\{#Binary}"
