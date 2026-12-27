#define UNICODE
#include <windows.h>
#include <shellapi.h>
typedef int (__cdecl *PyEntry)(int, wchar_t **);
void entry(void){
 int n=0;
 WCHAR **args=CommandLineToArgvW(GetCommandLineW(),&n);
 HMODULE py=LoadLibraryExW(L"python314.dll",NULL,LOAD_LIBRARY_SEARCH_APPLICATION_DIR|LOAD_LIBRARY_SEARCH_SYSTEM32);
 PyEntry run=py?(PyEntry)GetProcAddress(py,"Py_Main"):NULL;
 if(!args||!run||n<1){MessageBoxW(NULL,L"NovaDM kurulumu eksik. Kurulumu tekrarlayın.",L"NovaDM",MB_ICONERROR);ExitProcess(1);}
 WCHAR **a=LocalAlloc(LPTR,sizeof(WCHAR*)*(n+5));
 if(!a)ExitProcess(1);
 a[0]=args[0];a[1]=L"-I";a[2]=L"-B";a[3]=L"-m";
#ifdef BRIDGE
 a[4]=L"native_bridge";
#else
 a[4]=L"main";
#endif
 for(int i=1;i<n;i++)a[i+4]=args[i];
 int rc=run(n+4,a);
#ifndef BRIDGE
 if(rc)MessageBoxW(NULL,L"NovaDM başlatılamadı. Kurulumu ve yazma izinlerini kontrol edin.",L"NovaDM",MB_ICONERROR);
#endif
 ExitProcess(rc);
}
unsigned long _tls_index;
