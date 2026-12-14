import streamlit as st
import numpy as np
import plotly.graph_objects as go
import tempfile, pathlib, requests, csv, io, json
import pydeck as pdk
from local_lab import city_lab
from sklearn.cluster import KMeans
from engine import load_base, relief_from_netcdf, simulate, classify
st.set_page_config(page_title='GeoAlternate AI',page_icon='🌍',layout='wide')
@st.cache_data
def base():return load_base()
@st.cache_data
def uploaded(raw):
 with tempfile.NamedTemporaryFile(suffix='.nc') as f:
  f.write(raw);f.flush();return relief_from_netcdf(f.name,base())
@st.cache_data(show_spinner='下載全球高程資料…')
def download():
 url='https://oceania.generic-mapping-tools.org/server/earth/earth_relief/earth_relief_30m_g.grd'
 r=requests.get(url,timeout=60);r.raise_for_status();return uploaded(r.content)
@st.cache_data
def clusters(b,s):return classify(b,s)
st.markdown("""<style>
.stApp {background:#081521;color:#e4edf5}
[data-testid="stSidebar"] {background:#112638}
[data-testid="stSidebar"] * {color:#e4edf5}
[data-testid="stMetric"] {background:#142b3d;border-radius:12px;padding:14px}
[data-testid="stMetric"] * {color:#e4edf5}
h1,h2,h3,p,label {color:#e4edf5}
.block-container {padding-top:2rem;max-width:1500px}
</style>""",unsafe_allow_html=True)
mode=st.sidebar.radio('工作空間',['FloodCheck 淹水經驗地圖','沉浸式地球探索','專業 GIS 分析'],key='workspace')
if mode=='FloodCheck 淹水經驗地圖':
 import streamlit.components.v1 as components
 components.html(pathlib.Path(__file__).with_name('floodcheck.html').read_text(encoding='utf-8'),height=1050,scrolling=True)
 st.stop()
if mode=='沉浸式地球探索':
 import streamlit.components.v1 as components
 components.html(pathlib.Path(__file__).with_name('earth_explorer.html').read_text(encoding='utf-8'),height=850,scrolling=False)
 st.stop()
b=base(); st.title('GeoAlternate AI · 地球沙盒');st.caption('EARTH SANDBOX / 探索地球 · 改造地形 · 比較平行世界')
cities={'台北 Taipei':(25.03,121.56),'台中 Taichung':(24.15,120.67),'東京 Tokyo':(35.68,139.69),'紐約 New York':(40.71,-74.01),'阿姆斯特丹 Amsterdam':(52.37,4.90),'上海 Shanghai':(31.23,121.47),'曼谷 Bangkok':(13.75,100.50),'馬爾地夫 Malé':(4.17,73.51),'開羅 Cairo':(30.04,31.24),'倫敦 London':(51.51,-0.13),'雪梨 Sydney':(-33.87,151.21)}
st.subheader('探索地球 · 選擇你的目的地')
a,bx,cx=st.columns([2,1,1])
place=a.selectbox('城市快速定位（或輸入自訂坐標）',['全球總覽',*cities,'自訂坐標'])
lat0,lon0=cities.get(place,(23.5,121.0))
if place=='自訂坐標':
 lat0=bx.number_input('緯度',-89.0,89.0,lat0);lon0=cx.number_input('經度',-180.0,180.0,lon0)
radius=st.slider('探索半徑（公里）',10,1500,20,10) if place!='全球總覽' else 300
if False:
 with st.expander('城市地圖與區域高程實驗',expanded=True):
  st.caption('街道與地形使用不同資料來源；區域高程分析獨立於全球模型。')
  local_zoom=st.slider('街道縮放',8,17,12)
  st.pydeck_chart(pdk.Deck(layers=[pdk.Layer('ScatterplotLayer',[{'lon':lon0,'lat':lat0}],get_position='[lon,lat]',get_radius=120,get_fill_color=[255,180,40,220])],initial_view_state=pdk.ViewState(latitude=lat0,longitude=lon0,zoom=local_zoom),map_style='https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json',height=550))
with st.sidebar:
 st.header('世界設定')
 world=st.file_uploader('讀取世界設定 JSON',type=['json'],key='world_upload')
 if world is not None and st.button('套用世界設定'):
  try:
   w=json.loads(world.getvalue())
   p=w['preset']
   if p not in ['自訂','現況','冰川極端融化','海平面下降','全球暖化 +4°C','區域地形抬升','台灣地形抬升','撒哈拉綠化情境']:raise ValueError('未知情境')
   vals={k:int(w[k]) for k in ['sea','ice','warm','shift']}
   for k,(lo,hi) in dict(sea=(-150,150),ice=(0,100),warm=(-8,12),shift=(-1000,1000)).items():
    if not lo<=vals[k]<=hi:raise ValueError('參數超出範圍')
   a,bx,cx,d=map(int,w['region'])
   if not (-180<=a<=bx<=180 and -90<=cx<=d<=90):raise ValueError('區域範圍錯誤')
   st.session_state['preset']=p
   for k,v in vals.items():st.session_state[k+p]=v
   st.session_state['lon'+p]=(a,bx);st.session_state['lat'+p]=(cx,d)
   st.session_state['green'+p]=bool(w.get('greening',False))
   st.session_state['connected']=bool(w.get('connected',True))
   st.success('已套用參數；高程來源請另行確認')
  except Exception as e:st.error(str(e))
 source=st.radio('高程來源',['內建示範地形','下載 GMT 全球高程','上傳全球 NetCDF 高程'],index=1)
 z=b['z']; real=False
 try:
  if source=='下載 GMT 全球高程':z=download();real=True
  elif source=='上傳全球 NetCDF 高程':
   f=st.file_uploader('全球經緯度高程（m）',type=['nc','grd']);
   if f is not None:z=uploaded(f.getvalue());real=True
 except Exception as e:st.error(f'高程載入失敗，使用示範地形：{e}')
 preset=st.selectbox('情境預設',['自訂','現況','冰川極端融化','海平面下降','全球暖化 +4°C','區域地形抬升','台灣地形抬升','撒哈拉綠化情境'],key='preset')
 defaults={'自訂':(0,0,0,0),'現況':(0,0,0,0),'冰川極端融化':(0,0,0,100),'海平面下降':(-100,0,0,0),'全球暖化 +4°C':(0,0,4,0),'區域地形抬升':(0,500,0,0),'台灣地形抬升':(0,500,0,0),'撒哈拉綠化情境':(0,0,0,0)}[preset]
 sea=st.slider('海平面變動（m）',-150,150,defaults[0],key='sea'+preset)
 ice=st.slider('陸冰融化比例（假設 %）',0,100,defaults[3],key='ice'+preset)
 warm=st.slider('全球均勻升溫（°C）',-8,12,defaults[2],key='warm'+preset)
 shift=st.slider('指定陸地高程變動（m）',-1000,1000,defaults[1],key='shift'+preset)
 bounds={'台灣地形抬升':((119,123),(21,26)),'撒哈拉綠化情境':((-17,35),(15,33))}.get(preset,((-180,180),(-90,90)))
 west,east=st.slider('改造區域經度',-180,180,bounds[0],key='lon'+preset);south,north=st.slider('改造區域緯度',-90,90,bounds[1],key='lat'+preset)
 greening=st.checkbox('區域綠化（假設濕度增加）',value=preset=='撒哈拉綠化情境',key='green'+preset)
 polygon=st.file_uploader('自訂區域 GeoJSON（WGS84 多邊形）',type=['geojson'])
 region_mask=None
 if place!='全球總覽' and st.checkbox('將地形改造及綠化限定在探索半徑內',True):
  X,Y=np.meshgrid(b['lon'],b['lat']); d=2*6371*np.arcsin(np.sqrt(np.clip(np.sin(np.deg2rad(Y-lat0)/2)**2+np.cos(np.deg2rad(Y))*np.cos(np.deg2rad(lat0))*np.sin(np.deg2rad(X-lon0)/2)**2,0,1)));region_mask=d<=radius
 if polygon:
  try:
   from shapely import geometry, contains_xy
   from shapely.ops import unary_union
   obj=json.loads(polygon.getvalue())
   geom=unary_union([geometry.shape(x['geometry']) for x in obj['features']]) if obj['type']=='FeatureCollection' else geometry.shape(obj['geometry'] if obj['type']=='Feature' else obj)
   if geom.geom_type not in ('Polygon','MultiPolygon') or not geom.is_valid:raise ValueError('需要有效多邊形')
   X,Y=np.meshgrid(b['lon'],b['lat']);region_mask=contains_xy(geom,X,Y) if region_mask is None else region_mask&contains_xy(geom,X,Y)
   st.caption('多邊形與經緯度範圍取交集；跨日期線請先分割。')
  except Exception as e:st.error(str(e));st.stop()
 connected=st.checkbox('僅計算與原海域連通的低地',True,key='connected')
 view=st.radio('地圖模式',['3D 旋轉地球','2D 世界地圖'],index=0 if place=='全球總覽' else 1,key='view_global' if place=='全球總覽' else 'view_local'); compare=st.checkbox('顯示原始世界對照',False)
 layer=st.selectbox('分析圖層',['地形與海岸線','氣溫情境','土地覆蓋代理分類','人口暴露','AI 環境分群','海陸變化差異','高程變化'])
with st.sidebar.expander('選用真實環境網格'):
 st.caption('上傳已對齊全球 0.5° 網格的 NetCDF；lat/lon 必須與基準一致。population 為每格人數、temperature 為攝氏、moisture 為 0–1、landcover 為原始類別碼。')
 env=st.file_uploader('環境資料',type=['nc'],key='env')
 observed=[]
 if env:
  try:
   import xarray as xr
   with tempfile.NamedTemporaryFile(suffix='.nc') as tmp:
    tmp.write(env.getvalue());tmp.flush()
    with xr.open_dataset(tmp.name) as ds:
     ds=ds.sortby('lat').sortby('lon')
     if not np.allclose(ds.lat,b['lat']) or not np.allclose(ds.lon,b['lon']):raise ValueError('網格不一致')
     for k in ['population','temperature','moisture','landcover']:
      if k in ds:
       v=ds[k].transpose('lat','lon').values
       if not np.isfinite(v).all():raise ValueError(k+' 有缺值')
       if k=='population' and (v<0).any():raise ValueError('人口不可為負')
       if k=='moisture' and ((v<0)|(v>1)).any():raise ValueError('濕度超出範圍')
       b['pop' if k=='population' else k]=v;observed.append(k)
   st.success('已載入：'+', '.join(observed))
  except Exception as e:st.error(str(e));st.stop()
if 'landcover' in observed and st.sidebar.checkbox('顯示觀測土地覆蓋圖層'):layer='觀測土地覆蓋'
if not real:st.warning('示範模式：國界為 Natural Earth 真實圖資，但高程為合成資料。所有淹沒與地形結果僅供試玩。請切換真實高程來源進行分析。')
else:st.info('使用外部高程資料；海陸基準採高程 0 m 門檻（粗解析度近似）。未上傳的環境變數仍為代理模型。')
s=simulate(b,z,sea,shift,warm,ice,(west,east,south,north),connected,region_mask); orig=simulate(b,z,0,0,0,0,(-180,180,-90,90),connected)
if 'landcover' in observed and layer=='土地覆蓋代理分類':st.caption('情境分類仍為規則模型，非觀測土地覆蓋預測。')
if greening:
 s['moisture']=np.where(s['mask'],np.minimum(1,s['moisture']+.45),s['moisture'])
 s['cover']=np.select([s['wet'],s['temp']<0,s['z']>2500,s['moisture']<.38,s['temp']>18],[0,1,5,2,4],default=3)
@st.cache_data
def paired_clusters(original,scenario):
 def features(q,m):
  return np.column_stack([q['temp'][m]/30,q['moisture'][m],np.maximum(q['z'][m],0)/3000])
 m=original['land']&~original['wet']
 model=KMeans(n_clusters=5,n_init=5,random_state=42).fit(features(original,m))
 outputs=[]
 for q in (original,scenario):
  m=q['land']&~q['wet']; a=np.full(m.shape,-1,dtype=int)
  if m.any():a[m]=model.predict(features(q,m))
  outputs.append(a)
 return outputs[0],outputs[1],model.cluster_centers_
area=b['area']; lost=s['lost']; gained=s['gained']; pop=b['pop']; change=s['land']&~s['wet']&(s['cover']!=s['cover0'])
cols=st.columns(4)
for c,title,val in zip(cols,['有效海平面變動','潛在淹沒陸地','新露出海床','人口暴露估計（上傳資料）' if 'population' in observed else '人口暴露代理估計'],[f"{s['level']:+.1f} m",f'{area[lost].sum():,.0f} km²',f'{area[gained].sum():,.0f} km²',f'{pop[lost].sum()/1e6:,.2f} 百萬']):c.metric(title,val)
colors=['#173c60','#46c9df','#a2c989','#4c9b71','#806c54','#e2ded1','#d3ad70']
def discrete(cs):return [[v,c] for i,c in enumerate(cs) for v in (i/len(cs),(i+1)/len(cs))]
def field(q):
 if layer=='觀測土地覆蓋':return b.get('landcover',q['cover']),'Viridis',0,float(max(6,np.max(b.get('landcover',q['cover'])))),None
 if layer=='地形與海岸線':
  a=np.select([q['lost'],q['wet'],q['gained'],q['z']<100,q['z']<1000,q['z']<2500],[1,0,6,2,3,4],default=5);return a,discrete(colors),-.5,6.5,['海洋','潛在淹沒','低地','丘陵','高地','山地','新露海床']
 if layer=='氣溫情境':return q['temp'],'RdYlBu_r',-40,45,None
 if layer=='土地覆蓋代理分類':return q['cover'],discrete(['#173c60','#e9f1fa','#d5b477','#8dbb78','#247c59','#8d8279']),-.5,5.5,['水域','寒冷','乾燥','溫和','暖濕','高地']
 if layer=='人口暴露':return np.where(q['lost'],np.log10(1+pop),0),'YlOrRd',0,7,None
 if layer=='海陸變化差異':return np.select([q['lost'],q['gained']],[1,2],default=0),discrete(['#24394a','#ff5d73','#eac46c']),-.5,2.5,['無變化','淹沒','新露海床']
 if layer=='高程變化':return q['z']-z,'RdBu',-1000,1000,None
 a0,a1,_=paired_clusters(orig,s);a=a0 if q is orig else a1;return a,discrete(['#173c60','#ecb86c','#62c2ae','#b09ae0','#e47787','#9cc6ef']),-1.5,4.5,['非分類','群0','群1','群2','群3','群4']
def plot(q):
 a,cs,lo,hi,names=field(q); cb=dict(title=layer,thickness=12)
 if names:cb.update(tickvals=list(range(-1 if layer=='AI 環境分群' else 0,(-1 if layer=='AI 環境分群' else 0)+len(names))),ticktext=names)
 if view.startswith('2D'):
  fig=go.Figure(go.Heatmap(x=b['lon'],y=b['lat'],z=a,colorscale=cs,zmin=lo,zmax=hi,colorbar=cb,hovertemplate='經度 %{x:.2f}°<br>緯度 %{y:.2f}°<br>圖層值 %{z:.2f}<extra></extra>'));fig.update_xaxes(title='Longitude',range=[-180,180]);fig.update_yaxes(title='Latitude',range=[-90,90],scaleanchor='x',scaleratio=1,constrain='domain')
 else:
  # Close globe seam; radial exaggeration is for visualization only.
  lon=np.r_[b['lon'][::2],b['lon'][0]+360];lat=b['lat'][::2];L,P=np.meshgrid(np.deg2rad(lon),np.deg2rad(lat));v=a[::2,::2];v=np.c_[v,v[:,0]];h=q['z'][::2,::2];h=np.c_[h,h[:,0]];r=1+np.clip(h,-10000,9000)/6371000*12
  fig=go.Figure(go.Surface(x=r*np.cos(P)*np.cos(L),y=r*np.cos(P)*np.sin(L),z=r*np.sin(P),surfacecolor=v,colorscale=cs,cmin=lo,cmax=hi,colorbar=cb,customdata=np.stack([np.rad2deg(L),np.rad2deg(P),v],axis=-1),hovertemplate='經度 %{customdata[0]:.1f}°<br>緯度 %{customdata[1]:.1f}°<br>圖層值 %{customdata[2]:.2f}<extra></extra>'));fig.update_layout(scene=dict(xaxis_visible=False,yaxis_visible=False,zaxis_visible=False,aspectmode='cube'))
 if place!='全球總覽':
  if view.startswith('2D'):
   fig.add_trace(go.Scatter(x=[lon0],y=[lat0],mode='markers+text',text=[place],textposition='top center',marker=dict(size=12,color='#ffcf66'),showlegend=False))
   dy=radius/111;dx=min(180,dy/max(.15,np.cos(np.deg2rad(lat0))))
   fig.update_xaxes(range=[max(-180,lon0-dx),min(180,lon0+dx)]);fig.update_yaxes(range=[max(-90,lat0-dy),min(90,lat0+dy)])
  else:
   p,l=np.deg2rad([lat0,lon0]);u=np.array([np.cos(p)*np.cos(l),np.cos(p)*np.sin(l),np.sin(p)])
   fig.add_trace(go.Scatter3d(x=[1.04*u[0]],y=[1.04*u[1]],z=[1.04*u[2]],mode='markers+text',text=[place],marker=dict(size=5,color='#ffcf66'),showlegend=False))
   fig.update_layout(scene_camera=dict(eye=dict(zip(['x','y','z'],(1.7*u).tolist()))))
 fig.update_layout(template='plotly_dark',height=430 if compare else 620,margin=dict(l=35,r=10,t=15,b=35),paper_bgcolor='#101923',plot_bgcolor='#101923',font=dict(color='#e5edf5'));return fig
if False:
 st.subheader('城市街道探索 · '+place)
 import pandas as pd
 zoom=float(np.clip(np.log2(40000/max(radius,10))-1,3,14))
 st.map(pd.DataFrame({'lat':[lat0],'lon':[lon0]}),latitude='lat',longitude='lon',zoom=zoom,height=540)
 st.caption('街道底圖僅供定位；下方模擬仍使用全球 0.5° 網格，不代表街道級淹水結果。')
if place!='全球總覽':
 city_lab(lat0,lon0,place,s['level'],shift,radius)
if compare:
 c1,c2=st.columns(2)
 with c1:st.subheader('原始世界');st.plotly_chart(plot(orig),use_container_width=True,key='original')
 with c2:st.subheader('平行世界');st.plotly_chart(plot(s),use_container_width=True,key='scenario')
elif place=='全球總覽':st.plotly_chart(plot(s),use_container_width=True,key='scenario')
if place!='全球總覽':
 X,Y=np.meshgrid(b['lon'],b['lat']); d=2*6371*np.arcsin(np.sqrt(np.clip(np.sin(np.deg2rad(Y-lat0)/2)**2+np.cos(np.deg2rad(Y))*np.cos(np.deg2rad(lat0))*np.sin(np.deg2rad(X-lon0)/2)**2,0,1)));m=d<=radius
 if not m.any():st.warning('此半徑內沒有全球分析網格中心，請擴大半徑；街道底圖仍可自由縮放。')
 st.subheader(place+' · 區域探索報告')
 k=st.columns(3);k[0].metric('原陸地淹沒面積',f'{area[m&lost].sum():,.0f} km²');k[1].metric('新露海床',f'{area[m&gained].sum():,.0f} km²');k[2].metric('人口暴露估計',f'{pop[m&lost].sum():,.0f}')
 i,j=np.unravel_index(np.argmin(d),d.shape)
 st.write(f'最近網格中心：{Y[i,j]:.2f}°, {X[i,j]:.2f}°｜高程 {z[i,j]:.0f} → {s["z"][i,j]:.0f} m')
 st.caption('區域統計採 0.5° 網格中心與球面距離；不是城市街道或建物尺度的風險評估。')
 st.bar_chart({'原始陸地':[float(area[m&orig['land']].sum())],'情境陸地':[float(area[m&~s['wet']].sum())]})
st.metric('未淹沒陸地的環境類型變化面積（代理）',f'{area[change].sum():,.0f} km²')
if layer=='AI 環境分群':
 a0,a1,centers=paired_clusters(orig,s);st.metric('AI 環境分群變化面積',f'{area[(a0>=0)&(a1>=0)&(a0!=a1)].sum():,.0f} km²');st.write('K-means 群中心（標準化尺度：氣溫/30、濕度代理、高程/3000）');st.dataframe(centers)
with st.expander('模型與資料限制',expanded=False):
 st.markdown('''- 0.5° 網格約 55 km（赤道），不適用地方淹水或工程決策。球面面積依緯度計算。\n- 陸冰融化採 65 m × 比例的示意等效海平面，不是時間預報；與手動海平面相加。\n- 連通性採四鄰域及跨日期變更線，未考慮潮汐、堤防、水流及地殼變形。\n- 氣溫以緯度與高程公式估算，濕度為合成代理；土地覆蓋是規則分類，不是衛星觀測。\n- 人口以 Natural Earth 國家人口估計按陸地面積均分，非真實人口網格；不代表實際受災人口。\n- K-means 是真正的無監督機器學習，但輸入含代理變數，群號不是固定生態類別；使用現況訓練模型對情境預測，確保群號一致。''')
@st.cache_data
def export(b,s):
 X,Y=np.meshgrid(b['lon'],b['lat']); out=io.StringIO();np.savetxt(out,np.column_stack([X.ravel(),Y.ravel(),s['z'].ravel(),s['lost'].ravel(),s['gained'].ravel(),s['temp'].ravel(),s['cover'].ravel(),b['pop'].ravel()]),delimiter=',',header='lon,lat,elevation_m,lost_land,gained_land,temp_proxy_c,cover_proxy,pop_proxy',comments='',fmt='%.5f');return out.getvalue()
with st.expander('專業資料下載 · CSV'):
 if st.checkbox('準備全球 CSV 下載'):
  st.download_button('下載全球情境網格 CSV',export(b,s),'geoalternate_scenario.csv','text/csv')

with st.expander('情境設定與 GIS 成果匯出'):
 settings=dict(preset=preset,sea=sea,ice=ice,warm=warm,shift=shift,region=[west,east,south,north],connected=connected,greening=greening,source=source)
 st.download_button('儲存情境 JSON',json.dumps(settings,ensure_ascii=False,indent=2),'world.json','application/json')
 st.caption('GeoJSON 僅匯出變動網格中心點，EPSG:4326；非精細淹水邊界。')
 if st.checkbox('產生變動網格 GeoJSON'):
  yy,xx=np.where(lost|gained|change)
  features=[dict(type='Feature',geometry=dict(type='Point',coordinates=[float(b['lon'][j]),float(b['lat'][i])]),properties=dict(lost=bool(lost[i,j]),gained=bool(gained[i,j]),area_km2=float(area[i,j]),population_proxy=float(pop[i,j]))) for i,j in zip(yy,xx)]
  st.download_button('下載 GeoJSON',json.dumps(dict(type='FeatureCollection',features=features)),'changes.geojson','application/geo+json')

with st.expander('GIS 分析驗證與 NetCDF 匯出'):
 st.write('零變動基準檢查', 'PASS' if not orig['lost'].any() and not orig['gained'].any() else 'FAIL')
 st.write('海陸面積守恆檢查', 'PASS' if np.isclose(area[s['land']].sum()-area[lost].sum()+area[gained].sum(),area[~s['wet']].sum()) else 'FAIL（可能存在封閉低地）')
 if st.checkbox('準備 NetCDF 空間資料'):
  import xarray as xr
  ds=xr.Dataset({k:(('lat','lon'),v) for k,v in dict(elevation_m=s['z'],inundated=lost.astype('int8'),exposed_seabed=gained.astype('int8'),temperature_proxy=s['temp'],area_km2=area).items()},coords=dict(lat=b['lat'],lon=b['lon']))
  ds.attrs.update(title='GeoAlternate educational scenario',crs='EPSG:4326',sea_level_m=float(s['level']))
  ds.lat.attrs['units']='degrees_north';ds.lon.attrs['units']='degrees_east'
  with tempfile.TemporaryDirectory() as td:
   path=pathlib.Path(td)/'scenario.nc';ds.to_netcdf(path);raw=path.read_bytes()
  st.download_button('下載 NetCDF',raw,'scenario.nc','application/x-netcdf')

with st.expander('GeoTIFF 與區域統計'):
 st.caption('EPSG:4326，0.5° 網格，北向上；輸出淹沒遮罩、地形及高程差。')
 if st.checkbox('準備 GeoTIFF'):
  import rasterio
  from rasterio.io import MemoryFile
  from rasterio.transform import from_origin
  dx=float(np.median(np.diff(b['lon'])));dy=float(np.median(np.diff(b['lat'])))
  with MemoryFile() as mem:
   with mem.open(driver='GTiff',height=len(b['lat']),width=len(b['lon']),count=3,dtype='float32',crs='EPSG:4326',transform=from_origin(float(b['lon'][0])-dx/2,float(b['lat'][-1])+dy/2,dx,dy),compress='deflate') as dst:
    for i,(name,v) in enumerate([('inundated',lost),('elevation_m',s['z']),('elevation_change_m',s['z']-z)],1):
     dst.write(v[::-1].astype('float32'),i);dst.set_band_description(i,name)
   raw=mem.read()
  st.download_button('下載 GeoTIFF',raw,'scenario.tif','image/tiff')
 rows=[]
 for name,lo,hi in [('北半球',0,90),('南半球',-90,0)]:
  m=np.broadcast_to(((b['lat']>=lo)&(b['lat']<hi))[:,None],lost.shape)
  rows.append({'區域':name,'淹沒 km²':float(area[m&lost].sum()),'暴露人口估計':float(pop[m&lost].sum())})
 st.dataframe(rows)
