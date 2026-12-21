"""Injerta en los luchadores de la mezcla lo que la Edición Consolidada exige a todos (tools/audit.mjs):
clip 'dizzy', secuencia de 3 etapas (seq_1..seq_3), súper y Arcano Oculto (inputs.hidden) y su entrada de partículas.
Solo usa CUADROS QUE YA EXISTEN en cada atlas y copia clip/caja/tiempos de golpes que el personaje ya tiene.
Nombres de los movimientos generados: descriptivos y PROVISIONALES (no se inventa canon).
Uso: python3 tools/injerto_consolidacion_20261213.py .   (desde la raíz del juego). Solo agrega lo que FALTA: correrlo otra
vez no cambia nada. Se corre DESPUÉS de los generadores de personajes (sus char.json salen sin esto) y ANTES de
tools/trajes_20261214.py (los trajes copian el char.json ya completo)."""
import json,sys,os,copy
TPL_SEQ={  # valores de la Edición Consolidada (iguales para todo el elenco en el zip)
 1:dict(special=True,seqStage=1,seqNext='seq_2',whiffCancel=True,meterCost=0,guardType='high',damage=16,hitstun=22,blockstun=14,hitstop=7,pushHit=3,pushBlock=2,pushY=0,advance=6,cancelFrames=[6,18]),
 2:dict(special=True,seqStage=2,seqNext='seq_3',whiffCancel=True,meterCost=0,guardType='high',damage=10,hitstun=24,blockstun=15,hitstop=8,pushHit=4,pushBlock=3,pushY=0,advance=7,cancelFrames=[5,20]),
 3:dict(special=True,seqStage=3,meterCost=0,guardType='overhead',damage=13,hitstun=26,blockstun=14,hitstop=11,pushHit=6,pushBlock=4,pushY=-11,launcher=True,hardKnockdown=True,knockdown=True,advance=6,cancelFrames=[6,18]),
}
TPL_DM=dict(super=True,hidden=True,meterCost=0,invuln=True,invulnFrames=28,guardType='high',hitstun=34,blockstun=16,hitstop=16,pushHit=9,pushBlock=5,pushY=-11,launcher=True,hardKnockdown=True,advance=7,
            cinematic={"kind":"hidden","zoom":2.12,"freeze":56,"dur":94,"dim":0.78})
def clen(d,clip): return len(d['clips'][clip]['frames']) if clip in d['clips'] else 0
def melee(d,m):
    v=d['moves'].get(m); 
    return v and v.get('clip') in d['clips'] and 'spawns' not in v and v.get('type') not in ('throw','command_grab') and v.get('hitFrames')!=[] and (v.get('activeIdx') or v.get('hitFrames'))
def act(v):
    if v.get('hitFrames'): return list(v['hitFrames'])
    a=v.get('activeIdx') or [0,0]; return list(range(a[0],a[1]+1))
def used(d):
    I=d['inputs']; s=set()
    for g in ('specials','supers','hidden'):
        for x in I.get(g,[]) or []: s.add((x.get('motion'),x.get('button')))
    return s
def injertar(d, cid, HF):
    """agrega a un char.json (dict, se modifica) lo que falte; HF = data/hidden_particle_fx.json (dict, se modifica).
    Devuelve la lista de cambios (vacía si no faltaba nada)."""
    ch=[]; I=d.setdefault('inputs',{})
    clips=d['clips']
    # --- clips mínimos ---
    base_idle=clips.get('idle')
    for need,src,why in (('walk','idle','la entrega no trae caminar'),('damage_fall','hurt','la entrega no trae caída'),):
        if need not in clips:
            s=clips.get(src) or clips.get('crouch_guard') or base_idle
            clips[need]=dict(atlas=s.get('atlas','base'),fps=s.get('fps',8),loop=need=='walk',frames=list(s['frames']),_doc=f'ALIAS PROVISIONAL de {src if src in clips else "la guardia"}: {why} (se ve la misma pose).')
            ch.append(f'{need}=alias')
    if 'dizzy' not in clips:
        h=clips.get('hurt'); i=clips.get('idle')
        if h and i and h.get('atlas')==i.get('atlas') and len(h['frames'])<2: fr=[i['frames'][0],h['frames'][0],i['frames'][min(1,len(i['frames'])-1)],h['frames'][0]]; at=h['atlas']
        elif h: fr=list(h['frames']); at=h.get('atlas','base')
        else: fr=list(i['frames']); at=i.get('atlas','base')
        clips['dizzy']=dict(atlas=at,fps=7,loop=True,frames=fr,_doc='Consolidación (injerto 2026-12-13): bucle de mareo con cuadros existentes de recibir golpe / guardia.')
        ch.append('dizzy')
    M=d['moves']
    sup_names=[x['move'] for x in I.get('supers',[]) if x['move'] in M]
    # --- secuencia de 3 etapas ---
    if not all(k in M for k in ('seq_1','seq_2','seq_3')):
        specials=[x['move'] for x in I.get('specials',[]) if melee(d,x['move'])]
        # 2026-12-13: si trae Gancho de cerca (close_punch, arte propio de la entrega), la etapa 1 es el Gancho
        first=['close_punch'] if melee(d,'close_punch') else ['heavy_punch']
        pool=[m for m in first+specials+['heavy_kick','punch','kick','heavy_punch'] if melee(d,m)]
        seen=[];
        for m in pool:
            if m not in seen: seen.append(m)
        # etapa 1: Gancho o puño fuerte; 2 y 3: especiales cuerpo a cuerpo (o patadas si faltan), sin repetir clip
        picks=[]; clipsUsed=set()
        for m in seen:
            cl=M[m]['clip']
            if cl in clipsUsed: continue
            picks.append(m); clipsUsed.add(cl)
            if len(picks)==3: break
        if len(picks)<3: picks=(picks+seen)[:3]
        for k,src in enumerate(picks,1):
            v=M[src]; n=clen(d,v['clip']); hf=[i for i in act(v) if i<n] or [min(1,n-1)]
            mv=copy.deepcopy(TPL_SEQ[k]); mv.update(clip=v['clip'],hitbox=copy.deepcopy(v['hitbox']) if 'hitbox' in v else {"x":36,"y":-96,"w":62,"h":40},
              frames=copy.deepcopy(v.get('frames') or {"startup":6,"active":4,"recovery":14}),activeIdx=[hf[0],hf[-1]],hitFrames=hf,
              advanceFrames=[0,hf[-1]],cancelWindow=[hf[0],min(n-1,hf[-1]+1)],name=f'Secuencia {"I"*k if k<4 else k}'+(' (remate)' if k==3 else ''),
              nameSrc='PROVISIONAL: nombre descriptivo del injerto de consolidación',_src=f'injerto 2026-12-13: clip, caja y tiempos de "{src}" (cuadros existentes)')
            if len(hf)>1: mv['multiHit']=True
            nxt=['seq_2','seq_3',None][k-1]
            mv['cancelInto']=([nxt] if nxt else [])+sup_names
            M[f'seq_{k}']=mv
        taken=used(d)
        motion=('qcb','punch') if ('qcb','punch') not in taken else ('hcb','punch') if ('hcb','punch') not in taken else ('hcf','punch')
        I.setdefault('specials',[]).append({"motion":motion[0],"button":motion[1],"move":"seq_1"})
        ch.append(f'seq {picks} {motion}')
    # --- Arcano Oculto ---
    if not I.get('hidden'):
        src=sup_names[0] if sup_names else None
        v=M[src]; n=clen(d,v['clip']); hf=[i for i in act(v) if i<n] or [min(1,n-1)]
        mv=copy.deepcopy(TPL_DM); total=round(v.get('damage',40)*1.25)
        mv.update(clip=v['clip'],hitbox=copy.deepcopy(v.get('hitbox',{"x":28,"y":-106,"w":96,"h":54})),frames=copy.deepcopy(v.get('frames') or {"startup":5,"active":8,"recovery":26}),
          hitFrames=hf,activeIdx=[hf[0],hf[-1]],advanceFrames=[0,hf[-1]],damage=max(8,round(total/len(hf))),multiHit=len(hf)>1,
          name='Arcano Oculto',nameSrc='PROVISIONAL: nombre descriptivo del injerto de consolidación',_src=f'injerto 2026-12-13: clip y caja de su súper "{src}" (cuadros existentes)')
        M['dm_oculto']=mv; I['hidden']=[{"motion":"qcf2","button":"kick","move":"dm_oculto"}]
        for x in ('seq_1','seq_2','seq_3'):
            if x in M and 'dm_oculto' not in M[x].get('cancelInto',[]): M[x].setdefault('cancelInto',[]).append('dm_oculto')
        ch.append(f'dm_oculto<-{src}')
    # golpes de comando: pueden cancelar a la secuencia, súper y oculto (como en la Edición Consolidada)
    hid=[x['move'] for x in I.get('hidden',[])]
    for m in ('heavy_punch','heavy_kick'):
        if m in M and 'cancelInto' in M[m]:
            for x in ['seq_1']+sup_names+hid:
                if x not in M[m]['cancelInto']: M[m]['cancelInto'].append(x)
    if cid not in HF['characters']:
        mv=hid[0] if hid else None
        HF['characters'][cid]={"move":mv,"palette":["#fff4c2","#f59e0b","#cbd5e1"],"shape":"angelic","seed":900+len(HF['characters']),
            "_doc":"injerto 2026-12-13: paleta dorada genérica de la Edición Consolidada (PROVISIONAL)"}
        ch.append('hidden_fx')
    return ch


if __name__ == "__main__":
    root=sys.argv[1]; os.chdir(root)
    R=json.load(open('data/roster.json')); HF=json.load(open('data/hidden_particle_fx.json')); log=[]
    for c in R['characters']:
        if c.get('status')!='playable': continue
        p=os.path.join(c['dir'],c['char']); d=json.load(open(p)); ch=injertar(d, c['id'], HF)
        if ch:
            json.dump(d,open(p,'w'),ensure_ascii=False,indent=2); open(p,'a').write('\n'); log.append(f"{c['id']}: "+'; '.join(ch))
    json.dump(HF,open('data/hidden_particle_fx.json','w'),ensure_ascii=False,indent=2); open('data/hidden_particle_fx.json','a').write('\n')
    print('\n'.join(log))
