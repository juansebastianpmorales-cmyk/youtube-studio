# Voz por frases (piper sharvard). uso, dentro de DIR_VOZ: python3 voice.py MODELO.onnx
import subprocess,sys,numpy as np
from scipy.io import wavfile
def go(ls):
    # one take per phrase -> exact phrase boundaries
    for k,t in enumerate(["En este pueblo, si mientes en esta silla,","sales volando.","Yo dije:","¡nunca miento!"]):
        o=f'p{k}_{ls}.wav'
        subprocess.run(['piper','-m',sys.argv[1],'-s','0','--length-scale',str(ls),'--noise-scale','0.55','--noise-w-scale','0.6','-f','r'+o],input=t.encode(),check=True,capture_output=True)
        a='silenceremove=start_periods=1:start_threshold=-42dB,areverse'
        subprocess.run(['ffmpeg','-v','error','-y','-i','r'+o,'-af',a+','+a,'-ar','48000',o],check=True)
        sr,x=wavfile.read(o);x=x/32768.;n=960
        r=np.array([np.sqrt(np.mean(x[i:i+n]**2)) for i in range(0,len(x)-n+1,n)])
        db=20*np.log10(r/r.max()+1e-4)
        print(ls,k,t,round(len(x)/sr,2),'valleys',[(round(i*.02,2),int(db[i])) for i in range(2,len(r)-2) if db[i]==db[i-2:i+3].min() and db[i]<-14])
from concurrent.futures import ThreadPoolExecutor
list(ThreadPoolExecutor(2).map(go,[0.8,0.95]))
