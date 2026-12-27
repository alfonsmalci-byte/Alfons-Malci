#include <unistd.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <signal.h>
#include <errno.h>
int main(int argc,char **argv){
 char c; if(argc!=2)return 2;
 if(write(1,"R",1)!=1)return 3;
 if(!strcmp(argv[1],"duplicate")){while(1)pause();}
 if(strcmp(argv[1],"window"))return 4;
 if(read(0,&c,1)!=1||c!='F')return 5;
 pid_t p=fork();if(p<0)return 6;
 if(p==0){if(write(1,"C",1)!=1)_exit(7);if(read(0,&c,1)!=1||c!='E')_exit(8);execl("/usr/bin/sleep","sleep","30",(char*)0);_exit(9);}
 int status;while(waitpid(p,&status,0)<0&&errno==EINTR){}return 0;
}
