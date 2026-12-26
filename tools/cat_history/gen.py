import torch,sys,os,time,gc
from diffusers import Flux2KleinPipeline,Flux2Transformer2DModel
from PIL import Image
from scenes import *
torch.set_num_threads(4); os.makedirs('img',exist_ok=True)
jobs=sys.argv[1:]
def prm(j):
    k,n=j[0],j[1:]
    return {'a':lambda:ST+A[n],'b':lambda:K+B[n],'i':lambda:ICON+I[n]}[k]()
ef='emb.pt'; E=torch.load(ef) if os.path.exists(ef) else {}
need=[j for j in jobs if prm(j) not in E]
if need:
    p=Flux2KleinPipeline.from_pretrained('klein',transformer=None,vae=None,torch_dtype=torch.bfloat16)
    t=time.time()
    with torch.no_grad():
        for j in need: E[prm(j)]=p.encode_prompt(prm(j),device='cpu',max_sequence_length=256)[0]
    torch.save(E,ef); print('enc',time.time()-t,flush=True); del p; gc.collect()
p=Flux2KleinPipeline.from_pretrained('klein',text_encoder=None,tokenizer=None,torch_dtype=torch.bfloat16)
p.set_progress_bar_config(disable=True)
seed=int(os.environ.get('SEED',7))
for j in jobs:
    t=time.time(); W,H=(320,320) if j[0]=='i' else (512,896)
    kw={}
    if j[0]=='b': kw['image']=[Image.open(f'img/a{j[1:]}.png')]
    im=p(prompt_embeds=E[prm(j)],width=W,height=H,num_inference_steps=4,guidance_scale=1.0,generator=torch.Generator().manual_seed(seed),**kw).images[0]
    im.save(f'img/{j}.png'); print(j,round(time.time()-t),flush=True)
