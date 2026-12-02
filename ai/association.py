import math

def center(b):
    return ((b[0]+b[2])/2, (b[1]+b[3])/2)

def distance(a,b):
    ax,ay=center(a); bx,by=center(b)
    return math.hypot(ax-bx, ay-by)

def associate(persons, wastes):
    pairs=[]
    for p in persons:
        # Pick nearest waste; association is temporal and distance based.
        if not wastes: continue
        w=min(wastes, key=lambda x: distance(p["bbox"],x["bbox"]))
        d=distance(p["bbox"],w["bbox"])
        ph=max(1,p["bbox"][3]-p["bbox"][1])
        if d <= ph*1.2:
            pairs.append((p,w,d))
    return pairs
