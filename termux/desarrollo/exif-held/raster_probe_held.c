#include <stdint.h>
#include <stddef.h>
#include <unistd.h>
#include <sys/resource.h>
#include <errno.h>
#define N (1024u*1024u)
static unsigned char in[N], out[N];
static int cap(int r, rlim_t n){struct rlimit v={n,n};return setrlimit(r,&v);}
static int io(int fd,unsigned char *p,size_t n,int wr){while(n){ssize_t a=wr?write(fd,p,n):read(fd,p,n);if(a<0&&errno==EINTR)continue;if(a<=0)return -1;p+=a;n-=(size_t)a;}return 0;}
static uint32_t get(const unsigned char *p){return ((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|((uint32_t)p[2]<<8)|p[3];}
static void put(unsigned char *p,uint32_t v){p[0]=v>>24;p[1]=v>>16;p[2]=v>>8;p[3]=v;}
int main(void){
  if(cap(RLIMIT_CORE,0)||cap(RLIMIT_CPU,2)||cap(RLIMIT_AS,256u*1024u*1024u))return 10;
  unsigned char h[9], extra; if(io(0,h,9,0))return 11;
  uint32_t w=get(h), t=get(h+4), o=h[8];
  if(!w||!t||w>N||t>N||w>N/t||o<1||o>8)return 12;
  uint32_t n=w*t, dw=o>=5?t:w, dh=o>=5?w:t;
  if(io(0,in,n,0))return 13;
  ssize_t a; do{a=read(0,&extra,1);}while(a<0&&errno==EINTR);if(a!=0)return 14;
  for(uint32_t y=0;y<t;y++)for(uint32_t x=0;x<w;x++){
    uint32_t u=x,v=y;
    switch(o){case 2:u=w-1-x;break;case 3:u=w-1-x;v=t-1-y;break;case 4:v=t-1-y;break;case 5:u=y;v=x;break;case 6:u=t-1-y;v=x;break;case 7:u=t-1-y;v=w-1-x;break;case 8:u=y;v=w-1-x;break;}
    out[v*dw+u]=in[y*w+x];
  }
  put(h,dw);put(h+4,dh);return io(1,h,8,1)||io(1,out,n,1)?15:0;
}
