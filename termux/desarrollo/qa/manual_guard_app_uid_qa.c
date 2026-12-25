/* Disposable app-UID compatibility fixture; never run against owner data. */
#define main guard_main
#include "manual_guard_bionic_qa.c"
#undef main
static int proc_path(char *out,size_t len,long pid,const char *name) {
    return snprintf(out,len,"/proc/%ld/%s",pid,name)>0;
}
static int readlink_equal(long pid,const char *name,const char *expected) {
    char p[128],actual[4096];proc_path(p,sizeof(p),pid,name);
    ssize_t n=readlink(p,actual,sizeof(actual)-1);
    if(n<0){printf("SIBLING_%s_BLOCKED errno=%d\n",name,errno);return 0;}
    actual[n]=0;
    if(strcmp(actual,expected)){printf("SIBLING_%s_MISMATCH\n",name);return 0;}
    return 1;
}
static int env_equal(long pid,const char *home,const char *prefix) {
    char p[128];proc_path(p,sizeof(p),pid,"environ");
    int fd=open(p,O_RDONLY|O_NOFOLLOW|O_NONBLOCK);
    if(fd<0){printf("SIBLING_ENV_BLOCKED errno=%d\n",errno);return 0;}
    char *buf=malloc(128*1024+1);CHECK(buf);
    size_t off=0;ssize_t n;
    while((n=read(fd,buf+off,128*1024+1-off))>0){off+=(size_t)n;if(off>128*1024)break;}
    close(fd);
    if(n<0 || off>128*1024 || !off || buf[off-1]!=0){free(buf);puts("SIBLING_ENV_INVALID");return 0;}
    int h=0,pf=0;
    for(size_t i=0;i<off;i+=strlen(buf+i)+1){
        if(!strncmp(buf+i,"HOME=",5)){if(strcmp(buf+i+5,home)||h++){free(buf);return 0;}}
        if(!strncmp(buf+i,"PREFIX=",7)){if(strcmp(buf+i+7,prefix)||pf++){free(buf);return 0;}}
    }
    free(buf);
    if(h!=1||pf!=1){puts("SIBLING_ENV_MISMATCH");return 0;}
    puts("SIBLING_ENV_VERIFIED_ONLY_HOME_PREFIX");return 1;
}
int main(int argc,char **argv){
    if(argc==3&&!strcmp(argv[1],"--guard")){
        char *a[]={argv[0],argv[2],NULL};return guard_main(2,a);
    }
    if(argc==2&&!strcmp(argv[1],"--supervise")){
        printf("%ld\n",(long)getpid());fflush(stdout);sleep(30);return 0;
    }
    if(argc==7&&!strcmp(argv[1],"--probe")){
        char *end=NULL;long pid=strtol(argv[2],&end,10);CHECK(end&&!*end&&pid>1);
        char proc[128];snprintf(proc,sizeof(proc),"/proc/%ld",pid);struct stat st;
        if(stat(proc,&st)||st.st_uid!=getuid()){puts("SIBLING_UID_UNVERIFIED");return 21;}
        int f=open("/proc/sys/kernel/random/boot_id",O_RDONLY|O_NOFOLLOW);
        if(f<0){printf("BOOT_ID_BLOCKED errno=%d\n",errno);return 22;}
        char boot[64];ssize_t n=read(f,boot,sizeof(boot));close(f);
        if(n<36){puts("BOOT_ID_INVALID");return 23;}
        puts("BOOT_ID_READABLE");
        if(!readlink_equal(pid,"cwd",argv[3])||!readlink_equal(pid,"exe",argv[4]))return 24;
        if(!env_equal(pid,argv[5],argv[6]))return 25;
        puts("APP_UID_SIBLING_PROBE_PASS");return 0;
    }
    return 2;
}
