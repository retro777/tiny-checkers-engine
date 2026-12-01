import json, os
from urllib.request import Request, urlopen

NODES = 30000
XY = [(2*(i%4)+(i//4)%2,i//4) for i in range(32)]
SQ = ['abcdefgh'[x]+str(y+1) for x,y in XY]
P = [[0]*32]
S = [None]
J = [None]
C = [None]
CENTER = (0,2,4,6,6,4,2,0)
for p in range(1,5):
  sign = 1 if p%2 else -1
  for table in P,S,J,C:
    table.append([])
  for x,y in XY:
    r = y if sign>0 else 7-y
    center = CENTER[x]+CENTER[y]
    guard = r==0 and x%4==1+p%2
    P[p].append(sign*(100+3*r+center+8*guard if p<3 else 190+2*center))
    C[p].append(p+2 if p<3 and r==7 else p)
    steps,jumps = [],[]
    for dy in ((sign,) if p<3 else (1,-1)):
      for dx in (-1,1):
        a,b = x+dx,y+dy
        if (a,b) in XY:
          i = XY.index((a,b))
          steps.append(i)
          end = (a+dx,b+dy)
          if end in XY:
            jumps.append((i,XY.index(end)))
    S[p].append(steps)
    J[p].append(jumps)


def captures(b,p,i,path,out):
  more = False
  for j,k in J[p][i]:
    q = b[j]
    if q and (p^q)&1 and not b[k]:
      more = True
      r = C[p][k]
      b[i],b[j],b[k] = 0,0,r
      move = path+(k,)
      if r==p:
        captures(b,p,k,move,out)
      else:
        out.append((move,bytes(b)))
      b[i],b[j],b[k] = p,q,0
  if not more and len(path)>1:
    out.append((path,bytes(b)))


def moves(board,side,quiet=True):
  b = bytearray(board)
  own = [(i,p) for i,p in enumerate(b) if p and p&1==side]
  out = []
  for i,p in own:
    captures(b,p,i,(i,),out)
  if out:
    return out,True
  for i,p in own:
    for j in S[p][i]:
      if not b[j]:
        if not quiet:
          return True,False
        b[i],b[j] = 0,C[p][j]
        out.append(((i,j),bytes(b)))
        b[i],b[j] = p,0
  return out,False


def parse(position):
  b,s,n = position.split()
  return bytes(map('.bwBW'.index,b)),s=='b',int(n)


class Limit(Exception):
  pass


class Search:
  def __init__(self):
    self.tt = {}
    self.hist = [{},{}]
    self.nodes = 0

  def run(self,b,s,n,d,a,z,root=None):
    if self.nodes==NODES:
      raise Limit
    self.nodes += 1
    if n==40:
      return 0
    key = b,s,n
    entry = self.tt.get(key)
    hint = None
    if entry:
      depth,value,flag,hint = entry
      if root is None and depth>=d:
        if flag==0 or value>=z and flag==1 or value<=a and flag==-1:
          return value
    if root is None:
      children,takes = moves(b,s,d>0)
      if not children:
        return -10000
      if not takes and not d:
        return (2*s-1)*sum(P[p][i] for i,p in enumerate(b) if p)
    else:
      children,takes = root
    hist = self.hist[s]
    if len(children)>1:
      children.sort(key=lambda m:(m[0]==hint,len(m[0]) if takes else hist.get(m[0],0)),reverse=True)
    best = -10001
    alpha = a
    count,depth = 0 if takes else n+1,max(0,d-1)
    for path,child in children:
      v = -self.run(child,1-s,count,depth,-z,-a)
      if v>best:
        best,move = v,path
      if v>a:
        a = v
      if a>=z:
        if not takes:
          hist[path] = hist.get(path,0)+d*d
        break
    self.tt[key] = d,best,(best>=z)-(best<=alpha),move
    return best


def choose(position,legal):
  if len(legal)==1:
    return legal[0]
  b,s,n = parse(position)
  children,takes = moves(b,s)
  names = {m:''.join(SQ[i] for i in m) for m,_ in children}
  root = [item for item in children if names[item[0]] in legal],takes
  best = min(legal)
  if not root[0]:
    return best
  search = Search()
  try:
    for d in range(1,NODES):
      value = search.run(b,s,n,d,-10001,10001,root)
      best = names[search.tt[b,s,n][3]]
      if abs(value)==10000:
        break
  except Limit:
    pass
  return best


def post(path,body):
  req = Request(os.environ['MAKEFUN_ENV_URL']+path,json.dumps(body).encode(),
         {'Content-Type':'application/json'})
  with urlopen(req) as res:
    return json.load(res)


if __name__=='__main__':
  while (g := post('/game',{}))['status']!='done':
    while g['status']=='your_move':
      g = post('/move',dict(game=g['game'],move=choose(g['position'],g['legal_moves'])))
