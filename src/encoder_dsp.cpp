#include <cstdio>
#include <cstdint>
#include <vector>
#include <cmath>
#include <algorithm>
#include <limits>
const int co[8][2]={{0,0},{1920,0},{3680,-1664},{3136,-1760},{3904,-1920},{2048,0},{3072,-1024},{1024,0}};
int clip(int x){return std::max(-32768,std::min(32767,x));}
int main(int argc,char**argv){if(argc!=3)return 1;FILE *f=fopen(argv[1],"rb"),*out=fopen(argv[2],"wb");if(!f||!out)return 2;std::vector<int16_t>x;int16_t v;while(fread(&v,2,1,f)==1)x.push_back(v);fclose(f);int y1=0,y2=0;
for(size_t o=0;o<x.size();o+=14){int n=std::min<size_t>(14,x.size()-o);long long best=std::numeric_limits<long long>::max();unsigned char result[8]={};int b1=0,b2=0;
for(int p=0;p<8;p++)for(int s=0;s<=12;s++){int h1=y1,h2=y2;long long err=0;unsigned char frame[8]={};frame[0]=(p<<4)|s;int step=1<<s;
for(int i=0;i<n;i++){int64_t pred=(int64_t)co[p][0]*h1+(int64_t)co[p][1]*h2;int q=(int)std::lround((double(x[o+i])*2048-pred)/(step*2048.0));q=std::max(-8,std::min(7,q));int z=clip(int((int64_t(q)*step*2048+pred+1024)>>11));int diff=z-x[o+i];err+=(long long)diff*diff;h2=h1;h1=z;frame[1+i/2]|=(q&15)<<(i%2?0:4);if(err>=best)break;}
if(err<best){best=err;b1=h1;b2=h2;std::copy(frame,frame+8,result);}}
y1=b1;y2=b2;fwrite(result,1,1+(n+1)/2,out);}
fclose(out);return 0;}
