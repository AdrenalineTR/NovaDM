#define COBJMACROS
#define UNICODE
#define _UNICODE
#define INITGUID
#include <windows.h>
#include <commdlg.h>
#include <shlobj.h>
#include <shellapi.h>
#include <shobjidl.h>

static WCHAR result[32768], label[256];
static OPENFILENAMEW ofn;
static BOOL folder;
static LRESULT CALLBACK proc(HWND h, UINT msg, WPARAM w, LPARAM l) {
    if (msg == WM_DROPFILES) {
        HDROP drop=(HDROP)w;
        BOOL ok=FALSE;
        if (DragQueryFileW(drop,0xffffffff,NULL,0)==1 &&
            DragQueryFileW(drop,0,NULL,0)<ARRAYSIZE(result) &&
            DragQueryFileW(drop,0,result,ARRAYSIZE(result))) {
            DWORD attr=GetFileAttributesW(result);
            ok=attr!=INVALID_FILE_ATTRIBUTES && !!(attr&FILE_ATTRIBUTE_DIRECTORY)==folder;
        }
        DragFinish(drop);
        if (ok) DestroyWindow(h);
        else {result[0]=0; MessageBeep(MB_ICONWARNING);}
        return 0;
    }
    if (msg==WM_PAINT) {
        PAINTSTRUCT ps;
        HDC dc=BeginPaint(h,&ps);
        RECT rc;
        GetClientRect(h,&rc);
        SetBkMode(dc,TRANSPARENT);
        SetTextColor(dc,GetSysColor(COLOR_WINDOWTEXT));
        DrawTextW(dc,label,-1,&rc,DT_CENTER|DT_VCENTER|DT_SINGLELINE|DT_NOPREFIX);
        EndPaint(h,&ps);
        return 0;
    }
    if (msg==WM_KEYDOWN && w==VK_ESCAPE) {DestroyWindow(h);return 0;}
    if (msg==WM_DESTROY) {PostQuitMessage(0);return 0;}
    return DefWindowProcW(h,msg,w,l);
}
/* Position the transparent owner over the originating application. */
static RECT anchor,workArea;
static void captureAnchor(void) {
    HWND app=GetForegroundWindow();
    MONITORINFO info={sizeof(info)};
    if(GetMonitorInfoW(MonitorFromWindow(app,MONITOR_DEFAULTTOPRIMARY),&info))
        workArea=info.rcWork;
    else SystemParametersInfoW(SPI_GETWORKAREA,0,&workArea,0);
    if(!app || IsIconic(app) || !GetWindowRect(app,&anchor)) anchor=workArea;
}

/* center arithmetic */
static LONG centered(LONG start,LONG end,LONG size,LONG low,LONG high) {
    LONG pos=start+(end-start-size)/2;
    if(pos>high-size)pos=high-size;
    return pos<low?low:pos;
}
/* end arithmetic */

static void CALLBACK centerOnce(HWND owner,UINT msg,UINT_PTR id,DWORD tick) {
    HWND dialog=GetLastActivePopup(owner);
    RECT r;
    if (!dialog || dialog==owner || GetWindow(dialog,GW_OWNER)!=owner ||
        !IsWindowVisible(dialog) || !GetWindowRect(dialog,&r)) return;
    KillTimer(owner,id);
    LONG x=centered(anchor.left,anchor.right,r.right-r.left,workArea.left,workArea.right);
    LONG y=centered(anchor.top,anchor.bottom,r.bottom-r.top,workArea.top,workArea.bottom);
    SetWindowPos(dialog,HWND_TOPMOST,x,y,0,0,SWP_NOSIZE);
    SetForegroundWindow(dialog);
}
static HWND makeOwner(void) {
    return CreateWindowExW(WS_EX_TOPMOST|WS_EX_TOOLWINDOW|WS_EX_LAYERED,
        L"STATIC",L"NovaDM",WS_POPUP,anchor.left,anchor.top,
        anchor.right-anchor.left,anchor.bottom-anchor.top,NULL,NULL,GetModuleHandleW(NULL),NULL);
}
static WCHAR initial[32768];
/* browse helpers */
static BOOL pickFolder(HWND owner) {
    IFileOpenDialog *dialog=NULL;
    HRESULT hr=CoCreateInstance(&CLSID_FileOpenDialog,NULL,CLSCTX_INPROC_SERVER,
                                &IID_IFileOpenDialog,(void**)&dialog);
    if(FAILED(hr))return FALSE;
    FILEOPENDIALOGOPTIONS opts=0;
    hr=IFileOpenDialog_GetOptions(dialog,&opts);
    if(SUCCEEDED(hr))
        hr=IFileOpenDialog_SetOptions(dialog,opts|FOS_PICKFOLDERS|FOS_FORCEFILESYSTEM|
                                     FOS_PATHMUSTEXIST|FOS_NOCHANGEDIR);
    DWORD n=GetEnvironmentVariableW(L"NOVA_INITIAL_FOLDER",initial,ARRAYSIZE(initial));
    if(SUCCEEDED(hr) && n && n<ARRAYSIZE(initial)){
        IShellItem *start=NULL;
        if(SUCCEEDED(SHCreateItemFromParsingName(initial,NULL,&IID_IShellItem,(void**)&start))){
            /* If the drive disappeared, let Windows choose the fallback. */
            IFileOpenDialog_SetFolder(dialog,start);
            IShellItem_Release(start);
        }
    }
    if(SUCCEEDED(hr))hr=IFileOpenDialog_Show(dialog,owner);
    if(SUCCEEDED(hr)){
        IShellItem *selected=NULL;
        hr=IFileOpenDialog_GetResult(dialog,&selected);
        if(SUCCEEDED(hr)){
            PWSTR path=NULL;
            hr=IShellItem_GetDisplayName(selected,SIGDN_FILESYSPATH,&path);
            if(SUCCEEDED(hr)){
                if((DWORD)lstrlenW(path)>=ARRAYSIZE(result))hr=E_FAIL;
                else lstrcpyW(result,path);
                CoTaskMemFree(path);
            }
            IShellItem_Release(selected);
        }
    }
    IFileOpenDialog_Release(dialog);
    return SUCCEEDED(hr)||hr==HRESULT_FROM_WIN32(ERROR_CANCELLED);
}

void entry(void) {
    WCHAR target[16],mode[16];
    if (!GetEnvironmentVariableW(L"NOVA_PICK",target,16) ||
        !GetEnvironmentVariableW(L"NOVA_MODE",mode,16)) ExitProcess(1);
    folder=!lstrcmpW(target,L"folder");
    if (!folder && lstrcmpW(target,L"source")) ExitProcess(1);
    captureAnchor();
    if (FAILED(OleInitialize(NULL))) ExitProcess(1);
    if (!lstrcmpW(mode,L"drop")) {
        if (!GetEnvironmentVariableW(L"NOVA_DROP_LABEL",label,256)) ExitProcess(1);
        WNDCLASSW wc={0};
        wc.hInstance=GetModuleHandleW(NULL);
        wc.lpszClassName=L"NovaDMDrop";
        wc.lpfnWndProc=proc;
        wc.hCursor=LoadCursor(NULL,IDC_ARROW);
        wc.hbrBackground=(HBRUSH)(COLOR_WINDOW+1);
        if (!RegisterClassW(&wc)) ExitProcess(1);
        HWND h=CreateWindowExW(WS_EX_ACCEPTFILES|WS_EX_TOPMOST,wc.lpszClassName,L"NovaDM",
            WS_VISIBLE|WS_CAPTION|WS_SYSMENU,(GetSystemMetrics(SM_CXSCREEN)-490)/2,
            (GetSystemMetrics(SM_CYSCREEN)-200)/2,490,200,NULL,NULL,wc.hInstance,NULL);
        if (!h) ExitProcess(1);
        MSG m;
        while(GetMessageW(&m,NULL,0,0)>0){TranslateMessage(&m); DispatchMessageW(&m);}
    } else if (!lstrcmpW(mode,L"browse")) {
        /* A transparent tool window can activate without flashing a taskbar button. */
        HWND owner=makeOwner();
        if (!owner) {OleUninitialize();ExitProcess(1);}
        BOOL ok=SetLayeredWindowAttributes(owner,0,0,LWA_ALPHA);
        if (ok) {
            ShowWindow(owner,SW_SHOW);
            SetForegroundWindow(owner);
            UINT_PTR timer=SetTimer(owner,1,50,centerOnce);
            if (folder) {
                ok=pickFolder(owner);
            } else {
                ofn.lStructSize=sizeof(ofn);
                ofn.hwndOwner=owner;
                ofn.lpstrFile=result;
                ofn.nMaxFile=ARRAYSIZE(result);
                ofn.Flags=OFN_FILEMUSTEXIST|OFN_PATHMUSTEXIST|OFN_NOCHANGEDIR|
                          OFN_EXPLORER;
                if (!GetOpenFileNameW(&ofn)) {
                    ok=CommDlgExtendedError()==0;
                    result[0]=0;
                }
            }
            if(timer)KillTimer(owner,timer);
        }
        DestroyWindow(owner);
        if (!ok) {OleUninitialize();ExitProcess(1);}
    } else ExitProcess(1);
    OleUninitialize();
    DWORD bytes=lstrlenW(result)*sizeof(WCHAR),written=0;
    if(bytes && (!WriteFile(GetStdHandle(STD_OUTPUT_HANDLE),result,bytes,&written,NULL)||written!=bytes))ExitProcess(1);
    ExitProcess(0);
}
