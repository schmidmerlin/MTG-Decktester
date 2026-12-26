"""Balanced one-for-one screens of every early ramp slot in both 36-land shells."""
from experiment_elands import *
import categories

SKY='Skyshroud Claim';DRUM='Springleaf Drum'
cards[SKY]=cards.get(SKY,dict(name=SKY,mana_cost='{3}{G}',cmc=4,colors=['G'],color_identity=['G'],type_line='Sorcery',oracle_text=''))
cards[DRUM]=cards.get(DRUM,dict(name=DRUM,mana_cost='{1}',cmc=1,colors=[],color_identity=[],type_line='Artifact',oracle_text=''))
pool=list(dict.fromkeys(old+[EL,EM,FY,ARBOR]+new+[SKY,DRUM]))
categories.mana.update(pool)
core_s=[x for x in old+[EL,EM] if x in base_s]
core_e=[x for x in core_s if x not in (L,TV)]+[FY,ARBOR]
assert len(core_s)==len(core_e)==10 and len(pool)==21
NS=2200 # ten incumbents x eleven alternatives x twenty repeats per shell

def source_jobs():
 rs=random.Random(61654)
 i_s=[(x,y) for x in core_s for y in pool if y not in core_s]
 i_e=[(x,y) for x in core_e for y in pool if y not in core_e]
 assert len(i_s)==len(i_e)==110
 rs.shuffle(i_s);rs.shuffle(i_e)
 for j in range(NS):
  yield seed_for(j,119000000),i_s[j%110],i_e[j%110]

def work_pool(job):
 s,ss,ee=job
 out=[]
 for arm,d,(x,y) in [('S',base_s,ss),('E',base_e,ee)]:
  for t,deck in [('0',d),('1',swapped(d,x,y))]:
   r=LandRamp(s,arm+t,custom=deck).results()
   r[11].update(ramp_out=x,ramp_in=y,mode='ramp_pool')
   out.append(json.dumps(r,ensure_ascii=False))
 return '\n'.join(out)+'\n'

if __name__=='__main__':
 assert all(len(set(d))==99 and sum(map(landopt,d))==36 for d in (base_s,base_e))
 print('design',NS,len(pool),flush=True)
 start=time.time()
 with multiprocessing.Pool(8) as workers,gzip.open('../ramp_pool.jsonl.gz','xt',compresslevel=2) as f:
  for j,chunk in enumerate(workers.imap(work_pool,source_jobs(),chunksize=2),1):
   f.write(chunk)
   if j%400==0:print(j,round(time.time()-start,1),flush=True)
 print('done',j)
