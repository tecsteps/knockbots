// Small shaded rasteriser for shape work without Blender: GGX, three lights, one shadow map, sky card reflections.
// ras IN OUT.ppm : IN = int w,h,ntri; float view[12] (cam pos, right, up, fwd), f (focal in heights), then per tri 9 pos, 9 nrm, 3 col, rough, metal, emit
#include <cstdio>
#include <vector>
#include <cmath>
#include <algorithm>
#include <cstdint>
using namespace std; struct V{float x,y,z;}; V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};} V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};} V operator*(V a,float k){return{a.x*k,a.y*k,a.z*k};} V operator*(V a,V b){return{a.x*b.x,a.y*b.y,a.z*b.z};}
float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};} V norm(V a){return a*(1/sqrt(max(1e-12f,dot(a,a))));}
struct T{V p[3],n[3],c;float r,m,e;};
float ss(float a,float b,float x){x=min(1.f,max(0.f,(x-a)/(b-a)));return x*x*(3-2*x);}
int main(int c,char**v){FILE*f=fopen(v[1],"rb");int h[3];fread(h,4,3,f);int W=h[0]*2,H=h[1]*2,N=h[2];V cam[4];float foc;fread(cam,4,12,f);fread(&foc,4,1,f);vector<T>t(N);fread(t.data(),sizeof(T),N,f);fclose(f);
 V key=norm(cam[1]*.75f+V{0,0,1.05f}-cam[3]*.75f),rl=norm(cam[1]*-1.f+V{0,0,.45f}+cam[3]*.9f),rr=norm(cam[1]*1.f+V{0,0,.35f}+cam[3]*.8f);
 const int S=2048;vector<float>sm(S*S,1e9);V sr=norm(cross(key,V{0,0,1})),su=cross(sr,key);auto sp=[&](V p){return V{(dot(p,sr)/3.2f+.5f)*S,(dot(p-V{0,0,1},su)/3.2f+.5f)*S,-dot(p,key)};};
 auto tri=[&](V a,V b,V q,int w,int hh,auto fn){float A=(b.x-a.x)*(q.y-a.y)-(b.y-a.y)*(q.x-a.x);if(fabs(A)<1e-9)return;int x0=max(0,(int)floor(min({a.x,b.x,q.x}))),x1=min(w-1,(int)ceil(max({a.x,b.x,q.x}))),y0=max(0,(int)floor(min({a.y,b.y,q.y}))),y1=min(hh-1,(int)ceil(max({a.y,b.y,q.y})));
  for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){float px=x+.5f,py=y+.5f;float u=((b.x-px)*(q.y-py)-(b.y-py)*(q.x-px))/A,vv=((q.x-px)*(a.y-py)-(q.y-py)*(a.x-px))/A,ww=1-u-vv;if(u<-1e-5||vv<-1e-5||ww<-1e-5)continue;fn(x,y,u,vv,ww);}};
 for(auto&k:t){V a=sp(k.p[0]),b=sp(k.p[1]),q=sp(k.p[2]);tri(a,b,q,S,S,[&](int x,int y,float u,float vv,float w){float z=a.z*u+b.z*vv+q.z*w;float&d=sm[y*S+x];d=min(d,z);});}
 vector<float>zb(W*(size_t)H,1e9);vector<V>im(W*(size_t)H);for(int y=0;y<H;y++)for(int x=0;x<W;x++){float g=.030f+.05f*ss(.0f,1.f,float(y)/H);im[y*(size_t)W+x]={g,g*1.02f,g*1.08f};}
 auto sky=[&](V d,float r){float up=d.z;float s=.035f+.10f*ss(-.2f,1,up);float b=.12f+.6f*r;float q=dot(d,norm(cam[1]*1.4f+V{0,0,.4f}-cam[3]*.3f));s+=.9f*ss(.93f-b*.55f,.97f,q)*(1-.5f*r);q=dot(d,norm(cam[1]*-1.2f+V{0,0,.5f}-cam[3]*.1f));s+=.45f*ss(.95f-b*.5f,.985f,q)*(1-.5f*r);s+=.35f*ss(.75f-b*.4f,1.f,up);return s;};
 for(auto&k:t){V s[3];bool ok=true;for(int i=0;i<3;i++){V d=k.p[i]-cam[0];float z=dot(d,cam[3]);if(z<.05f){ok=false;break;}s[i]={W*.5f+dot(d,cam[1])/z*foc*H,H*.5f-dot(d,cam[2])/z*foc*H,1/z};}if(!ok)continue;
  tri(s[0],s[1],s[2],W,H,[&](int x,int y,float u,float vv,float w){float iz=s[0].z*u+s[1].z*vv+s[2].z*w,z=1/iz;size_t i=y*(size_t)W+x;if(z>=zb[i])return;zb[i]=z;u*=s[0].z*z;vv*=s[1].z*z;w*=s[2].z*z;V p=k.p[0]*u+k.p[1]*vv+k.p[2]*w,n=norm(k.n[0]*u+k.n[1]*vv+k.n[2]*w),e=norm(cam[0]-p);V col=k.c;float r=k.r,m=k.m;V g=cross(k.p[1]-k.p[0],k.p[2]-k.p[0]);if(dot(g,e)<0){n=n*-1.f;col={.045f,.043f,.04f};r=.75f;m=0;}if(k.e>0){im[i]=k.c*k.e;return;}
   V q=sp(p+n*.004f);float sh=0;for(int a=-1;a<=1;a++)for(int b=-1;b<=1;b++){int X=q.x+a*1.5f,Y=q.y+b*1.5f;sh+=(X<0||Y<0||X>=S||Y>=S||sm[Y*S+X]>q.z-.006f);}sh/=9;V o{0,0,0};V F0=col*m+V{.04f,.04f,.04f}*(1-m);V df=col*(1-m);auto L=[&](V l,V lc,float s){float nl=dot(n,l);if(nl<=0)return;V hh=norm(l+e);float a=max(.09f,r*r);a*=a;float nh=max(0.f,dot(n,hh)),nv=max(.05f,dot(n,e)),d=nh*nh*(a-1)+1,D=a/(3.1416f*d*d),kk=(r+1)*(r+1)/8,G=1/((nl*(1-kk)+kk)*(nv*(1-kk)+kk)*4),fr=pow(1-max(0.f,dot(hh,e)),5);V F=F0+(V{1,1,1}-F0)*fr;o=o+(df*(1/3.1416f)+F*min(30.f,D*G))*lc*(nl*s);};
   L(key,{4.2f,4.0f,3.8f},sh);L(rl,{2.4f,2.8f,3.4f},1);L(rr,{2.2f,2.0f,1.7f},1);L(norm(cam[3]*-1.f+V{0,0,.2f}),{.7f,.72f,.75f},1);
   float nv=max(0.f,dot(n,e));V R=n*(2*dot(n,e))-e;float fr=pow(1-nv,5)*(1-r);V F=F0+(V{1,1,1}-F0)*fr;float am=.10f+.12f*ss(-1,1,n.z);o=o+df*am+F*sky(R,r);im[i]=o;});}
 FILE*g=fopen(v[2],"wb");fprintf(g,"P6 %d %d 255\n",W/2,H/2);for(int y=0;y<H/2;y++)for(int x=0;x<W/2;x++){V a{0,0,0};for(int j=0;j<4;j++){V q=im[(y*2+j/2)*(size_t)W+x*2+j%2];auto tm=[](float k){k*=1.15f;return k*(2.51f*k+.03f)/(k*(2.43f*k+.59f)+.14f);};a=a+V{tm(q.x),tm(q.y),tm(q.z)}*.25f;}uint8_t o[3];float*k=&a.x;for(int j=0;j<3;j++)o[j]=255*pow(min(1.f,max(0.f,k[j])),1/2.2f);fwrite(o,1,3,g);}fclose(g);}
