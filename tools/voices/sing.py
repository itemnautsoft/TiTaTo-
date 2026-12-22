import numpy as np,soundfile as sf,pyworld as pw,json,subprocess,base64
SR=24000;FP=5.0;rng=np.random.default_rng(7)
def ana(p):
    x,_=sf.read(p);x=x.astype(np.float64);f0,t=pw.harvest(x,SR,f0_floor=55,f0_ceil=600,frame_period=FP);f0=pw.stonemask(x,f0,t,SR)
    sp=pw.cheaptrick(x,f0,t,SR);ap=pw.d4c(x,f0,t,SR,threshold=.3);n=len(f0)
    e=np.array([np.sqrt(np.mean(x[int(i*120):int(i*120)+240]**2)+1e-12) if len(x[int(i*120):int(i*120)+240]) else 0. for i in range(n)]);return x,f0,sp,ap,e
def warp(sp,a):
    k=np.arange(sp.shape[1]);return np.array([np.exp(np.interp(np.minimum(k/a,k[-1]),k,np.log(r+1e-16))) for r in sp])
def parts(f0,sp,e,early=False,ap=None,hum=False):
    pk=e.max();v=(f0>0)&(e>.45*pk);on=int(np.argmax(v));st=int(np.argmax(e>.03*pk));st=max(0,st-2,on-18)
    ls=np.log(sp+1e-12)[:,:340];d=np.r_[0,np.abs(np.diff(ls,axis=0)).mean(1)];w=26;best=None;hi=on+(60 if early else 90)
    if hum:
        r=np.log(sp[:,15:43].sum(1)/sp[:,2:12].sum(1));w=16;c=[(r[a:a+w].mean()-.15*np.log(e[a:a+w].mean()/pk),a) for a in range(on,len(f0)-w) if (f0[a:a+w]>0).all() and e[a:a+w].min()>.08*pk];a=min(c)[1];return a-1,a-1,a,w
    for a in range(on+9,min(hi,len(f0)-w)):
        if (f0[a:a+w]>0).all() and e[a:a+w].min()>.35*pk:
            s=d[a:a+w].mean()+(1.5*ap[a:a+w,20:130].mean() if ap is not None else 0)-.02*np.log(e[a:a+w].mean()/pk)
            if best is None or s<best[0]:best=(s,a)
    return st,on,best[1] if best else on+10,w
def note(A,hz,syl,fw,vr=5.5,vd=.22,cyc=4):
    x,f0,sp,ap,e=A;sp=warp(sp,fw);st,on,a,w=parts(f0,sp,e,syl=='hey',ap,syl=='mm')
    L=cyc/vr;hz=round(hz*L)/L;con=on-st+(6 if syl!='mm' else 1);pre=max(.42,con*.005+.3);nf=int(round((pre+2*L+.1)/.005));Lf=L/.005
    ls=np.log(sp+1e-16);SP=np.zeros((nf,sp.shape[1]));AP=np.zeros_like(SP);F=np.zeros(nf);sus=ls[a:a+w].mean(0);res=ls[a:a+w]-sus
    # normalise each sustain frame's level to the mean
    res=res-res.mean(1,keepdims=True)
    apS=ap[a:a+w];
    for i in range(nf):
        ph=(i%Lf)/Lf;pos=(w-1)*(.5-.5*np.cos(2*np.pi*ph));j=int(pos);r=pos-j;j2=min(w-1,j+1)
        S=sus+(res[j]*(1-r)+res[j2]*r)*(.35 if syl in('doo','mm') else .7);Q=(apS[j]*(1-r)+apS[j2]*r)*.8
        if i<con+18:
            k=min(len(ls)-1,st+i);m=0 if i<con else (i-con)/18;m=m*m*(3-2*m);O=ls[k];S=O*(1-m)+S*m;Q=ap[k]*(1-m)+Q*m
        SP[i]=S;AP[i]=Q
        t=(i-(on-st))*.005;voiced=i>=con-4 or f0[min(len(f0)-1,st+i)]>0
        sc=-(.9 if syl in('doo','bah','la') else .5)*np.exp(-max(0,t)/.035) if t<.3 else 0
        vib=vd*np.clip((t-.12)/.22,0,1)*np.sin(2*np.pi*(i*.005-pre)*vr)
        F[i]=hz*2**((sc+vib)/12) if voiced else 0
    y=pw.synthesize(F,np.ascontiguousarray(np.exp(SP)),np.ascontiguousarray(np.clip(AP,1e-6,1)),SR,FP)
    n0=int(pre*SR);nL=int(round(L*SR));xf=int(.05*SR);lp=y[n0:n0+nL].copy();ww=.5-.5*np.cos(np.pi*np.arange(xf)/xf)
    lp[-xf:]=lp[-xf:]*(1-ww)+y[n0-xf:n0]*ww;out=np.r_[y[:n0],lp,lp[:int(.09*SR)]]
    # level: sustained loudness equal everywhere, presence lift that a singer would have
    out=pres(out);out*=.16/np.sqrt(np.mean(out[n0:n0+nL]**2));c=np.abs(out[:n0]).max();lim=.75
    out=np.tanh(out/lim)*lim;nn=48 if syl!='mm' else 1400;out[:nn]*=np.linspace(0,1,nn);return out,n0/SR,nL/SR,hz,(on-st)*.005
from scipy.signal import butter,sosfilt,lfilter
def pres(x):
    s=butter(2,[1800,4200],'band',fs=SR,output='sos');h=butter(2,70,'high',fs=SR,output='sos');return sosfilt(h,x+.7*sosfilt(s,x))
def doom(A,hz,fw):
    x,f0,sp,ap,e=A;sp=warp(sp,fw);st,on,a,w=parts(f0,sp,e);v=np.where(f0>0)[0];end=v[-1]
    idx=np.r_[np.arange(st,on+14),np.linspace(on+14,end-4,70)].astype(int);F=np.full(len(idx),float(hz));k=np.arange(len(idx));F*=2**((-1.2*np.exp(-np.maximum(0,k-(on-st))/7))/12);F[f0[idx]<=0]=np.where(k[f0[idx]<=0]<on-st,0,hz)
    y=pw.synthesize(F,np.ascontiguousarray(sp[idx]),np.ascontiguousarray(ap[idx]*.8),SR,FP);y=pres(y);n=len(y);y*=np.minimum(1,np.linspace(5,0,n))
    y*=.2/np.sqrt(np.mean(y[n//5:n//2]**2));return np.tanh(y/.75)*.75
def hit(A,kind):
    x,f0,sp,ap,e=A;on=int(np.argmax((f0>0)&(e>.4*e.max())));st=max(0,int(np.argmax(e>.03*e.max()))-1);cons=x[st*120:on*120]
    if kind=='boom':
        n=44;idx=np.clip(on+np.linspace(0,14,n).astype(int),0,len(f0)-1);k=np.arange(n);F=52+110*np.exp(-k/5.);y=pw.synthesize(F,np.ascontiguousarray(sp[idx]*np.exp(-k/8.)[:,None]),np.ascontiguousarray(ap[idx]*.6),SR,FP)
        lo=butter(2,1400,'low',fs=SR,output='sos');y=sosfilt(lo,y);y/=np.abs(y).max();b=x[max(0,on*120-500):on*120+500]*np.hanning(1000 if on*120>=500 else len(x[0:on*120+500]));y[:len(b)]+=.5*b/np.abs(b).max();return .85*y/np.abs(y).max()
    # noise hits: hold the consonant's own spectrum with a mouth-like decay
    lsp=np.log(sp+1e-16);q=np.arange(max(st,on-14),max(st+2,on-1));hf=np.array([sp[i,170:].sum()/sp[i].sum() for i in q]);b=q[np.argmax(hf)] if kind in('ts','tss','ch') else q[np.argmax(e[q])]
    ln,dc={'ts':(22,3.2),'tss':(60,17),'ch':(30,6),'pf':(40,8.5),'kah':(48,12)}[kind];k=np.arange(ln);S=np.repeat(sp[b:b+1],ln,0)
    y=pw.synthesize(np.zeros(ln),np.ascontiguousarray(S*np.exp(-2*k/dc)[:,None]),np.ones_like(S),SR,FP)
    if kind in('ts','tss'):y=sosfilt(butter(4,4200,'high',fs=SR,output='sos'),y)
    if kind=='kah':
        n=38;idx=np.clip(on+np.arange(n)//2,0,len(f0)-1);k=np.arange(n);v=pw.synthesize(230*np.exp(-k/60.),np.ascontiguousarray(sp[idx]*np.exp(-2*k/11.)[:,None]),np.ascontiguousarray(np.clip(ap[idx]*1.3,0,1)),SR,FP);v/=np.abs(v).max();y=y/np.abs(y).max()*.7;y[240:240+len(v)][:len(y)-240]+=.8*v[:len(y)-240]
    burst=cons[-900:] if len(cons)>60 else cons
    y=y/np.abs(y).max();
    if len(burst):y[:len(burst)]+=.5*burst*np.hanning(len(burst))/max(1e-6,np.abs(burst).max())
    if kind in('ts','tss'):y=sosfilt(butter(4,3500,'high',fs=SR,output='sos'),y)
    y[-120:]*=np.linspace(1,0,120);return .8*y/np.abs(y).max()
SY=['doo','oo','la','bah','mm','hey']
#        source, formant warp, base notes, vibrato rate/depth
VO=dict(o1=('o1',.96,[220,330,494,740],5.4,.2),o2=('o2',1.0,[139,208,311,466],5.1,.18),x1=('x1',1.07,[220,330,494,740],5.8,.24),x2=('x2',1.08,[139,208,311,466],5.9,.22),b=('b',.93,[98,147,220,330],4.9,.2))
man={};b64={}
if __name__=='__main__':
    for vn,(src,fw,bs,vr,vd) in VO.items():
        seg=[];M={};pos=0
        def add(k,y,meta):
            global pos
            M[k]=[round(pos/SR,4),round(len(y)/SR,4)]+meta;seg.append(y);seg.append(np.zeros(int(.06*SR)));pos+=len(y)+int(.06*SR)
        mark=np.zeros(int(.1*SR));mark[-24:]=.6*np.sin(np.arange(24)*np.pi/6);seg.append(mark);seg.append(np.zeros(int(.1*SR)));pos=int(.2*SR)
        for s in SY:
            A=ana(f"raw/{'alt' if (vn,s)==('x1','mm') else src}_{s}.wav")
            for i,h in enumerate(bs):
                y,a,L,hz,ld=note(A,h,s,1.22 if (vn,s)==('x1','mm') else fw,vr,vd);add(f'{s}{i}',y,[round(a,5),round(L,5),round(hz,2),round(ld,3)])
        if vn=='b':
            A=ana('raw/b_doom.wav')
            for i,h in enumerate([73.4,110,164.8]):add(f'doom{i}',doom(A,h,fw),[0,0,h,.05])
            H=dict(boom=('b_boom','boom'),pf=('x2_pf','pf'),kah=('x2_kah','kah'),ts=('x2_ts','ts'),tss=('x2_tss','tss'),ch=('x2_chh','ch'))
            for k,(f,kd) in H.items():add(k,hit(ana(f'raw/{f}.wav'),kd),[0,0,0,0])
        z=np.concatenate(seg);sf.write(f'{vn}.wav',z,SR);subprocess.run(['ffmpeg','-y','-loglevel','error','-i',f'{vn}.wav','-c:a','libmp3lame','-b:a','56k',f'{vn}.mp3']);man[vn]=M
        print(vn,'%.1fs'%(len(z)/SR),len(open(f'{vn}.mp3','rb').read())//1024,'KB',np.abs(z).max())
    json.dump(man,open('man.json','w'))
