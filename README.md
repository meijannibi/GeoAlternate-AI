# GeoAlternate AI | 地球沙盒
全球 0.5° Web GIS 教學情境模擬器。無 LLM、API key 或付費 token。

## 免費雲端部署（Streamlit Community Cloud）
1. 解壓縮 ZIP。登入 https://github.com/ ，建立新的 public repository（勿放個人資料）。
2. 將本資料夾內的 app.py、engine.py、requirements.txt、data/base.npz、.streamlit/config.toml、README.md 上傳，保留資料夾結構。可使用 GitHub 網頁或 Git。prepare_demo.py 是選用的資料重建工具，無須執行。
3. 登入 https://share.streamlit.io/ ，選 Create app / Deploy a public app from GitHub，選 repository、branch、main file path `app.py`。部署後開啟產生的網址。
4. 預設示範地形可立即使用。左側切換「下載 GMT 全球高程」嘗試下載；若遠端服務不可用，使用上傳方式。
5. 免費方案有資源、休眠及服務政策限制；不保證永久免費或即時可用。無需設定 secrets。

## 本機（Python 3.11 或 3.12 建議）
```
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell 改用 .venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## 真實高程資料
GMT 地球高程：https://www.generic-mapping-tools.org/ （earth_relief_30m_g，全球 30 arc-minute 網格）。程式內提供下載網址，開發環境 DNS 受限，尚未驗證遠端連線。也可由 NOAA ETOPO https://www.ncei.noaa.gov/products/etopo-global-relief-model 取得全球 NetCDF，先降採樣至 30 arc-minute 再上傳。上傳限制 100 MB；要求經緯度一維坐標、二維公尺高程（海底負值），第一個符合維度的變數會被讀取，請確保它是高程而非其他變數。全球覆蓋與垂直基準由使用者確認。程式以最近鄰重採樣。

## 資料與方法
- 內建 data/base.npz：Natural Earth 低解析度國界與歷史人口估計（public domain，https://www.naturalearthdata.com/），0.5° rasterization。人口按國內陸地網格面積均分；不是人口普查網格。國界不是政治立場聲明。
- 內建高程為合成示範值，不是真實 DEM。氣溫、濕度、土地覆蓋皆為教學代理，不是觀測或氣候預測。
- 海平面門檻、四鄰域海域連通性（含日期變更線）、球面網格面積、區域高程調整、K-means（5 群）、人口代理套疊、CSV 匯出。
- 3D 球面使用降採樣與垂直誇張；2D 為經緯度等距柱狀顯示。海岸遮罩解析度粗，與外部 DEM 可能不一致。冰川 65m 為極端假設等效值，非預測。
- 建議報告先展示海平面 0、+10、+70 m，再展示區域地形與暖化、K-means 群中心；明確標示資料來源與限制。

## 驗證狀態
Python 語法檢查、內建網格模擬與 K-means 核心測試已通過。開發環境未安裝 Streamlit 且外網 DNS 不可用，因此未完成瀏覽器端、遠端資料下載或雲端部署驗證。
