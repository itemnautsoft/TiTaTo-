import numpy as np,soundfile as sf,os,pyworld as pw
from kokoro_onnx import Kokoro
k=Kokoro('kokoro.onnx','voices.bin');os.makedirs('raw',exist_ok=True)
V=dict(o1='af_heart',o2='am_michael',x1='af_bella',x2='am_puck',b='am_onyx',alt='bm_george')
P=dict(doo='dˈuː.',oo='ˈuː.',la='lˈɑː.',bah='bˈɑː.',mm='mˈʌmː.',hey='hˈeɪ!',doom='dˈuːm.')
H=dict(boom='bˈʊ.',puh='pˈʌ.',kah='kˈɑ!',ts='tsː.',tss='tsˈɪsː.',pf='pfˈʌ.',chh='tʃˈʌ.',ka='kˈʌ.')
for vn,v in V.items():
    for n,p in {**P,**(H if vn in('b','x2','alt') else {})}.items():
        a,sr=k.create(p,voice=v,speed=.6 if n in P else .9,is_phonemes=True)
        a=a.astype(float);sf.write(f'raw/{vn}_{n}.wav',a,sr)
        f0,t=pw.harvest(a,sr,f0_floor=55,f0_ceil=600);vo=f0>0;e=np.abs(a)>.02
        print(vn,n,'len %.2f voiced %.2f f0 %.0f'%(len(a)/sr,vo.sum()*.005,np.median(f0[vo]) if vo.any() else 0),'on %.2f'%(np.argmax(e)/sr))
