#include <stdint.h>
#include <stddef.h>
#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif
EXPORT int decode(const uint8_t *a, size_t n, int16_t *out) {
 static const int co[5][2]={{0,0},{60,0},{115,-52},{98,-55},{122,-60}};
 double x1=0,x2=0;size_t q=0;
 if(n<16||n%16)return -1;
 for(size_t p=0;p<n;p+=16){int f=a[p]>>4,s=a[p]&15;if(f>4||s>12)return -2;
  for(int j=0;j<28;j++){int v=(a[p+2+j/2]>>((j&1)*4))&15;if(v>=8)v-=16;double x=((v*4096) >> s)+(x1*co[f][0]+x2*co[f][1])/64.0;int z=(int)(x+0.5);if(z>32767)z=32767;if(z< -32768)z=-32768;out[q++]=(int16_t)z;x2=x1;x1=x;}}
 return 0;
}
