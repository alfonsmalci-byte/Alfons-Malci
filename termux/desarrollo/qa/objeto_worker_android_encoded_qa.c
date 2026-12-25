/* Luna QA: bounded local SSD-MobileNet worker. stdin is RGB pixels, stdout
 * contains only candidate COCO class IDs and scores. No user-facing claim.
 * Parent verifies model and executable integrity, scopes input to a received
 * attachment, enforces resource/time limits, decodes/resizes in isolation.
 * Not a phone-certified component; no provider/network or package install.
 */
#include "onnxruntime_c_api.h"
#include <errno.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#define EDGE 640
#define MAX_BOXES 1000
#define THRESHOLD 0.85f
static const OrtApi *api;
static int ok(OrtStatus *s) {
    if (!s) return 1;
    /* Error may include file path: do not print it. */
    api->ReleaseStatus(s);
    return 0;
}
static int dimension(const char *s, long *x) {
    char *end=NULL;
    errno=0;
    *x=strtol(s,&end,10);
    return errno==0 && end && *end=='\0' && *x>=1 && *x<=EDGE;
}
static int tensor(const OrtValue *v, size_t rank, int64_t *sizes, size_t *n, float **data) {
    OrtTensorTypeAndShapeInfo *shape=NULL;
    ONNXTensorElementDataType type;
    size_t r;
    int good=0;
    if (!ok(api->GetTensorTypeAndShape(v,&shape))) return 0;
    if (ok(api->GetTensorElementType(shape,&type)) && type==ONNX_TENSOR_ELEMENT_DATA_TYPE_FLOAT &&
        ok(api->GetDimensionsCount(shape,&r)) && r==rank &&
        ok(api->GetDimensions(shape,sizes,rank)) && ok(api->GetTensorShapeElementCount(shape,n)) &&
        *n<=MAX_BOXES*4 && ok(api->GetTensorMutableData((OrtValue *)v,(void **)data))) good=1;
    api->ReleaseTensorTypeAndShapeInfo(shape);
    return good;
}
/* Standard sparse COCO IDs, invalid/unused IDs rejected. */
static int known_class(int x) {
    return x>=1 && x<=90 && x!=12 && x!=26 && x!=29 && x!=30 &&
           x!=45 && x!=66 && x!=68 && x!=69 && x!=71 && x!=83;
}
/* Native decoding in the same constrained inference process. The encoded input
 * is bounded before parsing, pixel count before allocation, and only JPG/PNG/
 * WebP (single frame) are accepted. No image path or metadata is emitted. */
#include <android/imagedecoder.h>
#include <android/bitmap.h>
#include <android/data_space.h>
#define MAX_ENCODED (8u*1024u*1024u)
#define MAX_PIXELS 12000000u
static uint8_t *encoded_rgb(long *w,long *h) {
    uint8_t *encoded=malloc(MAX_ENCODED+1u), *rgba=NULL,*rgb=NULL;
    AImageDecoder *dec=NULL;
    if(!encoded) goto done;
    size_t n=fread(encoded,1,MAX_ENCODED+1u,stdin);
    if(!n||n>MAX_ENCODED||ferror(stdin)||!feof(stdin)) goto done;
    if(AImageDecoder_createFromBuffer(encoded,n,&dec)!=ANDROID_IMAGE_DECODER_SUCCESS) goto done;
    const AImageDecoderHeaderInfo *i=AImageDecoder_getHeaderInfo(dec);
    if(!i) goto done;
    const char *mime=AImageDecoderHeaderInfo_getMimeType(i);
    if(!mime||(strcmp(mime,"image/jpeg")&&strcmp(mime,"image/png")&&strcmp(mime,"image/webp"))) goto done;
    int32_t x=AImageDecoderHeaderInfo_getWidth(i),y=AImageDecoderHeaderInfo_getHeight(i);
    if(x<=0||y<=0||(uint64_t)x*(uint64_t)y>MAX_PIXELS||AImageDecoder_isAnimated(dec)) goto done;
    if(x>EDGE||y>EDGE) {
        int32_t longest=x>y?x:y;
        x=(int32_t)((int64_t)x*EDGE/longest);
        y=(int32_t)((int64_t)y*EDGE/longest);
        if(x<1)x=1;
        if(y<1)y=1;
        if(AImageDecoder_setTargetSize(dec,x,y)!=ANDROID_IMAGE_DECODER_SUCCESS)goto done;
    }
    if(AImageDecoder_setAndroidBitmapFormat(dec,ANDROID_BITMAP_FORMAT_RGBA_8888)!=ANDROID_IMAGE_DECODER_SUCCESS||
       AImageDecoder_setDataSpace(dec,ADATASPACE_SRGB)!=ANDROID_IMAGE_DECODER_SUCCESS)goto done;
    size_t stride=AImageDecoder_getMinimumStride(dec),pixels=(size_t)x*(size_t)y;
    if(stride!=(size_t)x*4u)goto done;
    rgba=malloc(pixels*4u);
    if(!rgba||AImageDecoder_decodeImage(dec,rgba,stride,pixels*4u)!=ANDROID_IMAGE_DECODER_SUCCESS)goto done;
    rgb=malloc(pixels*3u);
    if(!rgb)goto done;
    for(size_t p=0;p<pixels;p++) {
        rgb[p*3u]=rgba[p*4u];
        rgb[p*3u+1u]=rgba[p*4u+1u];
        rgb[p*3u+2u]=rgba[p*4u+2u];
    }
    *w=x;*h=y;
done:
    if(dec) AImageDecoder_delete(dec);
    free(rgba);free(encoded);
    return rgb;
}
int main(int argc,char **argv) {
    OrtEnv *env=NULL; OrtSessionOptions *opts=NULL; OrtSession *session=NULL;
    OrtMemoryInfo *mem=NULL; OrtValue *in=NULL, *out[4]={NULL,NULL,NULL,NULL};
    uint8_t *rgb=NULL; long w,h; int ret=1;
    if (argc==3 && !strcmp(argv[2],"--encoded")) {
        rgb=encoded_rgb(&w,&h);
        if(!rgb)goto done;
    } else {
        if (argc!=4 || !dimension(argv[2],&w) || !dimension(argv[3],&h)) {
            fputs("INVALID_INPUT\n",stderr); return 2;
        }
        size_t raw_bytes=(size_t)w*(size_t)h*3u;
        rgb=malloc(raw_bytes);
        if (!rgb||fread(rgb,1,raw_bytes,stdin)!=raw_bytes||fgetc(stdin)!=EOF||ferror(stdin)) goto done;
    }
    const size_t bytes=(size_t)w*(size_t)h*3u;
    api=OrtGetApiBase()->GetApi(ORT_API_VERSION);
    if(!api) goto done;
    if (!ok(api->CreateEnv(ORT_LOGGING_LEVEL_ERROR,"luna_object_qa",&env)) ||
        !ok(api->CreateSessionOptions(&opts)) ||
        !ok(api->SetSessionExecutionMode(opts,ORT_SEQUENTIAL)) ||
        !ok(api->SetIntraOpNumThreads(opts,2)) ||
        !ok(api->SetInterOpNumThreads(opts,1)) ||
        !ok(api->CreateSession(env,argv[1],opts,&session)) ||
        !ok(api->CreateCpuMemoryInfo(OrtArenaAllocator,OrtMemTypeDefault,&mem))) goto done;
    int64_t dims[4]={1,h,w,3};
    if (!ok(api->CreateTensorWithDataAsOrtValue(mem,rgb,bytes,dims,4,ONNX_TENSOR_ELEMENT_DATA_TYPE_UINT8,&in))) goto done;
    const char *names[]={"inputs"};
    const char *output_names[]={"detection_boxes","detection_classes","detection_scores","num_detections"};
    const OrtValue *inputs[]={in};
    if (!ok(api->Run(session,NULL,names,inputs,1,output_names,4,out))) goto done;
    int64_t bd[3],cd[2],sd[2],nd[1];size_t nb,nc,ns,nn;
    float *boxes=NULL,*classes=NULL,*scores=NULL,*num=NULL;
    if (!tensor(out[0],3,bd,&nb,&boxes)||!tensor(out[1],2,cd,&nc,&classes)||
        !tensor(out[2],2,sd,&ns,&scores)||!tensor(out[3],1,nd,&nn,&num)||
        bd[0]!=1||bd[2]!=4||cd[0]!=1||sd[0]!=1||nd[0]!=1||nn!=1||
        bd[1]<0||bd[1]>MAX_BOXES||bd[1]!=cd[1]||bd[1]!=sd[1]||
        nc!=ns||nb!=4*nc||!isfinite(num[0])||num[0]<0||num[0]>(float)nc||
        floorf(num[0])!=num[0]) goto done;
    float best[91]={0};int n=(int)num[0];
    for(int i=0;i<n;++i){
        float c=classes[i],s=scores[i]; const float *b=boxes+4*i;
        if(!isfinite(c)||!isfinite(s)||s<0||s>1||c<1||c>90||floorf(c)!=c) goto done;
        int id=(int)c;
        if(!known_class(id)||!isfinite(b[0])||!isfinite(b[1])||
            !isfinite(b[2])||!isfinite(b[3])||b[0]<0||b[1]<0||
            b[2]>1||b[3]>1||b[2]<b[0]||b[3]<b[1]) continue;
        if(s>=THRESHOLD&&s>best[id]) best[id]=s;
    }
    /* No partial output if invalid tensor. Aggregate only one possible class. */
    fputs("{\"possible_objects\":[",stdout);
    int sep=0;
    for(int id=1;id<=90;++id) if(best[id]>=THRESHOLD){
        if(sep)fputc(',',stdout);
        printf("{\"class_id\":%d,\"score\":%.6f}",id,(double)best[id]);
        sep=1;
    }
    fputs("]}\n",stdout);
    if(ferror(stdout))goto done;
    ret=0;
done:
    if(api){
        for(int i=0;i<4;i++)if(out[i])api->ReleaseValue(out[i]);
        if(in)api->ReleaseValue(in);
        if(mem)api->ReleaseMemoryInfo(mem);
        if(session)api->ReleaseSession(session);
        if(opts)api->ReleaseSessionOptions(opts);
        if(env)api->ReleaseEnv(env);
    }
    free(rgb);
    if(ret)fputs("LOCAL_DETECTOR_UNAVAILABLE\n",stderr);
    return ret;
}
