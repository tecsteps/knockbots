"""merge.py OLD.glb NEW.glb OUT.glb: OLD with the animations of NEW instead of those of the same name."""
import json,struct,sys
def rd(p):
    d=open(p,'rb').read(); n=struct.unpack('<I',d[12:16])[0]; return json.loads(d[20:20+n]),d[28+n:]
old,new,out=sys.argv[1:4]; (A,a),(B,b)=rd(old),rd(new); names=[x['name'] for x in A['nodes']]; mine={x['name'] for x in B['animations']}
print(len(A['animations']),'old',len(mine),'new', [k for k in A if k not in('nodes','animations','accessors','bufferViews','buffers')])
buf=b''; ac=[]; bv=[]; memo={}
def take(J,blob,i,k):
    global buf
    if (k,i) in memo: return memo[k,i]
    c=dict(J['accessors'][i]); v=dict(J['bufferViews'][c['bufferView']]); o=v.get('byteOffset',0); raw=blob[o:o+v['byteLength']]; v['byteOffset']=len(buf); v['buffer']=0; buf+=raw+b'\0'*(-len(raw)%4); bv.append(v); c['bufferView']=len(bv)-1; ac.append(c); memo[k,i]=len(ac)-1; return memo[k,i]
def move(an,J,blob,k):
    an=dict(an); an['samplers']=[dict(s,input=take(J,blob,s['input'],k),output=take(J,blob,s['output'],k)) for s in an['samplers']]
    if k: an['channels']=[dict(c,target=dict(c['target'],node=names.index(B['nodes'][c['target']['node']]['name']))) for c in an['channels']]
    return an
nb={x['name']:x for x in B['animations']}; an=[move(nb.pop(x['name']),B,b,1) if x['name'] in mine else move(x,A,a,0) for x in A['animations']]+[move(x,B,b,1) for x in list(nb.values())]
extra=[k for k in ('meshes','skins','images') if A.get(k)]; assert not extra,extra
A.update(animations=an,accessors=ac,bufferViews=bv,buffers=[dict(byteLength=len(buf))]); js=json.dumps(A,separators=(',',':')).encode(); js+=b' '*(-len(js)%4)
open(out,'wb').write(struct.pack('<4sII',b'glTF',2,28+len(js)+len(buf))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf); print(len(buf)+len(js),'bytes')
