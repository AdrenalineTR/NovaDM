Unicode true
Target amd64-unicode
!define MUI_ICON "NovaDM.ico"
!define MUI_UNICON "NovaDM.ico"
!include "MUI2.nsh"
!include "WinVer.nsh"
!include "FileFunc.nsh"
Name "NovaDM"
Caption "NovaDM 0.4.14"
OutFile "/mnt/data/NovaDM-Setup-0.4.14-x64.exe"
InstallDir "$LOCALAPPDATA\Programs\NovaDM"
RequestExecutionLevel user
SetCompressor /SOLID lzma
VIProductVersion "0.4.14.0"
VIAddVersionKey "ProductName" "NovaDM"
VIAddVersionKey "FileDescription" "NovaDM Kurulumu"
VIAddVersionKey "FileVersion" "0.4.14"
VIAddVersionKey "LegalCopyright" "NovaDM • MIT"
Var SetupMode
!define MUI_WELCOMEPAGE_TEXT "$SetupMode · Windows 10 / 11 x64$\r$\n$(guideintro)"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\NovaDM.exe"
!define MUI_FINISHPAGE_SHOWREADME "$INSTDIR\Uzantilar"
!define MUI_FINISHPAGE_SHOWREADME_TEXT "$(guideopen)"
!define MUI_FINISHPAGE_SHOWREADME_NOTCHECKED
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!include "languages.nsh"
!insertmacro MUI_RESERVEFILE_LANGDLL
Function .onInit
 !insertmacro MUI_LANGDLL_DISPLAY
 SetRegView 64
 StrCpy $SetupMode "NovaDM 0.4.14"
 IfFileExists "$INSTDIR\NovaDM.exe" 0 fresh
 ReadRegStr $0 HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\NovaDM" "DisplayVersion"
 StrCpy $SetupMode "$(upgradeLabel)  $0 → 0.4.14"
 fresh:
 ${GetParameters} $0
 ClearErrors
 ${GetOptions} "$0" "/NOVAPID=" $1
 IfErrors donewait
 System::Call 'kernel32::OpenProcess(i 0x00100000,i 0,i r1)p.r2'
 StrCmp $2 0 donewait
 System::Call 'kernel32::WaitForSingleObject(p r2,i 30000)i.r3'
 System::Call 'kernel32::CloseHandle(p r2)'
 StrCmp $3 0 donewait
 MessageBox MB_OK "$(guideclose)"
 Abort
 donewait:

 ${IfNot} ${AtLeastWin10}
 MessageBox MB_OK "Windows 10 / 11 x64"
 Abort
 ${EndIf}
FunctionEnd
Section
 SetShellVarContext current
 ; Use a private copy so upgrades can also stop 0.4.x installations.
 InitPluginsDir
 SetOutPath "$PLUGINSDIR\stop"
 File "/tmp/nd/runtime/NovaDMBridge.exe"
 File "/tmp/nd/runtime/native_bridge.py"
 File "/tmp/nd/runtime/python314.zip"
 File "/tmp/nd/runtime/python314._pth"
 File "/tmp/nd/runtime/*.dll"
 File "/tmp/nd/runtime/*.pyd"
 CreateDirectory "$INSTDIR"
 FileOpen $9 "$INSTDIR\.maintenance" w
 FileClose $9
 nsExec::ExecToStack /TIMEOUT=45000 '"$PLUGINSDIR\stop\NovaDMBridge.exe" --stop-install "$INSTDIR"'
 Pop $0
 Pop $1
 StrCmp $0 "0" stopped
 Delete "$INSTDIR\.maintenance"
 MessageBox MB_OK|MB_ICONEXCLAMATION "$(guideclose)"
 Abort
 stopped:
 IfFileExists "$INSTDIR\NovaDM.exe" skipLanguage
 IfFileExists "$INSTDIR\setup-language.txt" skipLanguage
 FileOpen $9 "$INSTDIR\setup-language.txt" w
 FileWrite $9 "$LANGUAGE"
 FileClose $9
 skipLanguage:
 SetOutPath "$INSTDIR"
 File /x python.exe /x pythonw.exe /x python.cat "/tmp/nd/runtime/*"
 SetOutPath "$INSTDIR\Uzantilar"
 File /r "/tmp/nd/ext/*"
 SetOutPath "$INSTDIR"
 nsExec::ExecToLog '"$INSTDIR\NovaDMBridge.exe" --register --app "$INSTDIR\NovaDM.exe"'
 Pop $0
 StrCmp $0 "0" +2
 MessageBox MB_OK|MB_ICONEXCLAMATION "$(guidefail)"
 CreateDirectory "$SMPROGRAMS\NovaDM"
 CreateShortcut "$SMPROGRAMS\NovaDM\NovaDM.lnk" "$INSTDIR\NovaDM.exe" "" "$INSTDIR\NovaDM-040.ico" 0
 CreateShortcut "$SMPROGRAMS\NovaDM\NovaDM Extensions.lnk" "$INSTDIR\Uzantilar"
 CreateShortcut "$DESKTOP\NovaDM.lnk" "$INSTDIR\NovaDM.exe" "" "$INSTDIR\NovaDM-040.ico" 0
 Delete "$INSTDIR\.maintenance"
 WriteUninstaller "$INSTDIR\Kaldir.exe"
 SetRegView 64
 !define UNKEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\NovaDM"
 WriteRegStr HKCU "${UNKEY}" "InstallLocation" "$INSTDIR"
 WriteRegDWORD HKCU "${UNKEY}" "NoModify" 1
 WriteRegDWORD HKCU "${UNKEY}" "NoRepair" 1
 WriteRegStr HKCU "${UNKEY}" "DisplayName" "NovaDM"
 WriteRegStr HKCU "${UNKEY}" "DisplayVersion" "0.4.14"
 WriteRegStr HKCU "${UNKEY}" "DisplayIcon" "$INSTDIR\NovaDM.exe"
 WriteRegStr HKCU "${UNKEY}" "UninstallString" '"$INSTDIR\Kaldir.exe"'
 nsExec::ExecToLog '"$INSTDIR\NovaDMBridge.exe" --merge-entries'
 Pop $0
SectionEnd
Section "Uninstall"
 SetShellVarContext current
 FileOpen $9 "$INSTDIR\.maintenance" w
 FileClose $9
 nsExec::ExecToStack /TIMEOUT=45000 '"$INSTDIR\NovaDMBridge.exe" --stop-install "$INSTDIR"'
 Pop $0
 Pop $1
 StrCmp $0 "0" stopped
 Delete "$INSTDIR\.maintenance"
 MessageBox MB_OK|MB_ICONEXCLAMATION "$(guideclose)"
 Abort
 stopped:
 nsExec::ExecToLog '"$INSTDIR\NovaDMBridge.exe" --unregister'
 Pop $0
 SetRegView 64
 DeleteRegKey HKCU "${UNKEY}"
 Delete "$DESKTOP\NovaDM.lnk"
 Delete "$SMPROGRAMS\NovaDM\NovaDM.lnk"
 Delete "$SMPROGRAMS\NovaDM\NovaDM Extensions.lnk"
 RMDir "$SMPROGRAMS\NovaDM"
 !include "/tmp/nd/delete.nsh"
 Delete "$INSTDIR\.maintenance"
 Delete "$INSTDIR\setup-language.txt"
 Delete "$INSTDIR\Kaldir.exe"
 RMDir "$INSTDIR"
SectionEnd

Function .onInstFailed
 Delete "$INSTDIR\.maintenance"
FunctionEnd
Function un.onUninstFailed
 Delete "$INSTDIR\.maintenance"
FunctionEnd
