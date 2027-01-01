/* HELD: bounded ECMAScript inline document extraction, not a browser.
 * No quickjs-libc, host modules, file/network API, or owner data.
 * Build against exact QuickJS-NG 0.19.0 MIT core or signed Termux libqjs.
 */
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include "quickjs.h"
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
#define INPUT_LIMIT (256u*1024u)
#define OUTPUT_LIMIT (64u*1024u)
#define SCRIPT_LIMIT (64u*1024u)
#define MEMORY_LIMIT (16u*1024u*1024u)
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
static int interrupt_cb(JSContext *ctx,void *opaque) {
 (void)ctx;return millis()>=*(int64_t*)opaque;
}
static void promise_rejection(JSContext *ctx,JSValueConst promise,JSValueConst reason,bool handled,void *opaque) {
 (void)ctx;(void)promise;(void)reason;if(!handled)*(int*)opaque=1;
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
 if(getrlimit(RLIMIT_NOFILE,&rl)||rl.rlim_cur>65536)fail("JS_FD_SCOPE_HELD\n");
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
  NR(__NR_getrandom),NR(__NR_getpid),NR(__NR_gettid),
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
/* Trusted data-only DOM subset. Holds private cells in a closure; scripts
 * may alter displayed strings, not access host or create external requests.
 * The original DOM/text extractor is deliberately not a full browser. */
static const char INIT[]=
 "(function(initial){'use strict';"
 "const cells=Object.create(null),nodes=Object.create(null),clicks=Object.create(null),handlers=Object.create(null);"
 "const keys=Object.keys,stringify=JSON.stringify,define=Object.defineProperty,freeze=Object.freeze,create=Object.create,apply=Reflect.apply,trim=Function.prototype.call.bind(String.prototype.trim),get=Reflect.get,set=Reflect.set;"
 "function subset(target){return new Proxy(freeze(target),{get:(x,k)=>{if(!(k in x))throw new TypeError('DOM subset');return get(x,k)},set:(x,k,v)=>{if(!(k in x)||!set(x,k,v))throw new TypeError('DOM subset');return true;},defineProperty:()=>{throw new TypeError('DOM subset');},deleteProperty:()=>{throw new TypeError('DOM subset');}});}"
 "const buttonIds=keys(initial.buttons||create(null));let clicked=false;"
 "let title=typeof initial.title==='string'?initial.title.slice(0,4096):'';"
 "function cap(v){if(typeof v!=='string')throw new TypeError('text only');if(v.length>4096)throw new RangeError('text bound');return v;}"
 "function dispatch(id){const target=nodes[id];const event=freeze({type:'click',target,currentTarget:target,preventDefault:()=>{},stopPropagation:()=>{}});"
 "if(handlers[id])apply(handlers[id],target,[event]);"
 "const current=clicks[id];const copy=[];for(let i=0;i<current.length;i++)copy[i]=current[i];for(let i=0;i<copy.length;i++)apply(copy[i],target,[event]);}"
 "for(const id of keys(initial.ids)){if(!(/^[A-Za-z0-9_:-]{1,128}$/).test(id))throw new TypeError('id');cells[id]=cap(initial.ids[id]);clicks[id]=[];handlers[id]=null;"
 "const node=create(null);define(node,'id',{value:id});define(node,'textContent',{get:()=>cells[id],set:v=>{cells[id]=cap(v)}});"
 "define(node,'innerText',{get:()=>cells[id],set:v=>{cells[id]=cap(v)}});"
 "define(node,'onclick',{get:()=>handlers[id],set:v=>{if(v!==null&&typeof v!=='function')throw new TypeError('click handler');handlers[id]=v}});"
 "define(node,'addEventListener',{value:(type,fn,opt)=>{if(type!=='click'||typeof fn!=='function'||(opt!==undefined&&opt!==false)||clicks[id].length>=8)throw new TypeError('event subset');for(let i=0;i<clicks[id].length;i++)if(clicks[id][i]===fn)return;clicks[id][clicks[id].length]=fn;}});"
 "nodes[id]=subset(node);}"
 "for(const id of buttonIds)if(!(id in nodes)||initial.buttons[id]!==true)throw new TypeError('button scope');"
 "const doc=create(null);define(doc,'title',{get:()=>title,set:v=>{title=cap(v)}});"
 "define(doc,'getElementById',{value:id=>typeof id==='string'&&id in nodes?nodes[id]:null});"
 "define(doc,'querySelector',{value:s=>typeof s==='string'&&s[0]==='#'&&s.slice(1) in nodes?nodes[s.slice(1)]:null});"
 "define(globalThis,'document',{value:subset(doc),writable:false,configurable:false});"
 "define(globalThis,'window',{value:globalThis,writable:false,configurable:false});"
 "define(globalThis,'self',{value:globalThis,writable:false,configurable:false});"
 "const control=create(null);"
 "control.click=function(label){if(clicked||typeof label!=='string')throw new TypeError('click scope');let found=null;for(let i=0;i<buttonIds.length;i++){const id=buttonIds[i];if(trim(cells[id])===label){if(found!==null)throw new Error('ambiguous button');found=id;}}if(found===null)throw new Error('button not found');dispatch(found);clicked=true;};"
 "control.extract=function(){const out=create(null);out.title=title;out.ids=cells;out.clicked=clicked;return stringify(out);};return freeze(control);"
 "})";
static void discard_exception(JSContext *ctx) {
 JSValue ex=JS_GetException(ctx);JS_FreeValue(ctx,ex);
}
int main(int argc,char **argv) {
 (void)argv;if(argc!=1)fail("JS_ARGUMENT_HELD\n");
 char *input=malloc(INPUT_LIMIT+1);if(!input)fail("JS_MEMORY_HELD\n");
 size_t len=0;while(len<=INPUT_LIMIT){
  ssize_t n=read(0,input+len,INPUT_LIMIT+1-len);
  if(n<0&&errno==EINTR)continue;if(n<0)fail("JS_INPUT_HELD\n");if(n==0)break;len+=(size_t)n;
 }
 if(!len||len>INPUT_LIMIT)fail("JS_INPUT_BOUND_HELD\n");
 close(0);close_unneeded();if(clearenv())fail("JS_ENV_HELD\n");
 struct rlimit rl={0,0};if(setrlimit(RLIMIT_CORE,&rl))fail("JS_CORE_HELD\n");
 JSRuntime *rt=JS_NewRuntime();if(!rt)fail("JS_RUNTIME_HELD\n");
 JS_SetMemoryLimit(rt,MEMORY_LIMIT);JS_SetMaxStackSize(rt,256*1024);
 int64_t deadline=millis()+1000;int rejected=0;JS_SetInterruptHandler(rt,interrupt_cb,&deadline);JS_SetCanBlock(rt,false);JS_SetHostPromiseRejectionTracker(rt,promise_rejection,&rejected);
 JSContext *ctx=JS_NewContext(rt);if(!ctx)fail("JS_CONTEXT_HELD\n");
 /* No std/os modules registered and no module loader. Kernel allowlist
  * installed before even parsing public JSON. */
 if(sandbox()||probes())fail("JS_SANDBOX_HELD\n");
 (void)full_write(2,"LUNA_INLINE_JS_KERNEL_SCOPE_PASS\n",sizeof "LUNA_INLINE_JS_KERNEL_SCOPE_PASS\n"-1);
 JSValue in=JS_ParseJSON(ctx,input,len,"public-document.json");free(input);
 if(JS_IsException(in))fail("JS_JSON_HELD\n");
 JSValue scripts=JS_GetPropertyStr(ctx,in,"scripts"),length=JS_GetPropertyStr(ctx,scripts,"length");
 JSValue click_input=JS_GetPropertyStr(ctx,in,"click");if(!JS_IsNull(click_input)&&!JS_IsUndefined(click_input)&&!JS_IsString(click_input))fail("JS_CLICK_TYPE_HELD\n");
 int32_t count=0;if(!JS_IsArray(scripts)||JS_ToInt32(ctx,&count,length)<0||count<1||count>16)fail("JS_SCRIPT_COUNT_HELD\n");
 JS_FreeValue(ctx,length);
 JSValue init=JS_Eval(ctx,INIT,sizeof INIT-1,"luna-trusted-dom.js",JS_EVAL_TYPE_GLOBAL);
 if(JS_IsException(init))fail("JS_BOOTSTRAP_HELD\n");
 JSValue controller=JS_Call(ctx,init,JS_UNDEFINED,1,&in);JS_FreeValue(ctx,init);JS_FreeValue(ctx,in);
 if(JS_IsException(controller))fail("JS_DOM_HELD\n");
 JSValue extract=JS_GetPropertyStr(ctx,controller,"extract"),click=JS_GetPropertyStr(ctx,controller,"click");JS_FreeValue(ctx,controller);
 if(!JS_IsFunction(ctx,extract)||!JS_IsFunction(ctx,click))fail("JS_DOM_HELD\n");
 int failed=0,jobs=0;
 for(int i=0;i<count;i++){
  JSValue script=JS_GetPropertyUint32(ctx,scripts,(uint32_t)i);size_t sl=0;
  if(!JS_IsString(script))fail("JS_SCRIPT_TYPE_HELD\n");
  const char *code=JS_ToCStringLen(ctx,&sl,script);
  if(!code||sl>SCRIPT_LIMIT)fail("JS_SCRIPT_BOUND_HELD\n");
  JSValue result=JS_Eval(ctx,code,sl,"public-inline.js",JS_EVAL_TYPE_GLOBAL);
  JS_FreeCString(ctx,code);JS_FreeValue(ctx,script);
  if(JS_IsException(result)){discard_exception(ctx);failed++;}else JS_FreeValue(ctx,result);
  if(millis()>=deadline)fail("JS_TIME_HELD\n");
  while(JS_IsJobPending(rt)){
   JSContext *jobctx=NULL;
   if(++jobs>128||millis()>=deadline)fail("JS_JOBS_HELD\n");
   if(JS_ExecutePendingJob(rt,&jobctx)<0){if(jobctx)discard_exception(jobctx);failed++;break;}
  }
 }
 JS_FreeValue(ctx,scripts);
 /* Any exception means the page was not rendered completely. No invisible
  * fallback nor claim of success on unsupported APIs. */
 if(failed||rejected)fail("JS_UNSUPPORTED_OR_FAILED_HELD\n");
 if(JS_IsString(click_input)){
  JSValue done=JS_Call(ctx,click,JS_UNDEFINED,1,&click_input);
  if(JS_IsException(done))fail("JS_CLICK_HELD\n");
  JS_FreeValue(ctx,done);
  while(JS_IsJobPending(rt)){
   JSContext *jobctx=NULL;
   if(++jobs>128||millis()>=deadline)fail("JS_JOBS_HELD\n");
   if(JS_ExecutePendingJob(rt,&jobctx)<0){if(jobctx)discard_exception(jobctx);fail("JS_CLICK_HELD\n");}
  }
  if(rejected||millis()>=deadline)fail("JS_CLICK_HELD\n");
 }
 JS_FreeValue(ctx,click_input);JS_FreeValue(ctx,click);
 JSValue result=JS_Call(ctx,extract,JS_UNDEFINED,0,NULL);JS_FreeValue(ctx,extract);
 if(JS_IsException(result)||!JS_IsString(result)||millis()>=deadline)fail("JS_RESULT_HELD\n");
 size_t n;const char *out=JS_ToCStringLen(ctx,&n,result);
 if(!out||!n||n>OUTPUT_LIMIT)fail("JS_OUTPUT_BOUND_HELD\n");
 if(full_write(1,out,n)||full_write(1,"\n",1))fail("JS_OUTPUT_HELD\n");
 JS_FreeCString(ctx,out);JS_FreeValue(ctx,result);JS_FreeContext(ctx);JS_FreeRuntime(rt);
 _exit(0);
}
