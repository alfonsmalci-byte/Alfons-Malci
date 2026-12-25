/* QA only. Tests libc primitives in an isolated shell process, not
 * Termux Python, Android application UID, or any device data. */
#define _GNU_SOURCE
#include <sys/prctl.h>
#include <sys/wait.h>
#include <sys/types.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <unistd.h>
#include <stdio.h>
#include <stdlib.h>
#include <signal.h>
#include <errno.h>
#include <poll.h>
#include <dlfcn.h>
#include <string.h>
#define CHECK(x) do { if(!(x)) { fprintf(stderr,"FAIL line=%d errno=%d\n",__LINE__,errno); exit(1); } } while(0)
typedef int (*prctl_fn)(int,unsigned long,unsigned long,unsigned long,unsigned long);
typedef int (*rename_fn)(int,const char*,int,const char*,unsigned int);
static int bind_parent(prctl_fn fn,pid_t expected) {
    return expected>1 && getppid()==expected && fn(PR_SET_PDEATHSIG,SIGKILL,0,0,0)==0 && getppid()==expected;
}
static void death(prctl_fn fn) {
    int ready[2],go[2],output[2]; CHECK(pipe(ready)==0&&pipe(go)==0&&pipe(output)==0);
    pid_t parent=fork(); CHECK(parent>=0);
    if(parent==0) {
        close(ready[0]);close(go[1]);close(output[0]);
        pid_t self=getpid(),child=fork(); if(child<0)_exit(8);
        if(child==0) {
            if(!bind_parent(fn,self))_exit(9);
            if(write(ready[1],"r",1)!=1)_exit(10);
            char b;if(read(go[0],&b,1)==1)(void)write(output[1],"x",1);
            _exit(0);
        }
        close(ready[1]);close(go[0]);close(output[1]);
        int status;waitpid(child,&status,0);_exit(0);
    }
    close(ready[1]);close(go[0]);close(output[1]);
    struct pollfd f={.fd=ready[0],.events=POLLIN};CHECK(poll(&f,1,3000)==1);
    char b;CHECK(read(ready[0],&b,1)==1&&b=='r');
    CHECK(kill(parent,SIGKILL)==0);int status;CHECK(waitpid(parent,&status,0)==parent&&WIFSIGNALED(status));
    // Wait for grandchild's output pipe to close after its own death.
    // Send no signal to any unidentified PID. If it is still alive after
    // timeout, close go to allow clean exit and mark test failed.
    f=(struct pollfd){.fd=output[0],.events=POLLIN|POLLHUP};
    int r=poll(&f,1,3000);
    if(r!=1 || !(f.revents&POLLHUP)){close(go[1]);CHECK(0);}
    CHECK(read(output[0],&b,1)==0);
    close(go[1]);close(ready[0]);close(output[0]);
    puts("PDEATHSIG_SUBPROCESS_TERMINATED");
}
static void normal(prctl_fn fn) {
    pid_t self=getpid(),c=fork();CHECK(c>=0);
    if(c==0)_exit(bind_parent(fn,self)&&!bind_parent(fn,1)?0:9);
    int status;CHECK(waitpid(c,&status,0)==c&&WIFEXITED(status)&&WEXITSTATUS(status)==0);
    puts("PDEATHSIG_NORMAL_AND_INVALID_PARENT");
}
static void noreplace(rename_fn fn,const char* dir) {
    int fd=open(dir,O_RDONLY|O_DIRECTORY|O_NOFOLLOW);CHECK(fd>=0);
    CHECK(mkdirat(fd,"stage",0700)==0&&mkdirat(fd,"target",0700)==0);
    struct stat s1,s2;CHECK(fstatat(fd,"target",&s1,AT_SYMLINK_NOFOLLOW)==0);
    errno=0;CHECK(fn(fd,"stage",fd,"target",1)==-1&&errno==EEXIST);
    CHECK(fstatat(fd,"target",&s2,AT_SYMLINK_NOFOLLOW)==0&&s1.st_ino==s2.st_ino&&s1.st_dev==s2.st_dev);
    CHECK(fstatat(fd,"stage",&s1,AT_SYMLINK_NOFOLLOW)==0);
    CHECK(fn(fd,"stage",fd,"published",1)==0);
    CHECK(fstatat(fd,"published",&s2,AT_SYMLINK_NOFOLLOW)==0&&s1.st_ino==s2.st_ino);
    CHECK(fsync(fd)==0);
    CHECK(unlinkat(fd,"published",AT_REMOVEDIR)==0&&unlinkat(fd,"target",AT_REMOVEDIR)==0);
    close(fd);puts("RENAME_NOREPLACE_AND_DIRECTORY_FSYNC");
}
int main(int argc,char **argv) {
    CHECK(argc==2);alarm(15);
    prctl_fn p=(prctl_fn)dlsym(RTLD_DEFAULT,"prctl");
    rename_fn rn=(rename_fn)dlsym(RTLD_DEFAULT,"renameat2");
    CHECK(p&&rn);
    normal(p);death(p);noreplace(rn,argv[1]);
    puts("GUARD_LIBC_PRIMITIVES_ONLY");return 0;
}
