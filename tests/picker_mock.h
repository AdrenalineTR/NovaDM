#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#include <wchar.h>
typedef int HWND,BOOL,UINT,LPARAM,WPARAM,UINT_PTR,PIDLIST_ABSOLUTE;
#define CALLBACK
#define OleUninitialize() ((void)0)
#define TRUE 1
#define FALSE 0
#define WM_INITDIALOG 1
#define BFFM_INITIALIZED 2
#define WS_EX_TOPMOST 1
#define WS_EX_LAYERED 2
#define WS_EX_TOOLWINDOW 4
#define WS_POPUP 8
#define HWND_TOPMOST 9
#define SWP_NOMOVE 1
#define SWP_NOSIZE 2
#define SWP_SHOWWINDOW 4
#define SW_SHOW 5
#define LWA_ALPHA 2
#define ARRAYSIZE(a) 8
#define BIF_RETURNONLYFSDIRS 1
#define BIF_NEWDIALOGSTYLE 2
#define BIF_EDITBOX 4
#define OFN_FILEMUSTEXIST 1
#define OFN_PATHMUSTEXIST 2
#define OFN_NOCHANGEDIR 4
#define OFN_EXPLORER 8
#define OFN_ENABLEHOOK 16
#define ExitProcess(n) return n
#define GetSystemMetrics(i) 100
#define GetModuleHandleW(x) 1
#define CreateWindowExW(flags,...) (((flags)&7)==7 ? (live=11) : 0)
#define SetLayeredWindowAttributes(h,c,a,f) (transparent=((h)==11&&(a)==0))
#define ShowWindow(h,s) ((void)0)
#define GetParent(h) 22
#define SetWindowPos(h,t,...) (top=((h)==22&&(t)==HWND_TOPMOST))
#define SetForegroundWindow(h) (front=(h))
#define DestroyWindow(h) (live=((h)==11?0:-1))
#define CoTaskMemFree(id) ((void)0)
static int live,transparent,front,top,folder,fail,cancel,seen;
static wchar_t result[8];
typedef struct {int hwndOwner,ulFlags;int (*lpfn)(int,int,int,int);} BROWSEINFOW;
static struct {int hwndOwner,lStructSize,nMaxFile,Flags;wchar_t *lpstrFile;int (*lpfnHook)(int,int,int,int);} ofn;
static int check(int owner){
    if(owner!=11||live!=11||!transparent||front!=11)exit(20);
    seen=1;return !cancel;
}
typedef int HRESULT, IFileOpenDialog, IShellItem, FILEOPENDIALOGOPTIONS;
typedef wchar_t *PWSTR;
typedef unsigned int DWORD;
typedef long LONG;
#define FAILED(h) ((h)<0)
#define SUCCEEDED(h) ((h)>=0)
#define HRESULT_FROM_WIN32(x) (-(x))
#define ERROR_CANCELLED 1223
#define E_FAIL -1
#define FOS_PICKFOLDERS 1
#define FOS_FORCEFILESYSTEM 2
#define FOS_PATHMUSTEXIST 4
#define FOS_NOCHANGEDIR 8
#define SIGDN_FILESYSPATH 9
static int dialogRef,itemRefs,startSet,options,freed,mockTimer;
static wchar_t initial[8];
#define makeOwner() CreateWindowExW(WS_EX_TOPMOST|WS_EX_TOOLWINDOW|WS_EX_LAYERED)
#define SetTimer(h,n,i,cb) (mockTimer=1)
#define KillTimer(h,n) (mockTimer=0)
#define CoCreateInstance(a,b,c,d,p) (dialogRef=1,dialog=&dialogRef,0)
#define IFileOpenDialog_GetOptions(d,p) (*(p)=16,0)
#define IFileOpenDialog_SetOptions(d,o) (options=(o),0)
#define GetEnvironmentVariableW(k,b,n) (wcscpy(b,L"C:/Ü"),4)
#define SHCreateItemFromParsingName(a,b,c,d) (start=&itemRefs,itemRefs++,0)
#define IFileOpenDialog_SetFolder(d,i) (startSet=!wcscmp(initial,L"C:/Ü"))
#define IShellItem_Release(i) (--itemRefs)
#define IFileOpenDialog_Release(d) (--dialogRef)
#define IFileOpenDialog_GetResult(d,s) (*(s)=&itemRefs,itemRefs++,0)
#define IShellItem_GetDisplayName(i,f,p) (*(p)=L"C:/A",0)
#define lstrlenW wcslen
#define lstrcpyW wcscpy
#undef CoTaskMemFree
#define CoTaskMemFree(path) (freed=1)
static int show(int owner){
    check(owner);
    if(!mockTimer||!startSet||options!=31)exit(22);
    return cancel?-1223:fail?-1:0;
}
#define IFileOpenDialog_Show(d,h) show(h)
static int check_file(void){
    check(ofn.hwndOwner);
    if(ofn.lpfnHook || (ofn.Flags&OFN_ENABLEHOOK) || !(ofn.Flags&OFN_EXPLORER)) exit(21);
    return !fail&&!cancel;
}
#define GetOpenFileNameW(p) check_file()
#define CommDlgExtendedError() fail
int run(void);
static LONG centered(LONG,LONG,LONG,LONG,LONG);
int main(int argc,char **argv){
    folder=!strcmp(argv[1],"folder");fail=!strcmp(argv[2],"error");cancel=!strcmp(argv[2],"cancel");
    if(centered(100,1100,400,0,1920)!=400 ||
       centered(-1700,-700,600,-1920,0)!=-1500 ||
       centered(-200,200,600,0,1920)!=0 ||
       centered(1800,2000,600,0,1920)!=1320 ||
       centered(0,800,1200,0,800)!=0) return 24;
    int rc=run();
    if(mockTimer||dialogRef||itemRefs)return 25;
    if(folder&&!fail&&!cancel&&(!freed||wcscmp(result,L"C:/A")))return 26;
    return !(seen&&live==0&&front==11&&rc==fail);
}
