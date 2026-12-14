import numpy as np
from scipy.ndimage import label
from sklearn.cluster import KMeans
from pathlib import Path
BASE=Path(__file__).parent/'data/base.npz'
NAMES=['寒冷環境','乾燥環境','溫和環境','暖濕環境','高地環境']
def load_base():
 with np.load(BASE) as f:return {k:f[k] for k in f.files}
def relief_from_netcdf(source,b):
 import xarray as xr
 with xr.open_dataset(source) as ds:
  rename={k:v for k,v in [('latitude','lat'),('longitude','lon'),('y','lat'),('x','lon')] if k in ds.dims and v not in ds.dims}
  ds=ds.rename(rename)
  candidates=[v for v in ds.data_vars if set(ds[v].dims)=={'lat','lon'}]
  if not candidates: raise ValueError('需要 lat/lon 二維高程變數，單位為公尺')
  a=ds[candidates[0]].transpose('lat','lon'); a=a.assign_coords(lon=(a.lon+180)%360-180).sortby('lon').sortby('lat'); _,idx=np.unique(a.lon.values,return_index=True); a=a.isel(lon=idx)
  z=a.interp(lat=b['lat'],lon=b['lon'],method='nearest',kwargs={'fill_value':'extrapolate'}).values
  if not np.isfinite(z).all():raise ValueError('高程有缺值或不是全球資料')
  return z

def simulate(b,z,sea,shift,warm,ice,region,connected=True, region_mask=None):
 X,Y=np.meshgrid(b['lon'],b['lat']); land=z>0; west,east,south,north=region
 mask=((X>=west)&(X<=east) if west<=east else ((X>=west)|(X<=east)))&(Y>=south)&(Y<=north)
 if region_mask is not None: mask &= region_mask
 # 65 m is an illustrative all-land-ice upper-end equivalent, not a forecast.
 level=sea+65*ice/100; modified=z+shift*mask*land
 below=modified<=level
 if connected:
  # Label components, then merge across the antimeridian using union-find.
  lab,n=label(below); parent=np.arange(n+1)
  def root(a):
   while parent[a]!=a: parent[a]=parent[parent[a]]; a=parent[a]
   return a
  for a,c in zip(lab[:,0],lab[:,-1]):
   if a and c: parent[root(a)]=root(c)
  roots=np.array([root(i) for i in range(n+1)]); seeds=np.unique(roots[lab[below&~land]]); seeds=seeds[seeds!=0]; wet=below&np.isin(roots[lab],seeds)
 else: wet=below
 lost=land&wet; gained=~land&~wet&(modified>level)
 temp0=b.get('temperature',29-0.55*np.abs(Y)-0.0065*np.maximum(z,0)); temp=temp0+warm-0.0065*(modified-z)
 # Synthetic moisture proxy, not precipitation observations.
 moisture=b.get('moisture',np.clip(.75-.45*np.exp(-((np.abs(Y)-28)/12)**2)+.12*np.cos(np.deg2rad(X*3)),0,1))
 def cover(t,h):return np.select([t<0,h>2500,moisture<.38,t>18],[1,5,2,4],default=3)
 c0=cover(temp0,z); c0[~land]=0; c1=cover(temp,modified); c1[wet]=0
 return dict(land=land,level=level,z=modified,wet=wet,lost=lost,gained=gained,temp=temp,temp0=temp0,moisture=moisture,cover=c1,cover0=c0,mask=mask)
def classify(b,s):
 m=s['land']&~s['wet']; out=np.full(m.shape,-1,dtype=int)
 if m.sum()<5:return out,[]
 X=np.column_stack([s['temp'][m]/30,s['moisture'][m],np.maximum(s['z'][m],0)/3000]); model=KMeans(n_clusters=5,n_init=5,random_state=42).fit(X); out[m]=model.labels_; return out,model.cluster_centers_.tolist()
