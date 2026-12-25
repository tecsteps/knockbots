// hit MESH POSES : rigid bone groups, BVH per bone, triangle overlap per pose
#include <cstdio>
#include <vector>
#include <algorithm>
#include <cmath>
#include <cstring>
#include <thread>
#include <mutex>
#include <atomic>
using namespace std; struct V{float x,y,z;};
V operator-(V a,V b){return{a.x-b.x,a.y-b.y,a.z-b.z};} V operator+(V a,V b){return{a.x+b.x,a.y+b.y,a.z+b.z};} V operator*(V a,float k){return{a.x*k,a.y*k,a.z*k};}
float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;} V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
struct M{float m[12]; V p(V v)const{return{m[0]*v.x+m[1]*v.y+m[2]*v.z+m[3],m[4]*v.x+m[5]*v.y+m[6]*v.z+m[7],m[8]*v.x+m[9]*v.y+m[10]*v.z+m[11]};}};
struct T{V a,b,c;}; struct N{V lo,hi;int l,r,s,n;};
struct B{vector<T> t; vector<N> n; int build(int s,int e){N q; q.lo={9e9,9e9,9e9};q.hi={-9e9,-9e9,-9e9};for(int i=s;i<e;i++)for(V v:{t[i].a,t[i].b,t[i].c}){q.lo={min(q.lo.x,v.x),min(q.lo.y,v.y),min(q.lo.z,v.z)};q.hi={max(q.hi.x,v.x),max(q.hi.y,v.y),max(q.hi.z,v.z)};}
 q.s=s;q.n=e-s;q.l=q.r=-1;int id=n.size();n.push_back(q);if(e-s>6){V d=q.hi-q.lo;int ax=d.x>d.y&&d.x>d.z?0:d.y>d.z?1:2;int m=(s+e)/2;auto k=[&](const T&a){V c=a.a+a.b+a.c;return ax==0?c.x:ax==1?c.y:c.z;};nth_element(t.begin()+s,t.begin()+m,t.begin()+e,[&](const T&a,const T&b){return k(a)<k(b);});int l=build(s,m),r=build(m,e);n[id].l=l;n[id].r=r;}return id;}};
bool segtri(V p,V q,const T&t,V&o){V d=q-p,e1=t.b-t.a,e2=t.c-t.a,h=cross(d,e2);float a=dot(e1,h);if(fabsf(a)<1e-12f)return 0;float f=1/a;V s=p-t.a;float u=f*dot(s,h);if(u<0||u>1)return 0;V k=cross(s,e1);float v=f*dot(d,k);if(v<0||u+v>1)return 0;float w=f*dot(e2,k);if(w<0||w>1)return 0;o=p+d*w;return 1;}
bool tt(const T&a,const T&b,V&o){return segtri(a.a,a.b,b,o)||segtri(a.b,a.c,b,o)||segtri(a.c,a.a,b,o)||segtri(b.a,b.b,a,o)||segtri(b.b,b.c,a,o)||segtri(b.c,b.a,a,o);}
struct Hit{int n=0;V lo{9e9,9e9,9e9},hi{-9e9,-9e9,-9e9},c{0,0,0};};
M inv(const M&a){M r;for(int i=0;i<3;i++)for(int j=0;j<3;j++)r.m[i*4+j]=a.m[j*4+i];V t{a.m[3],a.m[7],a.m[11]};for(int i=0;i<3;i++)r.m[i*4+3]=-(r.m[i*4]*t.x+r.m[i*4+1]*t.y+r.m[i*4+2]*t.z);return r;}
M mul(const M&a,const M&b){M r;for(int i=0;i<3;i++)for(int j=0;j<4;j++)r.m[i*4+j]=a.m[i*4]*b.m[j]+a.m[i*4+1]*b.m[4+j]+a.m[i*4+2]*b.m[8+j]+(j==3?a.m[i*4+3]:0);return r;}
void rec(const B&A,const B&Bb,const M&m,int i,int j,Hit&h,const M&w){const N&x=A.n[i],&y=Bb.n[j]; // box of y in A space
 V c=(y.lo+y.hi)*.5f,e=(y.hi-y.lo)*.5f,k=m.p(c);float E[3];for(int q=0;q<3;q++)E[q]=fabsf(m.m[q*4])*e.x+fabsf(m.m[q*4+1])*e.y+fabsf(m.m[q*4+2])*e.z;
 if(k.x-E[0]>x.hi.x||k.x+E[0]<x.lo.x||k.y-E[1]>x.hi.y||k.y+E[1]<x.lo.y||k.z-E[2]>x.hi.z||k.z+E[2]<x.lo.z)return;
 if(x.l<0&&y.l<0){for(int b=y.s;b<y.s+y.n;b++){T u{m.p(Bb.t[b].a),m.p(Bb.t[b].b),m.p(Bb.t[b].c)};for(int a=x.s;a<x.s+x.n;a++){V o;if(tt(A.t[a],u,o)){V q=w.p(o);h.n++;h.c=h.c+q;h.lo={min(h.lo.x,q.x),min(h.lo.y,q.y),min(h.lo.z,q.z)};h.hi={max(h.hi.x,q.x),max(h.hi.y,q.y),max(h.hi.z,q.z)};}}}return;}
 if(y.l<0||(x.l>=0&&x.n>y.n)){rec(A,Bb,m,x.l,j,h,w);rec(A,Bb,m,x.r,j,h,w);}else{rec(A,Bb,m,i,y.l,h,w);rec(A,Bb,m,i,y.r,h,w);}}
int main(int c,char**v){FILE*f=fopen(v[1],"rb");int nb;fread(&nb,4,1,f);vector<B> b(nb);for(auto&q:b){int n;fread(&n,4,1,f);q.t.resize(n);fread(q.t.data(),36,n,f);if(n)q.build(0,n);}fclose(f);
 f=fopen(v[2],"rb");int np;fread(&np,4,1,f);vector<M> P(np*nb);fread(P.data(),48,P.size(),f);fclose(f);
 vector<string> out(np);atomic<int> k{0};vector<thread> th;for(int t=0;t<6;t++)th.emplace_back([&]{for(int p;(p=k++)<np;)for(int i=0;i<nb;i++)for(int j=i+1;j<nb;j++)if(b[i].t.size()&&b[j].t.size()){const M&A=P[p*nb+i];Hit h;rec(b[i],b[j],mul(inv(A),P[p*nb+j]),0,0,h,A);if(h.n){char s[200];V e=h.hi-h.lo;snprintf(s,200,"%d %d %d %d %.3f %.3f %.3f %.3f\n",p,i,j,h.n,h.c.x/h.n,h.c.y/h.n,h.c.z/h.n,sqrtf(dot(e,e)));out[p]+=s;}}});for(auto&t:th)t.join();for(auto&s:out)fputs(s.c_str(),stdout);}
