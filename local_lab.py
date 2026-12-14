import math
import io
import numpy as np
import requests
import streamlit as st
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
import plotly.graph_objects as go
import pydeck as pdk

@st.cache_data(ttl=86400,show_spinner=False,max_entries=64)
def terrain(lat,lon,zoom):
    n=2**zoom
    lat=max(-80,min(80,lat))
    x=int((lon+180)/360*n)%n
    y=int((1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*n)
    xs=list(range(x-1,x+2));ys=list(range(max(0,y-1),min(n,y+2)))
    def tile(pair):
        i,j=pair
        url=f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{zoom}/{i%n}/{j}.png'
        r=requests.get(url,timeout=15);r.raise_for_status()
        a=np.asarray(Image.open(io.BytesIO(r.content)).convert('RGB'),dtype=np.float32)
        return a[:,:,0]*256+a[:,:,1]+a[:,:,2]/256-32768
    with ThreadPoolExecutor(max_workers=4) as pool:
        tiles=list(pool.map(tile,[(i,j) for j in ys for i in xs]))
    z=np.block([tiles[k:k+3] for k in range(0,len(tiles),3)])
    xx=(xs[0]+(np.arange(z.shape[1])+.5)/256)/n*360-180
    yy=np.degrees(np.arctan(np.sinh(np.pi*(1-2*(ys[0]+(np.arange(z.shape[0])+.5)/256)/n))))
    return xx,yy,z

def analyze(z,level,shift,mask):
    modified=z+np.where(mask&(z>0),shift,0)
    lost=(z>0)&(modified<=level)
    gained=(z<=0)&(modified>level)
    return modified,lost,gained

def city_lab(lat,lon,place,level,shift,radius):
    st.subheader('區域地形實驗室 · '+place)
    st.caption('AWS Open Data Terrarium 高程瓦片｜局部高程門檻情境，不含水流、堤防或海洋連通性。')
    zoom=st.select_slider('分析尺度',options=[8,9,10,11,12],value=11,format_func=lambda v:{8:'國家',9:'大區域',10:'都會圈',11:'城市',12:'市區'}[v])
    try:
        with st.spinner('載入區域真實高程…'):
            x,y,z=terrain(round(lat,4),round(lon,4),zoom)
    except Exception as e:
        st.warning('區域高程服務暫時無法取得，全球模型仍可使用。')
        return
    X,Y=np.meshgrid(x,y)
    d=2*6371*np.arcsin(np.sqrt(np.clip(np.sin(np.deg2rad(Y-lat)/2)**2+np.cos(np.deg2rad(Y))*np.cos(np.deg2rad(lat))*np.sin(np.deg2rad(X-lon)/2)**2,0,1)))
    modified,lost,gained=analyze(z,level,shift,d<=radius)
    pixel=(40075/(2**zoom*256)*np.cos(np.deg2rad(Y)))**2
    a,b,c=st.columns(3)
    a.metric('地面像元約',f'{40075000/(2**zoom*256)*math.cos(math.radians(lat)):.0f} m')
    b.metric('低於情境水位的原陸地',f'{pixel[lost].sum():,.2f} km²')
    c.metric('地形改造量',f'{shift:+.0f} m')
    mode=st.radio('區域圖層',['街道底圖＋變化','高程剖面','3D 地形'],horizontal=True,key='local_layer')
    if mode=='衛星影像＋變化':
        import pandas as pd
        # Bound rendered points for browser performance.
        step=3
        m=lost[::step,::step]|gained[::step,::step]
        df=pd.DataFrame({'lon':((X[::step,::step][m]+180)%360)-180,'lat':Y[::step,::step][m],'color':np.where(lost[::step,::step][m],1,0)})
        df['rgba']=[[255,65,100,190] if k else [255,210,70,190] for k in df.color]
        layers=[pdk.Layer('ScatterplotLayer',df,get_position='[lon,lat]',get_fill_color='rgba',get_radius=40075000/(2**zoom*256)*math.cos(math.radians(lat))*step/2,pickable=False),pdk.Layer('ScatterplotLayer',[{'lon':lon,'lat':lat}],get_position='[lon,lat]',get_radius=100,get_fill_color=[255,255,255,230])]
        # CARTO streets do not require a token.
        st.pydeck_chart(pdk.Deck(layers=layers,initial_view_state=pdk.ViewState(latitude=lat,longitude=lon,zoom=zoom+1),map_style='https://basemaps.cartocdn.com/gl/voyager-gl-style/style.json',height=570))
        st.caption('紅色：潛在低地；黃色：新露出區域。顯示為抽樣像元，統計使用全部像元。')
    elif mode=='高程剖面':
        i=int(np.argmin(abs(y-lat)))
        fig=go.Figure()
        fig.add_scatter(x=x,y=z[i],name='原始高程')
        fig.add_scatter(x=x,y=modified[i],name='情境高程')
        fig.add_hline(y=level,line_color='cyan')
        fig.update_layout(template='plotly_dark',xaxis_title='經度',yaxis_title='高程 m')
        st.plotly_chart(fig,use_container_width=True)
    else:
        step=5
        fig=go.Figure(go.Surface(x=x[::step],y=y[::step],z=modified[::step,::step],colorscale='Earth'))
        fig.add_surface(x=x[::step],y=y[::step],z=np.full_like(modified[::step,::step],level),opacity=.35,colorscale=[[0,'#37aaff'],[1,'#37aaff']],showscale=False)
        fig.update_layout(template='plotly_dark',height=600,scene=dict(aspectmode='manual',aspectratio=dict(x=1,y=1,z=.35)))
        st.plotly_chart(fig,use_container_width=True)
    st.caption('資料：Mapzen Terrarium / AWS Open Data。瓦片像元間距不等於原始 DEM 精度；非正式淹水預報。')
