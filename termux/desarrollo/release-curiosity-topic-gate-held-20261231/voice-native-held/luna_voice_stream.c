/* SPDX-License-Identifier: GPL-3.0-or-later; QA source only, no binary distribution. */
/* HELD: device-local eSpeak-NG female3 -> Ogg Opus; no network or private input before kernel fence. */
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <espeak-ng/speak_lib.h>
#include <opus/opusenc.h>
#include <opus/opus.h>
#include <dirent.h>
#include <stdio.h>
#include <errno.h>
#include <fcntl.h>
#include <linux/audit.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <stddef.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/prctl.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <sys/syscall.h>
#include <time.h>
#include <unistd.h>
#define INPUT_LIMIT 2800u
#define OUTPUT_LIMIT (2u*1024u*1024u)
#define ALLOW BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ALLOW)
#define DENY BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_ERRNO|EPERM)
#define NR(n) BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,(n),0,1),ALLOW
#define ARG(i) BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,args[i]))
#if defined(__x86_64__)
#define EXPECT_ARCH AUDIT_ARCH_X86_64
#elif defined(__aarch64__)
#define EXPECT_ARCH AUDIT_ARCH_AARCH64
#else
#error unsupported architecture
#endif
static int64_t millis(void) {
 struct timespec ts;if(clock_gettime(CLOCK_MONOTONIC,&ts))return INT64_MAX;
 return (int64_t)ts.tv_sec*1000+ts.tv_nsec/1000000;
}
static int full_write(int fd,const char *p,size_t n) {
 while(n){ssize_t k=write(fd,p,n);if(k<0&&errno==EINTR)continue;if(k<=0)return -1;p+=k;n-=(size_t)k;}return 0;
}
static void fail(const char *msg) {
 (void)full_write(2,msg,strlen(msg));_exit(72);
}
static void close_unneeded(void) {
#if defined(__NR_close_range)
 if(syscall(__NR_close_range,3,~0u,0)==0)return;
#else
 /* Linux asm-generic and x86_64 close_range use nr436. */
 if(syscall(436,3,~0u,0)==0)return;
#endif
 struct rlimit rl;
 if(getrlimit(RLIMIT_NOFILE,&rl)||rl.rlim_cur>65536)fail("VOICE_FD_SCOPE_HELD\n");
 for(int n=3;n<(int)rl.rlim_cur;n++)close(n);
}
static int sandbox(void) {
 struct sock_filter f[]={
  BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,arch)),
  BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,EXPECT_ARCH,1,0),
  BPF_STMT(BPF_RET|BPF_K,SECCOMP_RET_KILL_PROCESS),
  BPF_STMT(BPF_LD|BPF_W|BPF_ABS,offsetof(struct seccomp_data,nr)),
  /* Only stdout/stderr writes. All other descriptors already closed. */
  BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,__NR_write,0,5),ARG(0),
  BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,1,1,0),BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,2,0,1),ALLOW,DENY,
  /* Only anonymous non-executable mappings. No file-backed maps or JIT. */
  BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,__NR_mmap,0,6),ARG(2),
  BPF_JUMP(BPF_JMP|BPF_JSET|BPF_K,PROT_EXEC,3,0),ARG(3),
  BPF_JUMP(BPF_JMP|BPF_JSET|BPF_K,MAP_ANONYMOUS,0,1),ALLOW,DENY,
  BPF_JUMP(BPF_JMP|BPF_JEQ|BPF_K,__NR_mprotect,0,4),ARG(2),
  BPF_JUMP(BPF_JMP|BPF_JSET|BPF_K,PROT_EXEC,1,0),ALLOW,DENY,
  NR(__NR_exit),NR(__NR_exit_group),NR(__NR_rt_sigreturn),
  NR(__NR_brk),NR(__NR_munmap),NR(__NR_madvise),NR(__NR_mremap),
  NR(__NR_futex),NR(__NR_clock_gettime),NR(__NR_gettimeofday),
  NR(__NR_getrandom),NR(__NR_getpid),NR(__NR_gettid),NR(__NR_getrusage),
  NR(__NR_sched_yield),NR(__NR_nanosleep),NR(__NR_clock_nanosleep),
  NR(__NR_rt_sigprocmask),NR(__NR_rt_sigaction),NR(__NR_sigaltstack),
  NR(__NR_close),
  DENY
 };
 struct sock_fprog p={(unsigned short)(sizeof f/sizeof f[0]),f};
 if(prctl(PR_SET_NO_NEW_PRIVS,1,0,0,0))return -1;
 if(prctl(PR_SET_SECCOMP,SECCOMP_MODE_FILTER,&p))return -1;
 return 0;
}
static int probes(void) {
 errno=0;long fd=syscall(__NR_openat,AT_FDCWD,"/proc/self/status",O_RDONLY,0);
 if(fd>=0){close((int)fd);return -1;}if(errno!=EPERM)return -1;
 errno=0;fd=syscall(__NR_socket,AF_INET,SOCK_STREAM,0);
 if(fd>=0){close((int)fd);return -1;}if(errno!=EPERM)return -1;
 errno=0;char *const a[]={"nonexistent",NULL};char *const e[]={NULL};
 if(syscall(__NR_execve,"/luna-js-nonexistent-lab-probe",a,e)!=-1||errno!=EPERM)return -1;
 errno=0;void *mem=mmap(NULL,4096,PROT_READ|PROT_EXEC,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 if(mem!=MAP_FAILED){munmap(mem,4096);return -1;}if(errno!=EPERM)return -1;
 return 0;
}

static OggOpusEnc *enc=NULL;
static int sample_rate=0,broken=0,nonzero=0;
static uint64_t frames=0,written=0;
static int writer(void *opaque,const unsigned char *ptr,opus_int32 n) {
 (void)opaque;
 if(n<=0||written+(uint64_t)n>OUTPUT_LIMIT||full_write(1,(const char*)ptr,(size_t)n)){broken=1;return 1;}
 written+=(uint64_t)n;return 0;
}
static int closer(void *opaque){(void)opaque;return 0;}
static int synthesis(short *pcm,int n,espeak_EVENT *events){
 (void)events;
 if(!pcm)return 0;
 if(n<0||frames+(uint64_t)n>(uint64_t)sample_rate*90||!enc){broken=1;return 1;}
 for(int i=0;i<n;i++)if(pcm[i])nonzero=1;
 frames+=(uint64_t)n;
 if(n&&ope_encoder_write(enc,(const opus_int16*)pcm,n)!=OPE_OK){broken=1;return 1;}
 return 0;
}
static int one_thread(void){
 DIR*d=opendir("/proc/self/task");if(!d)return 0;
 unsigned count=0;struct dirent *e;
 while((e=readdir(d)))if(e->d_name[0]>='0'&&e->d_name[0]<='9')count++;
 closedir(d);return count==1;
}
int main(int argc,char **argv){
 if(argc!=3)fail("VOICE_ARGUMENT_HELD\n");
 const char *lang=argv[1],*data=argv[2];
 if(strcmp(lang,"es")&&strcmp(lang,"en")&&strcmp(lang,"it")&&strcmp(lang,"sq")&&strcmp(lang,"ro"))fail("VOICE_LANG_HELD\n");
 if(data[0]!='/'||strnlen(data,4096)>=4096)fail("VOICE_DATA_HELD\n");
 char text[INPUT_LIMIT+2];size_t len=0;
 while(len<=INPUT_LIMIT){
  ssize_t n=read(0,text+len,INPUT_LIMIT+1-len);
  if(n<0&&errno==EINTR)continue;if(n<0)fail("VOICE_INPUT_HELD\n");if(n==0)break;len+=(size_t)n;
 }
 if(!len||len>INPUT_LIMIT||memchr(text,0,len))fail("VOICE_INPUT_BOUND_HELD\n");
 text[len]=0;close(0);close_unneeded();if(clearenv())fail("VOICE_ENV_HELD\n");
 struct rlimit rl={0,0},cpu={5,6},heap={128u*1024u*1024u,128u*1024u*1024u};if(setrlimit(RLIMIT_CORE,&rl)||setrlimit(RLIMIT_CPU,&cpu)||setrlimit(RLIMIT_DATA,&heap))fail("VOICE_RESOURCE_HELD\n");
 // Only fixed, reviewed language and data path before untrusted text processing.
 char voice[16];if(snprintf(voice,sizeof voice,"%s+f3",lang)<0)fail("VOICE_LANG_HELD\n");
 sample_rate=espeak_Initialize(AUDIO_OUTPUT_SYNCHRONOUS,0,data,espeakINITIALIZE_DONT_EXIT);
 if(sample_rate<8000||sample_rate>48000)fail("VOICE_INIT_HELD\n");
 if(espeak_SetVoiceByName(voice)!=EE_OK||espeak_SetParameter(espeakRATE,155,0)!=EE_OK||espeak_SetParameter(espeakVOLUME,100,0)!=EE_OK)fail("VOICE_VARIANT_HELD\n");
 espeak_VOICE *selected=espeak_GetCurrentVoice();
 if(!selected||!selected->identifier||selected->gender!=2)fail("VOICE_SELECTED_GENDER_HELD\n");
 size_t voiceidlen=strnlen(selected->identifier,80);
 if(voiceidlen<3||voiceidlen>=80||strcmp(selected->identifier+voiceidlen-3,"+f3"))fail("VOICE_SELECTED_VARIANT_HELD\n");
 espeak_SetSynthCallback(synthesis);
 int err=0;OpusEncCallbacks cb={writer,closer};OggOpusComments *comments=ope_comments_create();
 if(!comments)fail("VOICE_OPUS_HELD\n");
 enc=ope_encoder_create_callbacks(&cb,NULL,comments,sample_rate,1,0,&err);
 if(!enc||err!=OPE_OK||ope_encoder_ctl(enc,OPUS_SET_BITRATE(32000))!=OPE_OK||ope_encoder_ctl(enc,OPE_SET_COMMENT_PADDING(0))!=OPE_OK||ope_encoder_ctl(enc,OPE_SET_SERIALNO(0x4c554e41))!=OPE_OK)fail("VOICE_OPUS_HELD\n");
 // No surviving thread outside the process-local seccomp filter.
 if(!one_thread())fail("VOICE_THREAD_HELD\n");
 if(sandbox()||probes())fail("VOICE_SANDBOX_HELD\n");
 full_write(2,"LUNA_VOICE_KERNEL_SCOPE_PASS\n",sizeof "LUNA_VOICE_KERNEL_SCOPE_PASS\n"-1);
 if(espeak_Synth(text,len+1,0,POS_CHARACTER,0,espeakCHARS_UTF8|espeakENDPAUSE,NULL,NULL)!=EE_OK||espeak_Synchronize()!=EE_OK||broken||!nonzero||frames<(uint64_t)sample_rate/10||frames>(uint64_t)sample_rate*90)fail("VOICE_SYNTH_HELD\n");
 if(ope_encoder_drain(enc)!=OPE_OK||broken||written<64||written>OUTPUT_LIMIT)fail("VOICE_DRAIN_HELD\n");
 struct rusage usage;if(getrusage(RUSAGE_SELF,&usage)||usage.ru_maxrss<=0||usage.ru_maxrss>128*1024)fail("VOICE_RSS_HELD\n");
 char receipt[180];int n=snprintf(receipt,sizeof receipt,"LUNA_VOICE_SYNTH_PASS %s female3 %d %llu %llu %ld\n",lang,sample_rate,(unsigned long long)frames,(unsigned long long)written,usage.ru_maxrss);
 if(n<0||(size_t)n>=sizeof receipt||full_write(2,receipt,(size_t)n))fail("VOICE_RECEIPT_HELD\n");
 _exit(0);
}
