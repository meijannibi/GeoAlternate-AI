import numpy as np, geopandas as gpd
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.ndimage import distance_transform_edt
from pathlib import Path
import sys
p=sys.argv[1]; d=gpd.read_file(p).to_crs(4326)
lat=np.arange(89.75,-90,-.5); lon=np.arange(-179.75,180,.5); X,Y=np.meshgrid(lon,lat)
ids=rasterize([(geom,i+1) for i,geom in enumerate(d.geometry)],out_shape=X.shape,transform=from_origin(-180,90,.5,.5),fill=0,dtype='int16')
land=ids>0; area=6371.0088**2*np.deg2rad(.5)*(np.sin(np.deg2rad(Y+.25))-np.sin(np.deg2rad(Y-.25)))
dist=distance_transform_edt(land); ocean=distance_transform_edt(~land)
# Deliberately synthetic relief, never represented as measured elevation.
z=np.where(land, 3+dist*12+180*np.sin(X*.09)**2*np.sin(Y*.12)**2*np.minimum(dist/4,1),-20-ocean*35)
for x,y,h,s in [(-72,-20,4200,8),(-110,43,2200,12),(85,32,5000,10),(38,8,1800,8),(15,47,1800,5)]: z+=land*h*np.exp(-((X-x)**2+(Y-y)**2)/(2*s*s))
pop=np.zeros_like(z)
for i,row in d.iterrows():
 m=ids==i+1; a=area[m].sum();
 if a: pop[m]=max(0,float(row.pop_est))*area[m]/a
np.savez_compressed('data/base.npz',lat=lat,lon=lon,land=land,area=area,pop=pop,z=z)
