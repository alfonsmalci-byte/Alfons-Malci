/* QA-only host linker wrap: delay the actual runsv child before its ./run exec. */
#include <unistd.h>
#include <string.h>
#include <fcntl.h>
#include <errno.h>
extern int __real_execve(const char *,char *const[],char *const[]);
int __wrap_execve(const char *file,char *const argv[],char *const envp[]){
 if(!strcmp(file,"./run")){
  int fd=open(".qa-before-exec",O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW,0600);
  if(fd<0)return -1;
  if(write(fd,"1",1)!=1){close(fd);return -1;}close(fd);
  for(int i=0;i<500;i++){
   if(access(".qa-release-exec",F_OK)==0)return __real_execve(file,argv,envp);
   usleep(10000);
  }
  errno=ETIMEDOUT;return -1;
 }
 return __real_execve(file,argv,envp);
}
