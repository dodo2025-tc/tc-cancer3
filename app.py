from datetime import datetime
from io import BytesIO
import pandas as pd
import streamlit as st

# 嘗試匯入 docx，若未安裝則提示安全處理
try:
  from docx import Document

  HAS_DOCX = True
except ImportError:
  HAS_DOCX = False

# ==========================================
# 網頁基本設定
# ==========================================
st.set_page_config(
    page_title="化療藥物作業流程與物資請領系統", layout="centered", page_icon="🏥"
)

# --- CSS 樣式優化 ---
st.markdown(
    """
    <style>
    .stProgress > div > div > div > div {
        background-color: #4CAF50;
    }
    .custom-bold-caption {
        font-weight: bold;
        color: #000000;
        font-size: 0.95rem;
        margin-top: -5px;
        margin-bottom: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

import html as _html
import streamlit.components.v1 as _components

def render_left_copy_box(text: str, key_prefix: str = "copy"):
  escaped_js = (
      text.replace("\\", "\\\\")
      .replace("`", "\\`")
      .replace("${", "\\${")
  )
  escaped_html = _html.escape(text)
  btn_id = f"btn_{key_prefix}"
  msg_id = f"msg_{key_prefix}"
  html_code = f"""
  <div style="display:flex; align-items:flex-start; gap:10px; justify-content:flex-start; width:100%; margin:6px 0 12px 0;">
    <button id="{btn_id}" type="button" onclick="copyText_{key_prefix}()"
      style="flex-shrink:0; background:#f0f2f6; color:#262730; border:1px solid #d6dae0;
             border-radius:6px; padding:6px 12px; font-size:0.88rem; font-weight:600;
             cursor:pointer; white-space:nowrap;">
      📋 複製
    </button>
    <div style="background:#f8f9fb; border:1px solid #e2e6ec; border-radius:6px;
                padding:8px 12px; color:#1f2937; font-size:0.9rem; line-height:1.5;
                white-space:pre-wrap; word-break:break-word; text-align:left; flex:1;">{escaped_html}</div>
  </div>
  <div id="{msg_id}" style="font-size:0.8rem; color:#16a34a; margin-top:-6px; margin-bottom:8px; min-height:18px; text-align:left;"></div>
  <script>
  function copyText_{key_prefix}() {{
    const txt = `{escaped_js}`;
    const msg = document.getElementById("{msg_id}");
    if (navigator.clipboard && window.isSecureContext) {{
      navigator.clipboard.writeText(txt).then(() => {{
        msg.innerText = "✓ 已複製到剪貼簿";
        setTimeout(() => {{ msg.innerText = ""; }}, 2000);
      }}).catch(() => fallbackCopy_{key_prefix}(txt, msg));
    }} else {{
      fallbackCopy_{key_prefix}(txt, msg);
    }}
  }}
  function fallbackCopy_{key_prefix}(txt, msg) {{
    const ta = document.createElement("textarea");
    ta.value = txt;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try {{
      document.execCommand("copy");
      msg.innerText = "✓ 已複製到剪貼簿";
      setTimeout(() => {{ msg.innerText = ""; }}, 2000);
    }} catch (e) {{
      msg.innerText = "請手動選取文字複製";
    }}
    document.body.removeChild(ta);
  }}
  </script>
  """
  _components.html(html_code, height=95)


# ==========================================
# 定義側邊欄導覽
# ==========================================
with st.sidebar:
  st.title("⚙️ 功能選單")

  page = st.radio(
      "請選擇功能單元：",
      [
          "📌 平日審核藥師工作事項",
          "⚡ 週六單人流程核心",
          "📋 SOP 作業流程查檢",
          "📦 醫療物資請領清單",
          "💊 化療藥緊急請領",
          "📑 多團隊照會清單",
      ],
  )

  st.divider()

  if page == "📋 SOP 作業流程查檢":
    role = st.radio(
        "請選擇您的操作角色：", ["💊 調配藥師", "👨‍⚕️ 審核藥師"], index=0
    )
    st.info("切換角色後，下方的待辦進度將會重新計算。")

# ==========================================
# 新增單元資料庫：化療藥緊急請領清單 (共 101 筆)
# 格式：("儲位", "料號", "中文名稱", "學名", "英文名稱", "規格")
# ==========================================
chemo_transfer_items = [
    (
        "I203",
        "CBETA01",
        "倍達邁松注射液",
        "Betamethasone Sodium Phosphate",
        "Betamethasone Injection",
        "4mg/ml, 1ml/amp",
    ),
    (
        "I205",
        "CFAMO03",
        "富莫定注射液",
        "Famotidine",
        "Famotidine Injection",
        "10mg/ml, 2ml/amp",
    ),
    (
        "I305",
        "CMEDA01",
        "命得生注射劑",
        "Methylprednisolone",
        "Medason",
        "40mg/vial",
    ),
    (
        "I405",
        "CPANZ01",
        "瘍康凍晶注射劑",
        "Pantoprazole Sodium Sesquihydrate",
        "Pantoloc Lyo-Inj",
        "40mg/vial",
    ),
    (
        "K405",
        "CMAGN",
        "硫酸鎂注射液",
        "Magnesium Sulfate",
        "Magnesium Sulfate Injection",
        "100mg/ml,20ml/amp,塑膠瓶",
    ),
    (
        "W025",
        "CCOVO01",
        "克廢癌注射液",
        "Leucovorin Calcium",
        "Covorin Injection",
        "10mg/ml,5ml/amp",
    ),
    ("WX02", "COPDI01", "保疾伏", "Nivolumab", "OPDIVO小", "20mg/2ml/vial"),
    (
        "WX03",
        "CPEXE01",
        "派癌休注射劑",
        "Pemetrexed Disodium Heptahydrate",
        "Pexola Injection",
        "100mg/vial",
    ),
    ("WX04", "COPDI04", "保疾伏", "Nivolumab", "OPDIVO大", "120mg/12ml/vial"),
    (
        "WX05",
        "CERBI02",
        "爾必得舒注射液",
        "Cetuximab,Chimeric Antibody",
        "Erbitux Solution For Infusion",
        "5mg/ml,20ml/vial",
    ),
    (
        "WX06",
        "CDACA01",
        "達卡巴仁注射劑",
        "Dacarbazine",
        "Dacarbazine",
        "200mg/vial",
    ),
    (
        "WX07",
        "CMITO04",
        "Mitoxantrone Injection USP",
        "Mitoxantrone HCL",
        "Mitoxantrone Injection USP",
        "2mg/ml, 10ml/vial",
    ),
    (
        "WX08",
        "CGAZY01",
        "癌即瓦注射劑",
        "Obinutuzumab",
        "Gazyva",
        "1000mg/40ml/vial",
    ),
    (
        "WX09",
        "CLIPO04",
        "力得微脂體注射劑",
        "Doxorubicin Hydrochloride",
        "Lipo-Dox Liposome Injection",
        "2mg/ml, 10ml/vial",
    ),
    (
        "WX10",
        "CTECV01",
        "特飛立注射劑",
        "Teclistamab",
        "Tecvayli Injection",
        "10mg/ml,3ml/vial",
    ),
    (
        "WX13",
        "CHERC01",
        "賀癌平凍晶注射劑",
        "Trastuzumab",
        "Herceptin",
        "440mg/vial",
    ),
    (
        "WX14",
        "CVINB01",
        "敏伯斯登注射液",
        "VINBLASTINE SULFATE INJECTION",
        "Vinblastine",
        "10mg/10ml/vial",
    ),
    (
        "WX15",
        "CVINC01",
        "文克斯汀注射液",
        "Vincristine sulphate",
        "Vincristine Sulphate Injection",
        "1mg/ml, 1ml/vial",
    ),
    (
        "WX16",
        "CNAVE01",
        "溫諾平注射液",
        "Vinorelbine",
        "Navelbine Injection Solution",
        "10mg/ml/vial",
    ),
    (
        "WX17",
        "CONIV01",
        "安能得微脂體注射劑",
        "Irinotecan Hydrochloride",
        "Onivyde (irinotecan liposome injection)",
        "50mg/10ml/vial",
    ),
    (
        "WX18",
        "CADCE01",
        "雅詩力凍晶注射劑",
        "Brentuximab",
        "Adcetris",
        "50mg/vial",
    ),
    (
        "WX19",
        "CPERJ01",
        "賀疾妥注射液",
        "Pertuzumab",
        "Perjeta",
        "420mg/vial",
    ),
    (
        "WX20",
        "CAVAS01",
        "癌思停注射液",
        "Bevacizumab",
        "Avastin Injection",
        "25mg/ml,4ml/vial",
    ),
    (
        "WX21",
        "CBLEO01",
        "撲類惡注射劑",
        "Bleomycin HCl",
        "Bleocin",
        "15mg/vial",
    ),
    (
        "WX22",
        "CONCO02",
        "Oncoginase",
        "L-asparaginase",
        "Oncoginase(L-Asparaginase For Injection)",
        "10000KU/vial",
    ),
    (
        "WX23",
        "CCYRA01",
        "欣銳擇注射劑",
        "Ramucirumab",
        "Cyramza",
        "100mg/10ml/vial",
    ),
    (
        "WX24",
        "CPEXE02",
        "派癌休注射劑",
        "Pemetrexed Disodium Heptahydrate",
        "Pexola Injection",
        "500mg/vial",
    ),
    (
        "WX25",
        "CEPKI01",
        "艾可來注射劑",
        "Epcoritamab",
        "EPKINLY Solution for Injection",
        "4mg/0.8ml/vial",
    ),
    (
        "WX26",
        "CDARZ01",
        "兆科注射劑",
        "Daratumumab",
        "Darzalex",
        "20mg/ml,5ml/vial",
    ),
    (
        "WX27",
        "CEPIC01",
        "益彼欣注射液",
        "Epirubicin HCl",
        "Epicin Injection",
        "10mg/5ml/vial",
    ),
    (
        "WX28",
        "CKEYT02",
        "吉舒達凍晶注射劑",
        "Pembrolizumab",
        "Keytruda",
        "100mg/vial",
    ),
    (
        "WX29",
        "CYOND",
        "友待凍晶注射劑",
        "Trabectedin",
        "Yondelis",
        "1mg/vial",
    ),
    (
        "WX30",
        "CPHES02",
        "賀雙妥皮下注射劑",
        "Pertuzumab, Trastuzumab",
        "Phesgo Solution for Subcutaneous Injection",
        "(1200mg+600mg)/15ml/vial",
    ),
    (
        "WX31",
        "CBLINC",
        "百利妥注射劑",
        "Blinatumomab",
        "Blincyto for Injection",
        "35mcg/vial",
    ),
    (
        "WX32",
        "CRIXA02",
        "洛希隆注射劑",
        "Rituximab大",
        "Rixathon Concentrate for Solution for Infusion",
        "10mg/ml,50ml/vial",
    ),
    (
        "WX33",
        "CRIXA01",
        "洛希隆注射劑",
        "Rituximab小",
        "Rixathon Concentrate for Solution for Infusion",
        "10mg/ml,10ml/vial",
    ),
    (
        "WX34",
        "COGIV01",
        "癌吉清凍晶注射劑",
        "Trastuzumab",
        "Ogivri",
        "440mg/vial",
    ),
    (
        "WX35",
        "CTROD01",
        "拓達維注射劑",
        "Sacituzumab Govitecan",
        "Trodelvy For Injection",
        "180mg/vial",
    ),
    (
        "WX36",
        "CRYBR01",
        "肺倍恩注射劑",
        "Amivantamab",
        "Rybrevant Concentrate For Solution For Infusion",
        "350mg/7ml/vial",
    ),
    (
        "WX37",
        "CPOLI02",
        "保癌寧凍晶注射劑",
        "Polatuzumab vedotin",
        "Polivy",
        "30mg/vial",
    ),
    (
        "WX38",
        "CGEMM03",
        "健仕注射液",
        "Gemcitabine 大",
        "Gemmis Injection",
        "38mg,30ml/bot",
    ),
    (
        "WX39",
        "CPADC",
        "備思復凍晶注射劑",
        "Enfortumab vedotin",
        "PADCEV powder for concentrate for solution for infusion",
        "30mg/vial",
    ),
    (
        "WX40",
        "CSARC01",
        "多髓易濃縮輸注液",
        "Isatuximab",
        "Sarclisa Concentrate For Solution For Infusion",
        "20mg/ml, 5ml/vial",
    ),
    (
        "WX41",
        "CIMJU01",
        "抑佳妥注射劑",
        "Tremelimumab",
        "IMJUDO Injection",
        "20mg/ml,15ml/vial",
    ),
    (
        "WX42",
        "CVYLO01",
        "威絡益凍晶注射劑",
        "Zolbetuximab",
        "VYLOY Powder for concentrate for solution for infusion",
        "100mg/vial",
    ),
    (
        "WX43",
        "CVEGZ01",
        "衛癌瑪注射液",
        "Bevacizumab",
        "Vegzelma concentrate for solution for infusion",
        "100mg/4ml/vial",
    ),
    (
        "WX45",
        "CTEVI01",
        "汰瘤安注射劑",
        "Tislelizumab",
        "Tevimbra Concentrated Solution For Infusion",
        "100mg/10ml/vial",
    ),
    (
        "WX46",
        "CEPKI02",
        "艾可來注射劑",
        "Epcoritamab",
        "EPKINLY Solution for Injection",
        "48mg/0.8ml/vial",
    ),
    (
        "WX49",
        "CPHES01",
        "賀雙妥皮下注射劑",
        "Pertuzumab, Trastuzumab皮下10CC",
        "Phesgo Solution for Subcutaneous Injection",
        "(600mg+600mg)/10ml/vial",
    ),
    (
        "WX50",
        "CBESP01",
        "沛斯博凍晶注射劑",
        "Inotuzumab Ozogamicin",
        "Besponsa Powder For Concentrate For Solution For Infusion",
        "1mg/vial",
    ),
    (
        "WX51",
        "CMINJ01",
        "明諾凱凍晶乾燥注射劑",
        "Tafasitamab",
        "Minjuvi powder for concentrate for solution for infusion",
        "200mg/vial",
    ),
    (
        "WX52",
        "CLEUS01",
        "祿得停注射劑",
        "Cladribine",
        "Leustatin",
        "1mg/ml, 10ml/vial",
    ),
    (
        "WX53",
        "CGEMM02",
        "健仕注射液",
        "Gemcitabine 小",
        "Gemmis Injection",
        "38mg,6ml/bot",
    ),
    (
        "WX80",
        "CENHE01",
        "優赫得凍晶注射劑",
        "Trastuzumab Deruxtecan",
        "Enhertu Powder For Concentrate For Solution For Infusion",
        "100mg/vial",
    ),
    (
        "WX81",
        "CBAVE01",
        "百穩益注射劑",
        "Avelumab",
        "Bavencio Concentrate For Solution For Infusion",
        "200mg/10ml/vial",
    ),
    (
        "WX82",
        "CKADC04",
        "賀癌寧凍晶注射劑",
        "Trastuzumab Emtansine",
        "Kadcyla",
        "160mg/vial",
    ),
    (
        "WX83",
        "CFOLO01",
        "服瘤停注射劑",
        "Pralatrexate",
        "Folotyn",
        "20mg/ml/vial",
    ),
    (
        "WX84",
        "CIMFI01",
        "抑癌寧注射劑",
        "Durvalumab",
        "Imfinzi Injection",
        "50mg/ml, 2.4ml/vial",
    ),
    (
        "WX85",
        "CKADC03",
        "賀癌寧凍晶注射劑",
        "Trastuzumab Emtansine",
        "Kadcyla",
        "100mg/vial",
    ),
    (
        "WX86",
        "CIMFI",
        "抑癌寧注射劑",
        "Durvalumab",
        "Imfinzi Injection",
        "50mg/ml,10ml/vial",
    ),
    (
        "WX87",
        "CDARZ02",
        "兆科注射劑",
        "Daratumumab",
        "Darzalex",
        "20mg/ml,20ml/vial",
    ),
    (
        "WX88",
        "CHERC03",
        "賀癌平皮下注射劑",
        "Trastuzumab",
        "Herceptin Solution For Injection",
        "600mg/5ml/vial",
    ),
    (
        "WX90",
        "CVECT01",
        "維必施濃縮注射液",
        "Panitumumab",
        "Vectibix",
        "100mg/5ml/vial",
    ),
    (
        "WX91",
        "CKYPR02",
        "凱博斯凍晶注射劑",
        "Carfilzomib",
        "Kyprolis For Injection",
        "60mg/vial",
    ),
    (
        "WX92",
        "CYERV01",
        "益伏注射劑",
        "Ipilimumab",
        "Yervoy",
        "50mg/10ml/vial",
    ),
    (
        "WX93",
        "CADRIA01",
        "艾黴素注射液",
        "Doxorubicin HCl",
        "Adriamycin Inj.",
        "2mg/ml, 5ml/vial",
    ),
    (
        "WX94",
        "CEPIC02",
        "益彼欣注射液",
        "Epirubicin HCl",
        "Epicin Injection",
        "50mg/25ml/vial",
    ),
    (
        "WX95",
        "CZAVE01",
        "艾達黴素靜脈注射劑",
        "Idarubicin HCl",
        "Zavedos Injection",
        "1mg/ml, 5ml/vial",
    ),
    (
        "WX96",
        "CTECE02",
        "癌自禦注射劑",
        "Atezolizumab",
        "Tecentriq",
        "1200mg/20ml/vial",
    ),
    (
        "WX97",
        "CBUSU01",
        "補束剋注射劑",
        "Busulfan",
        "Busulfex Injection",
        "6mg/ml, 10ml/vial",
    ),
    (
        "WX98",
        "CEMPL01",
        "恩必喜凍晶注射劑",
        "Elotuzumab",
        "Empliciti TM (elotuzumab) For Injection",
        "300mg/vial",
    ),
    (
        "X101",
        "COXAL01",
        "歐力普注射劑",
        "Oxaliplatin",
        "Oxalip Injection",
        "5mg/ml, 10ml/vial",
    ),
    (
        "X102",
        "CINNO01",
        "普癌汰乾粉靜脈注射劑",
        "Bendamustine Hydroch",
        "Innomustine",
        "100mg/vial",
    ),
    (
        "X103",
        "CVIDA01",
        "委丹扎注射劑",
        "Azacitidine",
        "Vidaza Powder For Suspension For Injection",
        "100mg/vial",
    ),
    (
        "X104",
        "CMITO03",
        "密多邁杏凍晶注射劑",
        "Mitomycin C",
        "Mitonco For Inj.",
        "10mg/vial",
    ),
    (
        "X105",
        "CKEMO05",
        "爾定康靜脈注射液",
        "Carboplatin",
        "Kemocarb Injection",
        "450mg/45ml/vial",
    ),
    (
        "X106",
        "CHALA01",
        "賀樂維注射液",
        "Eribulin Mesylate",
        "Halaven Solution for injection",
        "1mg/2ml/vial",
    ),
    (
        "X201",
        "CIRIN01",
        "益立諾靜脈輸注液",
        "Irinotecan Hydrochloride Trihydrate",
        "Irino",
        "20mg/ml,5ml/vial",
    ),
    (
        "X202",
        "CENDO01",
        "癌得星注射劑",
        "Cyclophosphamide",
        "Endoxan Injection",
        "500mg/vial",
    ),
    (
        "X203",
        "CVELC01",
        "萬科靜脈凍晶注射劑",
        "Bortezomib",
        "Velcade Powder for Solution for Injection",
        "3.5mg/vial、10ml/vial",
    ),
    (
        "X204",
        "CCYTO01",
        "賽德薩注射劑",
        "Cytarabine",
        "Cytosar Freeze-Dried Powder For Injection 500mg",
        "500mg/vial",
    ),
    (
        "X205",
        "CKEMO03",
        "克莫抗癌注射劑",
        "Cisplatin",
        "Kemoplat Injection",
        "1mg/ml,50ml/vial",
    ),
    (
        "X206",
        "CFLUD01",
        "福達樂靜脈凍晶注射劑",
        "Fludarabine Phosphate",
        "Fludara Lyophilised IV Injection",
        "50mg/vial",
    ),
    (
        "X301",
        "CABRA",
        "亞伯杉注射劑",
        "Paclitaxel",
        "Abraxane for Injectable Suspension",
        "100mg/vial",
    ),
    (
        "X302",
        "CPHYX02",
        "輝克癒蘇注射劑",
        "Paclitaxel",
        "Phyxol Injection",
        "90mg/15ml/vial",
    ),
    (
        "X303",
        "CKEMO04",
        "爾定康靜脈注射液",
        "Carboplatin",
        "Kemocarb Injection",
        "150mg/15ml/vial",
    ),
    (
        "X304",
        "CEBER01",
        "益伯偉每索特靜脈注射液",
        "Methotrexate",
        "Methotrexat Ebewe",
        "100mg/ml,5ml/vial",
    ),
    (
        "X306",
        "CHOLO01",
        "好克癌注射劑",
        "Ifosfamide",
        "Holoxan",
        "2gm/vial",
    ),
    (
        "X307",
        "C5FUI01",
        "好復注射劑",
        "Fluorouracil",
        "5-Fu Injection",
        "50mg/ml,20ml/vial",
    ),
    (
        "X308",
        "CNOLB03",
        "活克癌注射液",
        "Docetaxel",
        "Noltaxol Injection",
        "20mg/ml,4ml/vial",
    ),
    (
        "X401",
        "CALIM01",
        "愛寧達注射劑",
        "Pemetrexed Disodium Heptahydrate",
        "Alimta For Injection",
        "500mg/vial",
    ),
    (
        "X402",
        "CALIM02",
        "愛寧達注射劑",
        "Pemetrexed Disodium Heptahydrate",
        "Alimta For Injection",
        "100mg/vial",
    ),
    (
        "X403",
        "CMELP01",
        "MELPHATHER 50",
        "Melphalan",
        "MELPHATHER 50",
        "50mg/vial",
    ),
    (
        "X404",
        "CFYTO01",
        "癌妥滅靜脈注射液",
        "Etoposide",
        "Fytoid for IV Injection",
        "100mg/5cc/vial",
    ),
    (
        "X405",
        "CDACO01",
        "達珂凍晶注射劑",
        "Decitabine",
        "Dacogen Powder For Concentrate For Solution For Infusion",
        "50mg/vial",
    ),
    (
        "X408",
        "CNOLB01",
        "活克癌注射液",
        "Docetaxel",
        "Nolbaxol Injection",
        "20mg/1ml, 1ml/vial",
    ),
    (
        "X409",
        "CPHYX01",
        "輝克癒蘇注射劑",
        "Paclitaxel",
        "Phyxol Injection",
        "30mg/5ml/vial",
    ),
    (
        "X801",
        "CINTA01",
        "癌克平注射液",
        "Paclitaxel",
        "Intaxel Injection",
        "6mg/ml,5ml",
    ),
    (
        "X803",
        "CTOPO01",
        "拓普康注射劑",
        "Topotecan hydrochloride",
        "Topotecan Biopro Powder For Concentrate For Solution For Infusion",
        "4mg/vial",
    ),
    (
        "X804",
        "CASAD01",
        "伸定注射劑",
        "Arsenic Trioxide",
        "Asadin Injection",
        "1mg/ml，10ml/vial",
    ),
]

# ==========================================
# 角色 A：調配藥師資料庫
# ==========================================
prep_data = {
    "1. 前置作業": {
        "步驟": [
            "1.1 進入化療室之前，需先關閉UV燈。",
            "1.2 設定當日化療標籤貼紙上列印的藥師。",
            (
                "1.3 打開無菌通風開關，打開生物安全櫃開關 (至少使用前30分鐘開機運轉)。"
            ),
            "1.4 登記化療調配室的溫濕度、生物操作檯數據、壓差表。",
            "1.5 開啟當日作業所需的化療系統。",
            "1.5 將漏液機裝上管線並進行校正 (每次100ml)。",
            (
                "1.6 調配前後皆須以紗布沾溼75％酒精進行清潔"
                " (由上而下、由內而外)。"
            ),
        ],
        "注意事項": (
            "環境濕度與溫度監控標準為溫度20-25℃、溼度40-70%。調配室內環境應為負壓(-2.5Pa或更低)。"
        ),
    },
    "2. 處方核對": {
        "步驟": [
            "2.1 確認化療醫囑開立完成後，自動列印化療處方評估單。",
            "2.2 依據處方評估單上的檢驗數值進行審核 (可同步查詢癌症治療計畫書)。",
            "2.3 處方評誤無誤後，完成審核確認，等待化療標籤列印。",
        ],
        "注意事項": (
            "處方有任何疑義須立即連絡醫囑端。門診病人須等待批價完成，並由護理人員將處方箋送至調配室後才開始調配。"
        ),
    },
    "3. 備藥": {
        "步驟": [
            "2.4 門診化療前置藥依藥袋進行調劑。",
            "3.1 將一式兩份的化療標籤貼紙各自黏貼在點滴及避光袋上。",
            "3.2 備藥時，以一藥一籃區分 (門診紅籃、住院白籃、非當日藍籃)。",
            "3.3 備藥藥師將特殊保存藥品(冷藏、避光、不需過濾管線)畫紅圈標記。",
        ],
        "注意事項": (
            "藥品調配以門診病人優先。備藥籃拿至儲盒旁才可拿取藥品，藥品須於備藥籃内拆除包裝。"
        ),
    },
    "4. 調配前置作業": {
        "步驟": [
            "3.4 依照醫囑開立的稀釋液體積來決定是否漏液。",
            "3.5 備藥完成後經由 PASS BOX 送至化療調配室進行調配。",
            (
                "4.1 進入緩衝室著裝：穿鞋套 → 戴隔離帽 → 戴口罩(外科/N95) →"
                " 穿內層隔離衣 → 洗手30秒擦乾 → 戴第一層手套 → 穿外層隔離衣"
                " → 戴第二層手套。"
            ),
            (
                "4.2 每日操作前，需在生物安全櫃檯面鋪上單面防水吸水墊，再放入器具。"
            ),
        ],
        "注意事項": (
            "調配體積若超過原點滴10%容積，則請醫囑修正點滴容積。生物安全櫃前方拉門應拉至適當位置保護臉部和眼睛。"
        ),
    },
    "5. 調配藥品": {
        "步驟": [
            (
                "5.1"
                " 調配化療藥品時，須完成一個藥品才進行下一輪作業，嚴禁同時配製多項。"
            ),
            (
                "5.2 執行三讀五對 (一讀標籤/藥品、二讀病人資料/劑量、三讀空瓶/標籤；五對:適應症/劑量/稀釋液/流速/途徑)。"
            ),
            "5.3 由審核藥師進行化療藥抽取量的覆核。",
            "5.4 調配結束後，脫掉第二層(外層)手套後離開生物安全櫃。",
        ],
        "注意事項": (
            "卸裝步驟：脫掉隔離帽→口罩→鞋套→隔離衣→內層手套→密封丟棄於化療垃圾袋→洗手。每日結束後關閉操作台並打開UV燈。"
        ),
    },
    "6. 藥物封包 & 7. 運輸藥品": {
        "步驟": [
            "6.1 門診化療藥物進行秤重稽核(5%內)，內外袋比對後封包。",
            "6.2 住院化療藥物經由 PASS BOX 送至化療準備室進行核發及封包。",
            "6.3 系統進行化療發藥作業 (刷取條碼、系統記錄秤重量)。",
            "7.1 封包完成後，系統派單傳送，等待領取。",
            "7.2 傳送人員領取時，須登入化療傳送系統刷取簽收。",
        ],
        "注意事項": (
            "避光袋封口兩次，以最少空間密封避免擠壓滲漏。化療須以專用傳送車運送(隨車備有潑灑箱)。"
        ),
    },
    "8. 例行性業務": {
        "步驟": [
            "8.1 每月做落菌試驗 (培養皿放置生物安全櫃一小時)。",
            "8.2 每週一進行耗材請領。",
            "8.3 遇缺藥時進行緊急請領。",
            (
                "8.4"
                " 每週六進行環境清潔"
                " (75%酒精擦拭、更換防塵墊、處理細胞毒性廢棄物)。"
            ),
            "8.5 每週三下午進行藥物盤點。",
            "8.6 每週二、五進行藥物撥補。",
            "8.7 每週六至供應中心領回消毒後的手術衣與無菌治療巾。",
            "8.8 每月10日前完成業務量統計。",
        ],
        "注意事項": (
            "細胞毒性廢棄物需依規定處理，外側貼上基因毒性廢棄物專用貼紙。"
        ),
    },
    "9. 潑灑與 10. 針扎處理": {
        "步驟": [
            (
                "9.1 [櫃內潑灑]"
                " 脫掉受污染衣物，穿上乾淨裝備，以紗布/吸水巾吸收藥液，75%酒精擦拭至少三遍。"
            ),
            (
                "9.2 [櫃外潑灑]"
                " 穿戴防護裝備，標示區域禁止靠近，以同心圓由外向內清潔，75%酒精擦拭三遍。"
            ),
            (
                "10.1 [針扎處理]"
                " 不馬上拔針，倒抽柱塞抽出藥品。拔針脫手套，擠出血液，大量流動清水沖洗傷口5分鐘。"
            ),
            "10.2 報備單位主管，並進系統完成安全通報(針扎事件)。",
        ],
        "注意事項": (
            "若潑灑大於5mL或5gm，應立即使用抗污紙巾覆蓋。若接觸皮膚/眼睛，應以大量清水沖洗至少15分鐘後送醫。"
        ),
    },
}

# ==========================================
# 角色 B：審核藥師資料庫
# ==========================================
audit_data = {
    "1. 準備工作": {
        "步驟": [
            "1.1 關閉 UV 燈開關，開啟無菌無塵操作檯並完成調劑前準備工作。",
            "1.2 每日登記化療調配室溫濕度、生物操作台數據。",
            "1.3 打開化療系統。",
        ],
        "注意事項": (
            "• 操作台至少在使用前 30 分鐘開啟。\n• UV 燈開關下班時開啟。\n•"
            " 確認印表機正常作業。"
        ),
    },
    "2. 處方核對": {
        "步驟": [
            (
                "2.1"
                " 處方評估單於醫囑開立後自動列印，藥師依據相關檢驗值及治療計畫進行審核。(His"
                " 5 化療處方)"
            ),
            "2.2 門診化療須依化療門診處方箋來進行領取化療藥品。",
            "2.3 門診化療前置藥依藥袋進行調劑。(His 5 化療前置藥調劑)",
        ],
        "注意事項": (
            "• 可由 HIS 5 化療處方之「癌症專區」查看治療計畫書。\n•"
            " 處方有疑義須聯絡醫囑端，並後續進行記錄。\n•"
            " 領取藥品須以條碼刷取及針劑比對方式進行。\n•"
            " 前置藥完成後傳遞到調配室，進行核發給化療注射室。"
        ),
    },
    "3. 化療藥物之調配準備": {
        "步驟": [
            "3.1 化療處方審核確認後，將化療標籤貼紙同步貼在點滴及避光袋上。",
            "3.2 依據處方進行備藥 (His 5 化療處方調劑)",
            (
                "3.3 以籃子進行區分，門診放置紅籃，住院放置白籃，非當日的住院療程則放置於藍色籃子。"
            ),
            "3.4 備藥完成後，送至調配室。",
        ],
        "注意事項": (
            "• 審核確認後，一式兩聯的化療標籤貼紙會自動列印。藥品調配以門診為優先。\n•"
            " 藥品及點滴皆須以條碼刷取進行系統比對並秤重。\n•"
            " 一個藥品放置一個籃子。\n• 門診化療超過 10"
            " 籃時，以處方開立順序給予號碼牌，冰箱藥給予相對應的號碼後冷藏。\n•"
            " 備藥完成後經由 PASS BOX 運送。"
        ),
    },
    "4. 化療調配之雙人覆核": {
        "步驟": ["4.1 確認調配過程中，抽取藥液的體積正確。"],
        "注意事項": "• 以對講機及監視螢幕進行覆核。",
    },
    "5. 藥物之運送": {
        "步驟": [
            "5.1 住院化療調配完成後，由調配藥師送出。",
            (
                "5.2"
                " 核對藥師進行封包及核發，經由條碼刷取內外袋標籤進行發藥."
                " 系統自動派送給傳送人員進行運送。(His 5 化療處方發藥)"
            ),
        ],
        "注意事項": (
            "• 調配完成後經由 PASS BOX 運送。\n•"
            " 系統自動通知傳送，由傳送人員以化療專用推車進行簽收運送。(His"
            " 5 化療傳送)"
        ),
    },
    "6. 提供相關之藥物諮詢": {
        "步驟": ["6.1 回覆化療相關之諮詢電話。"],
        "注意事項": "",
    },
    "7. 相關業務 & 8. 其他": {
        "步驟": ["7.1 參照化療藥物調配藥師工作規定 7。", "8.1 完成主管交辦事項。"],
        "注意事項": "",
    },
}

# ==========================================
# 醫療物資請領系統：各分頁資料定義
# ==========================================
items_data_page1_stock = [
    ("庫存品", "M6CEE010038", "愛喜優克萊福藥物準備系統組件-輸液管轉接頭"),
    ("庫存品", "M6CEE010049", "普惠靜注延長管-T型"),
    ("庫存品", "M6NAN010075", "注射針/Sterican 18G"),
    ("庫存品", "M6W0C010003", "治療紙巾(抗汗紙卷)"),
    ("庫存品", "M6W0C020079", "外科手術口罩(醫療口罩)"),
    ("庫存品", "M6W0C020133", "舜堡外科手術用口罩-N95"),
    ("庫存品", "M6W0C030006", "紙帽/shanluen\\不織布, 圓形"),
    ("庫存品", "M6W1F010166", "中衛鞋套(未滅菌)"),
    ("庫存品", "M6W7ST10040", "無粉多倍乳膠健檢手套 L"),
    ("庫存品", "M6W7ST10041", "無粉多倍乳膠健檢手套 M"),
    ("庫存品", "M6W7ST10042", "無粉多倍乳膠健檢手套 S"),
    ("庫存品", "M6W7ST10096", "華新手術手套(無粉)(滅菌/未滅菌) 無粉, #6.0"),
    ("庫存品", "M6W7ST10097", "華新手術手套(無粉)(滅菌/未滅菌) 無粉, #6.5"),
    ("庫存品", "M6W7ST10098", "華新手術手套(無粉)(滅菌/未滅菌) 無粉, #7.0"),
    ("庫存品", "M6W7ST10099", "華新手術手套(無粉)(滅菌/未滅菌) 無粉, #7.5"),
    ("庫存品", "M6W7ST10100", "華新手術手套(無粉)(滅菌/未滅菌) 無粉, #8.0"),
    ("庫存品", "M6W7ST10101", "華新手術手套(無粉)(滅菌/未滅菌) 無粉, #8.5"),
    ("庫存品", "M6W9A010009", "滅菌防塵墊(地板藍色)"),
    ("庫存品", "M6W9A010074", "保盾拋棄式醫用衣物-隔離衣(潑灑箱用)"),
    ("庫存品", "M6W9A050024", "護目鏡-輕便型"),
    ("庫存品", "M6W9A070045", "基因毒性廢棄物收集桶(22公升)"),
    ("庫存品", "M6WDD010009", "大紗布，10片/包"),
    ("庫存品", "M6WDD010041", "酒精棉片"),
    ("庫存品", "M6W9A010007", "Surgical Gown 保盾一次性使用手術衣(抽藥外衣)"),
]

items_data_page1_single = [
    ("單一品項", "M600RB00034", "Parafilm M"),
    ("單一品項", "M6E01001532", "凱普森液體轉換管組KAPSAM FLUID TRANSFER TUBE SET"),
    ("單一品項", "M6NAN010089", "SOL-CARE safety needle(25G皮下針頭)"),
    ("單一品項", "M6NBS010010", "塑膠注射筒Syringe 3cc"),
    ("單一品項", "M6NBS010011", "塑膠注射筒Syringe 5cc"),
    ("單一品項", "M6NBS010012", "塑膠注射筒Syringe 10cc"),
    ("單一品項", "M6NBS010014", "塑膠注射筒Syringe 30cc"),
    ("單一品項", "M6NBS010043", "康德萊一次性使用無菌注射器-螺旋式空針 50 cc"),
    ("單一品項", "M6NCS010030", "塑膠注射筒Syringe 1cc"),
    ("單一品項", "M6W7ST10061", "康德樂無粉手術用手套(滅菌)-化療用 #6"),
    ("單一品項", "M6W7ST10062", "康德樂無粉手術用手套(滅菌)-化療用 #6.5"),
    ("單一品項", "M6W7ST10063", "康德樂無粉手術用手套(滅菌)-化療用 #7"),
    ("單一品項", "M6W7ST10064", "康德樂無粉手術用手套(滅菌)-化療用 #7.5"),
    ("單一品項", "M6W7ST10065", "康德樂無粉手術用手套(滅菌)-化療用 #8"),
    ("單一品項", "M6W7ST10072", "康德樂無粉手術用手套(滅菌)-化療用 #8.5"),
    ("單一品項", "M6CLPA20003", "LV10,1Day Infusor,10ml/h奶瓶"),
    ("單一品項", "M6CLPA20004", "LV5,2Day Infusor,5ml/h奶瓶"),
]

items_data_page2 = [
    (
        "調撥領用西藥",
        "庫存品",
        "CSTER03",
        "Disterile Water(支) 20ml/amp(Water for inj)",
    ),
    (
        "調撥領用西藥",
        "庫存品",
        "CDIST01",
        "Disterile Water(支) 20ml/amp(Water for inj)",
    ),
    (
        "調撥領用西藥",
        "庫存品",
        "CNS01",
        "0.9% Saline(支) 20ml/amp(Sodium Chloride)",
    ),
    (
        "調撥領用西藥",
        "庫存品",
        "CSALI08",
        "Sodium Chloride (小) 0.9%,100ml/軟袋(Saline Injection)",
    ),
    (
        "調撥領用西藥",
        "庫存品",
        "CSALI05",
        "0.9% Saline(小) 250ml/bag(Sodium Chloride),軟袋",
    ),
    (
        "調撥領用西藥",
        "庫存品",
        "CSALI02",
        "0.9% Sodium Chloride(中) 500ml/軟袋",
    ),
    (
        "調撥領用西藥",
        "庫存品",
        "CSALI10",
        "0.9% Sodium Chloride (大) 1000mL/軟袋",
    ),
    (
        "調撥領用西藥",
        "庫存品",
        "CGITO01",
        "5% Dextrose(小) 250ml/bag(Gitose)",
    ),
    (
        "調撥領用西藥",
        "庫存品",
        "CGITO04",
        "5% Dextrose(大) 500ml/bag(Gitose)",
    ),
    ("調撥領用西藥", "庫存品", "WKESP02", "克司博75%酒精液4000ml/瓶"),
    (
        "調撥領用西藥",
        "庫存品",
        "WANTIG03",
        "Antigerm抑平菌殺菌液(紅色洗手液)",
    ),
    (
        "調撥領用西藥",
        "庫存品",
        "CHAFO01",
        "Haforman Injection 500ml/bag(L-Ringer)",
    ),
]

items_data_page3 = [
    (
        "一般品項",
        "一般品",
        "VA100001161",
        "影印紙 A5/1箱10包(請領單位為包)",
    ),
    ("一般品項", "一般品", "VB071200002", "10號夾鍊袋"),
    ("一般品項", "一般品", "VB071200005", "7號夾鍊袋"),
    ("一般品項", "一般品", "VB225401002", "珍珠洗手液"),
    ("General", "一般品", "VB401304016", "細胞毒性藥物避光袋"),
    ("一般品項", "一般品", "VE9R22A0552", "化療藥品標籤貼紙(白底11.8*17.6cm)"),
]

items_data_page4 = [
    (
        "盤點撥補ZZ",
        "醫材庫存品",
        "VB401304111",
        "感染性垃圾袋-紅、特大(86*87，25個/折=1.14KG)",
    ),
    (
        "盤點撥補ZZ",
        "醫材庫存品",
        "VB401304113",
        "感染性垃圾袋-紅、特小(40*49，50個/折=0.424KG)",
    ),
    ("盤點撥補ZZ", "醫材庫存品", "VE9A29A1155", "基因毒性廢棄物標示貼紙(小)"),
]


# ==========================================
# 介面渲染邏輯
# ==========================================

if page == "📋 SOP 作業流程查檢":
  if role == "💊 調配藥師":
    st.title("🏥 藥劑科：化學藥物【調配室】作業流程")
    current_data = prep_data
    prefix = "prep"
  else:
    st.title("👨‍⚕️ 藥劑科：化療藥物【審核藥師】作業流程")
    current_data = audit_data
    prefix = "audit"

  st.markdown(f"目前身分：**{role}**，請點選工作項目開始執行。")

  task_options = list(current_data.keys())
  selected_task = st.selectbox(
      "📂 請選擇目前工作項目：", task_options, key=f"{prefix}_task_select"
  )

  st.divider()

  if current_data[selected_task].get("注意事項"):
    st.info(f"**⚠️ 注意事項：**\n\n{current_data[selected_task]['注意事項']}")

  st.subheader(f"📋 {selected_task} - 步驟清單")

  steps = current_data[selected_task]["步驟"]
  checked_count = 0

  for i, step in enumerate(steps):
    is_checked = st.checkbox(step, key=f"{prefix}_{selected_task}_step_{i}")
    if is_checked:
      checked_count += 1

  st.write("---")
  progress = int((checked_count / len(steps)) * 100) if len(steps) > 0 else 0
  st.progress(progress, text=f"此項目完成進度: {progress}%")

  if progress == 100:
    st.success(f"🎉 【{selected_task}】的所有步驟已完成！")

  if role == "💊 調配藥師":
    st.caption("📄 參考文件：化學藥物調配室作業規定 (GTBABC304)")
  else:
    st.caption("📄 參考文件：化療藥物審核藥師工作規定 (GTBABC)")

elif page == "📌 平日審核藥師工作事項":
  st.title("📌 審核藥師 工作 Checklist")
  st.markdown("請點開下方各項待辦分類進行勾選核對：")
  st.divider()

  with st.expander("☀️ 每日完成事項", expanded=True):
    st.checkbox("0. 星期一早上裝新的漏液體管子並漏液3次、1次100cc")
    st.caption(
        "Baxa轉接管組一個箱子、T型延長管與輸液管轉接頭在同一箱子，門外靠牆右側上方，裝好後須包parafilm"
    )
    st.checkbox("1. 關閉牆上UV燈(非生物操作台的室外一盞、室內一盞)")
    st.checkbox("2.打開審核電腦和刷藥物電腦、打開生物操作台兩台")
    st.checkbox("3.對磅秤按下break 看到ready字樣按下print")
    st.checkbox("4.打開his 登入打開發藥 多開一個給調配藥師")
    st.checkbox("5.審核藥物 ok後準備bag 漏液 備藥完丟pass box")
    st.caption(
        "↳標籤紙大小必須修剪，100cc剪四邊，250cc剪上下兩刀，門診有剪要加蓋兩個藥師章"
    )
    st.caption(":red[避光]、:red[冷藏]、:red[不可使用過濾器] 需紅筆圈選")
    st.checkbox("6. 登記壓差(審核藥師)", key="chk_d_1")
    st.checkbox(
        "a. 統計每日病人數於月曆 (含療程數量及當日標籤列印人數確認)", key="chk_d_2"
    )
    st.caption(
        "(0+0+0)門診 第一個0是延後配，例如早上配的隔日門診療程，"
        "第二個0是預配但門診沒有預配 ，第三個0是當日配門診"
    )
    st.caption(
        "(0+0+0)住院 第一個0是延後配，例如早上配的今早的QD(已過點)，第二個0是預配:如下午開明日早的QD，第三個0是當日的住院"
    )
    st.checkbox("b. 統計各時段處方量、登記於 Excel", key="chk_d_3")
    st.caption("↳ 步驟打開桌面捷徑115年化療各時段處方量統計")
    st.checkbox("c. 匯出當日工作量 Excel (另存新檔)", key="chk_d_4")
    st.caption(
        "↳"
        " 步驟"
        " HIS系統=>藥局管理=>共用服務=>報表=>化療業務量=>點選xls=>輸出"
        " Excel 並另存於=>每月所需=>工作量=>115年=>當月"
    )
    st.checkbox("d. 補充點滴", key="chk_d_5")
    st.checkbox("e. 倒垃圾", key="chk_d_6")
    st.checkbox("f. 關電腦、電子磅秤、漏液機、監視器螢幕", key="chk_d_7")
    st.checkbox("g. 撕新一層保潔墊、關傳送電腦/電燈、開紫消燈", key="chk_d_8")

  with st.expander("📅 每月完成事項 (電子檔 - 3號前交宛怡)"):
    st.checkbox("115年化療處方near miss.xls", key="chk_m_e_1")
    st.markdown(
        '<div class="custom-bold-caption">↳ 放在每月所需，家榮檔案夾也有副本</div>',
        unsafe_allow_html=True,
    )

    st.checkbox("115年化療各時段處方量統計.xls", key="chk_m_e_2")
    st.markdown(
        '<div class="custom-bold-caption">↳ 每天都在做，捷徑(shortcut)在桌面</div>',
        unsafe_allow_html=True,
    )

    st.checkbox(
        "11509化療調配支援紀錄表.pdf (紙本帶去臨床辦公室掃描)", key="chk_m_e_4"
    )

    st.checkbox("115年第四季(10-12)化療室統計資料.pdf", key="chk_m_e_5")
    st.markdown(
        '<div class="custom-bold-caption">↳ 家榮的檔案夾有可以編輯的部分</div>',
        unsafe_allow_html=True,
    )

    st.checkbox('1150901-1150931業務量.xls "當月"業務量', key="chk_m_e_3")
    st.markdown(
        '<div class="custom-bold-caption">↳ 最後一日用系統路徑：報表 ➔'
        " 化療業務量 ➔ 設定日期 1-30 或 31 撈出</div>",
        unsafe_allow_html=True,
    )

    st.checkbox("115年化療調劑總筆數.xls", key="chk_m_e_6")
    st.markdown(
        '<div class="custom-bold-caption">↳'
        ' 從上述「"當月"業務量」撈出資料<br>步驟：<br>1.選取excel所有標題列(包含"來源""調劑日期"等等...通常為第二or第三欄位全部)<br>2.點取上方'
        ' "資料(D)"<br>3.點取"更多篩選"<br>4.點選"標準篩選"<br>5.選取"來源" "=" "O" "和" "狀態"'
        ' "不包含" "DC"<br>6.貼 O 到門診<br>7.來源選 "I" 到住院，一樣不包含 DC</div>',
        unsafe_allow_html=True,
    )

  with st.expander("📄 每月完成事項 (紙本 - 月底最後一天交宛怡)"):
    st.checkbox("1. 溫濕度記錄表、壓差記錄表", key="chk_m_p_1")
    st.checkbox("2. 保養卡*2 (生物操作櫃*2、洗眼機、自動藥液分裝機)", key="chk_m_p_2")
    st.checkbox("3. 冰箱溫度異常警鳴測試表", key="chk_m_p_3")
    st.checkbox("4. 安全衛生自動檢查表", key="chk_m_p_4")
    st.checkbox("5. 交班本", key="chk_m_p_5")
    st.checkbox("6. 盤點表、盤點報告、大德捐 (最晚最後一週週五交出)", key="chk_m_p_6")
    st.checkbox("7. PCA 報廢單 (to 雅蓁)", key="chk_m_p_7")
    st.checkbox("8. (品質促進監測指標)落菌試驗結果", key="chk_m_p_8")
    st.markdown(
        '<div class="custom-bold-caption">↳ 步驟說明：<br>1. 打開 NOTES<br>2. 入口處<br>3.'
        " 承辦單位選：檢驗科<br>4. 點選「台中醫材滅菌抽檢結果」<br>5. 點兩下打開<br>6."
        " 找最近檢驗日期<br>7. 打開桌面：每月所需<br>8. 打開品質指標<br>9. 打開 115"
        " 年<br>10. 填入 66 就會出現 100%</div>",
        unsafe_allow_html=True,
    )

  with st.expander("🔄 每月例行公事"):
    st.checkbox("1. 處方箋、注射卡歸檔滿了箱交藥庫", key="chk_m_r_1")
    st.checkbox("2. 更新下個月需用表單", key="chk_m_r_2")
    st.checkbox("3. 每月完成 5S 及效期查核 (僅審核藥師執行)", key="chk_m_r_3")

elif page == "⚡ 週六單人流程核心":
  st.title("⚡ 週六單人流程核心")
  st.markdown("請依照步驟依序進行勾選核對：")
  st.divider()

  sat_steps = [
      "1 關閉牆上UV燈(非生物操作台的室外一盞、室內一盞)",
      "2 打開審核電腦和刷藥物電腦",
      "3 對磅秤按下break 看到ready字樣按下print",
      "4 打開his 登入打開發藥 多開一個給調配藥師",
      "5 審核藥物 ok後準備bag 漏液 備藥後打給4027請線上主管指派人員核對",
      (
          "6"
          " 通常最後一批會等到11:15左右入內開始調配在此之前須完成審核與雙人核對"
      ),
      "7 進入抽藥，清掃完畢可打給3850預約傳送時間",
      "8 發藥、封包、等傳送、登載每日業務報表",
      "9 拆漏液機管線到紅色袋子",
      "10拿下冰箱上的所有表單進行檢查登記",
      "11 收拾、關機關燈開UV燈簽退",
  ]

  checked_sat_count = 0

  for i, step in enumerate(sat_steps):
    if st.checkbox(step, key=f"perfect_sat_step_{i} "):
      checked_sat_count += 1

  st.write("---")
  sat_progress = int((checked_sat_count / len(sat_steps)) * 100)
  st.progress(sat_progress, text=f"流程核對進度: {sat_progress}%")

  if sat_progress == 100:
    st.success("🎉 週六單人流程核心步驟已全部核對完成！")

elif page == "📦 醫療物資請領清單":
  st.title("📦 醫療物資請領清單登記系統")
  st.write(
      "請在下方各分頁中勾選您需要請領的物品，系統將自動在下方產生完整清單。"
  )

  tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
      "盤點(庫存品)",
      "盤點(單一品項)",
      "藥品+點滴+酒精",
      "一般品項",
      "盤點撥補ZZ",
      "全部勾選總表",
      "📋 常用申請原因複製",
  ])

  def get_excel_download_button(df, filename_prefix):
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
      df.to_excel(writer, index=False, header=False, sheet_name="請領清單")
    excel_data = output.getvalue()
    return st.download_button(
        label="📥 下載此清單 Excel 檔",
        data=excel_data,
        file_name=f"請領清單_{filename_prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
        mime=(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ),
    )

  selected_records_p1 = []
  selected_records_p2 = []
  selected_records_p3 = []
  selected_records_p4 = []
  selected_records_p5 = []

  with tab1:
    st.subheader("📦 盤點撥補醫材 (庫存品) - 勾選區")
    st.info(
        "📌 **操作步驟流程說明：**\n\n"
        "庫存類表單 ➔ 常備盤點作業 ➔ 庫別輸入541 ➔ 中分類醫材 ➔ 選庫存品 ➔ 新增"
    )
    cols = st.columns(2)
    for i, (source, code, name) in enumerate(items_data_page1_stock):
      with cols[i % 2]:
        if st.checkbox(name, key=f"p1_stock_{i}"):
          selected_records_p1.append(("盤點撥補醫材", source, code, name))
    st.markdown("---")
    st.subheader("📋 盤點(庫存品)產生的清單")
    if selected_records_p1:
      df_p1 = pd.DataFrame(selected_records_p1)
      st.dataframe(df_p1, use_container_width=True, hide_index=True, height=500)
      get_excel_download_button(df_p1, "盤點_庫存品")
    else:
      st.info("👆 請在上方勾選項目。")

  with tab2:
    st.subheader("📦 盤點撥補醫材 (單一品項) - 勾選區")
    st.info(
        "📌 **操作步驟流程說明：**\n\n"
        "庫存類表單 ➔ 常備盤點作業 ➔ 庫別輸入541 ➔ 中分類醫材 ➔ 選單一品項 ➔ 新增"
    )
    cols = st.columns(2)
    for i, (source, code, name) in enumerate(items_data_page1_single):
      with cols[i % 2]:
        if st.checkbox(name, key=f"p1_single_{i}"):
          selected_records_p2.append(("盤點撥補醫材", source, code, name))
    st.markdown("---")
    st.subheader("📋 盤點(單一品項)產生的清單")
    if selected_records_p2:
      df_p2 = pd.DataFrame(selected_records_p2)
      st.dataframe(df_p2, use_container_width=True, hide_index=True, height=500)
      get_excel_download_button(df_p2, "盤點_單一品項")
    else:
      st.info("👆 請在上方勾選項目。")

  with tab3:
    st.subheader("💊 藥品+點滴+酒精 - 勾選區")
    st.info(
        "📌 **操作步驟流程說明：**\n\n"
        "庫存類表單 ➔ 調撥領用申請 ➔ 中分類西藥 ➔ 發料庫441 ➔ 請領庫541 ➔ 分機4035 ➔ 新增"
    )
    cols = st.columns(2)
    for i, (col1_val, col2_val, code, name) in enumerate(items_data_page2):
      with cols[i % 2]:
        if st.checkbox(name, key=f"p2_item_{i}"):
          selected_records_p3.append((col1_val, col2_val, code, name))
    st.markdown("---")
    st.subheader("📋 藥品+點滴+酒精產生的清單")
    if selected_records_p3:
      df_p3 = pd.DataFrame(selected_records_p3)
      st.dataframe(df_p3, use_container_width=True, hide_index=True, height=500)
      get_excel_download_button(df_p3, "藥品_點滴_酒精")
    else:
      st.info("👆 請在上方勾選項目。")

  with tab4:
    st.subheader("📄 一般品項 - 勾選區")
    st.info(
        "📌 **操作步驟流程說明：**\n\n"
        "庫存類表單 ➔ 一般品項申請 ➔ 建立 ➔ 庫別541選化療室 ➔ 分機填4035 ➔ 新增"
    )
    cols = st.columns(2)
    for i, (col1_val, col2_val, code, name) in enumerate(items_data_page3):
      with cols[i % 2]:
        if st.checkbox(name, key=f"p3_item_{i}"):
          selected_records_p4.append((col1_val, col2_val, code, name))
    st.markdown("---")
    st.subheader("📋 一般品項產生的清單")
    if selected_records_p4:
      df_p4 = pd.DataFrame(selected_records_p4)
      st.dataframe(df_p4, use_container_width=True, hide_index=True, height=500)
      get_excel_download_button(df_p4, "一般品項")
    else:
      st.info("👆 請在上方勾選項目。")

  with tab5:
    st.subheader("🗑️ 盤點撥補ZZ - 勾選區")
    st.info(
        "📌 **操作步驟流程說明：**\n\n"
        "庫存類表單 ➔ 常備盤點作業 ➔ 搜尋更多 ➔ Z-Z ➔ 庫別輸入541"
    )
    cols = st.columns(2)
    for i, (col1_val, col2_val, code, name) in enumerate(items_data_page4):
      with cols[i % 2]:
        if st.checkbox(name, key=f"p4_item_{i}"):
          selected_records_p5.append((col1_val, col2_val, code, name))
    st.markdown("---")
    st.subheader("📋 盤點撥補ZZ產生的清單")
    if selected_records_p5:
      df_p5 = pd.DataFrame(selected_records_p5)
      st.dataframe(df_p5, use_container_width=True, hide_index=True, height=500)
      get_excel_download_button(df_p5, "盤點撥補ZZ")
    else:
      st.info("👆 請在上方勾選項目。")

  with tab6:
    st.subheader("📊 全部勾選項目總表")
    st.markdown("此分頁會自動加總並顯示您在前五個分頁中所勾選的所有項目：")
    all_selected_records = (
        selected_records_p1
        + selected_records_p2
        + selected_records_p3
        + selected_records_p4
        + selected_records_p5
    )
    if all_selected_records:
      df_all = pd.DataFrame(all_selected_records)
      st.dataframe(df_all, use_container_width=True, hide_index=True, height=600)
      get_excel_download_button(df_all, "全部勾選總表")
    else:
      st.info("👆 目前尚未在任何分頁中勾選項目，請先至前五個分頁進行勾選。")

  with tab7:
    st.subheader("📋 常用申請原因 / 複製區")
    render_left_copy_box("因化療作業原因所需 ，申請調撥領用", key_prefix="p_reason")

# ==========================================
# 新增功能單元：化療藥緊急請領
# ==========================================
elif page == "💊 化療藥緊急請領":
  st.title("💊 緊急請領當日上單")
  st.markdown("請勾選需要申請調撥的藥品（選項顯示格式為：**儲位 + 英文名稱**）：")
  st.divider()

  selected_chemo_items = []
  cols = st.columns(2)

  for i, (loc, code, cn_name, generic_name, en_name, spec) in enumerate(
      chemo_transfer_items
  ):
    loc_str = loc.strip() if loc.strip() else "無儲位"
    checkbox_label = f"{loc_str} {en_name}"

    with cols[i % 2]:
      if st.checkbox(checkbox_label, key=f"chemo_trans_chk_{i}"):
        selected_chemo_items.append({
            "料號": code,
            "英文名稱": en_name,
            "規格": spec,
            "中文名稱": cn_name,
        })

  st.markdown("---")
  st.info(
      "📌 **操作步驟流程說明：**\n\n"
      "庫存類表單 ➔ 調撥領用申請 ➔ 中分類西藥 ➔ 發料庫441 ➔ 請領庫541 ➔ 分機4035 ➔ 新增"
  )

  def reset_chemo_selection():
    for idx in range(len(chemo_transfer_items)):
      st.session_state[f"chemo_trans_chk_{idx}"] = False

  col_title, col_reset = st.columns([3, 1])
  with col_title:
    st.subheader("📋 已勾選藥品清單")
  with col_reset:
    st.button("🔄 一鍵重製", on_click=reset_chemo_selection, use_container_width=True)

  if selected_chemo_items:
    # 1. 顯示勾選完的清單：僅顯示 [料號, 英文名稱, 規格]，不含儲位
    df_chemo_selected = pd.DataFrame(selected_chemo_items)[
        ["料號", "英文名稱", "規格"]
    ]
    st.dataframe(df_chemo_selected, use_container_width=True, hide_index=True)

    # 2. 產生申請文字
    # 格式：因化療作業原因所需 ，申請調撥領用 + 第一中文名稱 + 第二英文名稱 + 第三規格 + 四個空白鍵 + vial
    item_strings = [
        f"{item['中文名稱']} {item['英文名稱']} {item['規格']}    vial"
        for item in selected_chemo_items
    ]
    generated_reason_text = (
        f"因化療作業原因所需 ，申請調撥領用 {'、'.join(item_strings)}"
    )

    st.subheader("📝 自動產生申請原因文字")
    render_left_copy_box(generated_reason_text, key_prefix="chemo_reason")
  else:
    st.info("👆 請在上方勾選需要調撥領用的藥品項目。")

# 5. 多團隊照會清單
elif page == "📑 多團隊照會清單":
  st.title("📋 多團隊照會清單產生器")
  st.markdown(
      "請輸入病歷號後三碼，選擇照會範本，並依據欄位提示路徑貼上資料後下載 Excel"
      " 或 Word！"
  )
  st.divider()

  chart_no_suffix = st.text_input(
      "🔑 請輸入病歷號【後三碼】：", max_chars=3, placeholder="例如：123", key="consult_chart_no"
  )

  consult_templates = {
      "1. 營養不良範本": (
          "病人經診斷為Recurrence mouth flood"
          " rypT4aN2cM0, stage IVB，且於2024/02/02用Cetuximab治療。\n"
          "病人於2024/02/05追蹤時反映食慾不振：G3：嚴重體重喪失或營養不良，需管道餵食或施打...，Cetuximab：Decrease"
          " in appetite (27% )。\n"
          "2/5開立自費胺基酸補充Alanyl Glutamine 20gm/100mL/bot"
          " (Dipeptiven)自費胺基酸補充，續觀察。"
      ),
      "2. 白血球低下範本": (
          "病人經診斷為D-colon cancer, with mesentery, paraaortic and"
          " interaortocaval spaces, and bilateral common iliac chains,"
          " pT4N2bM1c, stage"
          " IV，且於2024/02/01用Avastin、Irino、Fluorouracil治療，病人於2024/02/16追蹤時發現有白血球低下(WBC:1.28*10^3/uL)的症狀，醫師評估後懷疑為藥品所造成之不良反應，故使用Lenograstim"
          " 250ug ST SC(2024/2/16-2/17)治療並持續追蹤，2024/2/19的Lab"
          " data:WBC：7.9*10^3/uL，不良反應症狀消失。"
      ),
      "3. 血小板低下範本": (
          "病人經診斷為Bladder"
          " cancer，cT3bN3M1 stage IV，且於2024/07/01用Paclitaxel治療，病人於2024/07/16追蹤時發現有血小板低下[G3：25000-50000/mm3]的症狀，醫師評估後懷疑為藥品所造成之不良反應，故輸血LPRBC"
          " 2units (2024/07/16)治療,2024/07/22的Lab"
          " data:PLT:397*10^3/uL不良反應症狀消失。\n依據Micromedex，Paclitaxel：thrombocytopenia"
          " , Any grade (4% to 68% )"
      ),
      "4. 掉髮範本": (
          "病人經診斷為Endometrioid adenocarcinoma,Ovary, bilateral,pT2aN0.stage"
          " IIa，且於2024/01/30-31用Paclitaxel、Carboplatin治療。病人於2024/2/27追蹤時反映主訴掉髮[G3：全身體毛掉落]。依據Micromedex，Paclitaxel:"
          " Alopecia (55% to 96% )、CarboplatinAlopecia (2% to"
          " 50% )，續觀。"
      ),
      "5. 感覺神經異常範本": (
          "病患因診斷有R`t high grade serous ovarian carcinoma，112.12.08右側人工血管放置，並於當日接受第一次化學藥物治療，醫囑方案：Paciltaxel(175mg/m2)+Carboplatin(AUC"
          " 5)，當次完成治療出院返家後，病患開始出現虛弱、食慾差與明顯四肢麻木現象。113.01.08返回門診追蹤時與醫師告知，醫師評估後考量為藥物之不良反應，採支持療法，協助會診中醫，與家屬討論後決議採中醫合併療法，1/8接受第二次化學藥物治療、1/9病患完成治療療程，因無出現不良反應，醫囑安排出院，門診追蹤。\n\n依據現用藥物仿單，神經毒性不良反應發生率如下：\nPaclitaxel：peripheral"
          " neuropathy (42% to 70%; grades 3/4: ≤7%)\nCarboplatin：peripheral"
          " neuropathy (4% to"
          " 6%)\n→其中特別針對Paclitaxel神經毒性的發生率與嗜中性白血球減少症的嚴重程度與劑量相關，建議如發生嚴重嗜中性白血球減少症(<0.5x109"
          " cells/L)或嚴重週邊神經炎的患者必須在接續的療程降低20%的劑量。"
      ),
      "6. 白血球&血色素&血小板低下範本": (
          "病人經診斷為 Ph+ acute lymphoblastic leukemia, BCR-ABL p190(+) CR，且於2024/2/21-23用"
          " Methotrexate、Cytarabine治療，病人於2024/2/28追蹤時發現有白血球低下(WBC:0.74*10^3/uL)血色素低下(HGB:7.0"
          " g/dl)、血小板低下(PLT:92*10^3/uL)的症狀，醫師評估後懷疑為藥品所造成之不良反應，故使用Lenograstim 250ug QD"
          " SC(2024/2/28-3/5)治療與輸血並持續追蹤，2024/3/5的Lab"
          " data:WBC：4.13*10^3/uL、HGB:9.1 g/dl，2024/3/11"
          " PLT:198*10^3/uL不良反應症狀消失"
      ),
      "7. 血色素低下範本": (
          "病人經診斷為 Cervical cancer stage I，用Weekly cisplatin 40mg/m2"
          " 治療，病人於2024/04/08追蹤時發現有血紅素過低(HGB:9.1g/dL)的症狀，醫師評估後懷疑為cisplatin產生之症狀，因藥物可能產生輕微骨髓抑制，且通常在停止治療後可逆，故建議添加B12，鐵劑等症狀緩解藥物，2024/04/09的Lab"
          " data:HGB:7.5g/dL，續觀。"
      ),
      "8. ANC低下範本": (
          "病人經診斷為Gastric cancer with Serosa invasion，且於2024/6/19用Nivo"
          " FOLFOX+IP regimen: Nivolumab、Oxaliplatin、Fluorouracil、Paclitaxel治療，病人於2024/07/05追蹤時發現有ANC低下(ANC:154/uL)的症狀，醫師評估後懷疑為藥品所造成之不良反應，故使用Lenograstim"
          " 250ug ST SC(2024/07/05-07)治療並持續追蹤，2024/7/12的Lab data:ANC"
          " 3007/uL，不良反應症狀消失。"
      ),
      "9. 口腔炎&血小板低下範本": (
          "病人經診斷為Nasopharyngeal carcinoma cT4N0M0, stageIVA (EVB-DNA:91"
          " IU/ml)，實行Weekly CDDP治療計畫，且於2024/07/02用Cisplatin治療。病人於2024/07/22追蹤時反映口腔炎[G3:嚴重疼痛,"
          " 影響經口吞食]、血小板低下[G3：25000-50000/mm3](PLT:48*10^3/uL)的症狀。醫師評估後懷疑為藥品所造成之不良反應，故開立Megestrol"
          " Oral Suspension 40mg/mL,120mL/bot (Megest) 10ml QD PO與Bfluid"
          " 1000mL/bag (Glucose 75gm & Amino acid 30gm & Total nitrogen"
          " 4.7gm/bag) 1000ml QD IVD,與Smoflipid 20% (250mL/btl), Nephrosteril"
          " 7% 治療，並鼻胃管灌食 NG diet 1600 Kcal/day。於2024/07/25輸血L-PRBC，續觀。\n開立Betamethasone"
          " 乳膏 0.06% 5gm/tube (Rinderon-V)用於neck radiation dermatitisNystatin 水劑"
          " 2.4MU/24mL/bot、Neomycin 250 mg/cap與Morphine 15mg/tab混合後漱口使用於口腔黏膜炎，續觀。"
      ),
      "10. 口腔炎範本": (
          "病人經診斷為Left tongue cancer cT3N2cM0 stageIVA  s/p pT4aN2cM0"
          " stageIVA，實行Weekly CDDP治療計畫，於2024/6/28施打 Cisplatin，於2024/7/24追蹤時仍反映口腔黏膜炎[G3：重度疼痛；不可吃]的症狀。醫師評估後懷疑為藥品所造成之不良反应，故繼續使用止痛藥物Morphine"
          " 15mg 1.5 tab PO"
          " Q6H、口腔止痛漱口水，並放置鼻胃管灌食NG diet 1800"
          " Kcal/day，衛教病人加強口腔衛生(舌苔多)，仍延後第6次化學治療(鉑金)並持續追蹤。"
      ),
      "11. 血小板低下範本(2)": (
          "病人經診斷為Nasopharyngeal carcinoma cT4N0M0, stageIVA (EVB-DNA:91"
          " IU/ml)，於2024/06/05用Cisplatin 50mg/50mL/vial(Kemoplat) 74mg IVD"
          " ST治療，病人於2024/05//20追蹤時發現有血小板低下[G4：＜"
          " 25000/mm3](PLT:5*10^3/uL)的症狀，醫師評估後懷疑為藥品所造成之不良反應，故輸血LRPRBC 2U and LRPh"
          " 2U(2024/05/20)治療，2024/05/24的Lab data:PLT：58*10^3/uL，不良反應症狀減輕，2024/05/27再次發生血小板低下[G4：＜"
          " 25000/mm3](PLT:11*10^3/uL)，輸血治療LRP"
          " 2U(2024/05/27-28)並持續追蹤。\n依據Micromedex，Decitabine：thrombocytopenia"
          " (27% to 89%; grades 3/4: 85%)"
      ),
      "12. 呼吸困難範本": (
          "病人經診斷為Recurrent buccogingival cancer rcT4N0M0，於2024/05/02-2024/05/04使用"
          " Cetuximab 100mg/20mL/vial(Erbitux) 771mg IVD ST + Cisplatin"
          " 50mg/50mL/vial(Kemoplat) 77 mg IVD ST + Fluorouracil"
          " 1000mg/20mL/vial(5-Fu) 1928mg IVD ST+QD治療。病人於2024/05/06住院觀察時發生咳嗽[G3:嚴重症狀;日常生活活動(ADL)受限]、呼吸困難[G4:危及生命，需緊急介入治療]等狀況，醫師評估後懷疑為化療藥品引起之不良反應(Cetuximab:Dyspnea"
          " (Colorectal cancer, 49% ))，使用氧氣面罩治療，CXR檢查結果顯示RLL浸潤，給予Tapimycin"
          " 4500mg Q8H IVD治療，後個案簽囑DNR並於2024/05/06下午出院返家。"
      ),
  }

  selected_template_key = st.selectbox(
      "📂 請選擇需要的照會範本：", list(consult_templates.keys())
  )

  st.subheader("📝 資料填寫與貼上區")
  st.markdown("請依照各欄位提示的操作路徑，將對應資料貼至下方：")

  edited_template = st.text_area(
      "1. 我是範本我是範本",
      value=consult_templates[selected_template_key],
      height=150,
  )
  input_subjective = st.text_area(
      (
          "2. 請貼上歷次看診之主觀與客觀描述 (我是此次照會對象)\n"
          "📌【操作路徑】：彙整病例 ➔ 歷次看診 ➔ 最接近一次 ➔ 主客觀"
      ),
      placeholder="在此處貼上主觀與客觀描述...",
      height=100,
      key="consult_subjective",
  )
  input_chemo_drug = st.text_area(
      (
          "3. 請貼上該次化療藥物清單 (我是此次照會對象)\n"
          "📌【操作路徑】：彙整病例 ➔ 化療 ➔ 該次處方明細 ➔ 下方複製貼上"
      ),
      placeholder="在此處貼上化療藥物清單...",
      height=100,
      key="consult_chemo_drug",
  )
  input_lab_report = st.text_area(
      (
          "4. 請貼上該次血液or檢驗相關報告 (我是此次照會對象)\n"
          "📌【操作路徑】：彙整病例 ➔ 檢驗 ➔ 最近兩期血液血球檢查打勾 ➔ 複製到剪貼簿"
      ),
      placeholder="在此處貼上檢驗報告...",
      height=100,
      key="consult_lab_report",
  )
  input_inpatient_med = st.text_area(
      "5. 請貼上該區間住院用藥 (我是此次照會對象)(用藥有重複重疊是因為區間多天使用)",
      placeholder="在此處貼上住院用藥...",
      height=100,
      key="consult_inpatient_med",
  )

  suffix_str = chart_no_suffix if chart_no_suffix else "未填"

  if not chart_no_suffix:
    st.warning("💡 提醒：您尚未輸入病歷號後三碼，檔名將以「未填」代替。")

  st.divider()

  df_consult = pd.DataFrame({
      "病歷號後三碼": [suffix_str],
      "選定範本項目": [selected_template_key],
      "1. 我是範本我是範本": [edited_template],
      (
          "2. 請貼上歷次看診之主觀與客觀描述 (我是此次照會對象) "
          "[路徑: 彙整病例->歷次看診->最接近一次->主客觀]"
      ): [input_subjective],
      (
          "3. 請貼上該次化療藥物清單 (我是此次照會對象) "
          "[路徑: 彙整病例->化療->該次處方明細->下方複製貼上]"
      ): [input_chemo_drug],
      (
          "4. 請貼上該次血液or檢驗相關報告 (我是此次照會對象) "
          "[路徑: 彙整病例->檢驗->最近兩期血液血球檢查打勾->複製到剪貼簿]"
      ): [input_lab_report],
      "5. 請貼上該區間住院用藥 (我是此次照會對象)(用藥有重複重疊是因為區間多天使用)": [
          input_inpatient_med
      ],
  })

  st.dataframe(df_consult, use_container_width=True, hide_index=True)

  excel_output = BytesIO()
  with pd.ExcelWriter(excel_output, engine="openpyxl") as writer:
    df_consult.to_excel(writer, index=False, sheet_name="多團隊照會清單")
  excel_data = excel_output.getvalue()

  st.download_button(
      label=f"📥 下載 Excel 照會檔 ({suffix_str}.xlsx)",
      data=excel_data,
      file_name=f"{suffix_str}.xlsx",
      mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
      type="primary",
  )

  include_ai_prompt_in_docx = st.checkbox(
      "🤖 在匯出的 Word (.docx) 最前方自動寫入 AI 任務指令（上傳 NotebookLM 免重打說明）",
      value=True,
  )

  if HAS_DOCX:
    doc = Document()
    doc.add_heading(f"多團隊照會清單 (病歷號末三碼: {suffix_str})", level=1)
    doc.add_paragraph(f"選定範本項目: {selected_template_key}")

    if include_ai_prompt_in_docx:
      doc.add_heading("【AI 執行指令 — 讀取本檔後請直接依此任務產出】", level=2)
      ai_instruction_text = (
          "請擔任臨床藥事照會撰寫助手，依據本文件中的「1. 範本」作為寫作風格、"
          "段落節奏與呈現邏輯的模仿對象，並使用下方「2～5」的新病人資料撰寫「本次照會內容草稿」。\n\n"
          "【資料使用與對應原則】\n"
          "• 1. 範本：僅供模仿語氣、結構與不良反應／臨床處置的敘述方式，嚴禁將範本中的舊病人診斷、舊日期、舊數值或舊處置誤植為新病人資料。\n"
          "• 2. 歷次看診之主觀與客觀描述：作為病人病程背景、主訴與客觀評估依據。\n"
          "• 3. 該次化療藥物清單：作為化療／抗癌療程與用藥時間線依據。\n"
          "• 4. 該次血液或檢驗相關報告：作為血球或相關檢驗數值佐證（請核對檢驗日期與數值單位）。\n"
          "• 5. 該區間住院用藥：作為支持性治療、症狀處置或併用藥物參考（多天區間若有重複重疊紀錄，請協助彙整去重或依時間脈絡呈現）。\n\n"
          "【嚴格限制與輸出格式】\n"
          "• 所有事實、日期、藥名、劑量、檢驗值與處置皆須嚴格忠於本檔提供之內容，不得自行推測或虛構；若某項資訊空白或不足，請以「[待補]」標示。\n"
          "• 請先輸出「本次照會內容草稿」，若有缺漏或需留意之處，再於文末以簡短條列補充。"
      )
      doc.add_paragraph(ai_instruction_text)

    doc.add_heading("1. 我是範本我是範本", level=2)
    doc.add_paragraph(edited_template if edited_template else "（無內容）")

    doc.add_heading(
        "2. 請貼上歷次看診之主觀與客觀描述 (我是此次照會對象)\n[路徑:"
        " 彙整病例->歷次看診->最接近一次->主客觀]",
        level=2,
    )
    doc.add_paragraph(input_subjective if input_subjective else "（無內容）")

    doc.add_heading(
        "3. 請貼上該次化療藥物清單 (我是此次照會對象)\n[路徑:"
        " 彙整病例->化療->該次處方明細->下方複製貼上]",
        level=2,
    )
    doc.add_paragraph(input_chemo_drug if input_chemo_drug else "（無內容）")

    doc.add_heading(
        "4. 請貼上該次血液or檢驗相關報告 (我是此次照會對象)\n[路徑:"
        " 彙整病例->檢驗->最近兩期血液血球檢查打勾->複製到剪貼簿]",
        level=2,
    )
    doc.add_paragraph(input_lab_report if input_lab_report else "（無內容）")

    doc.add_heading(
        "5. 請貼上該區間住院用藥"
        " (我是此次照會對象)(用藥有重複重疊是因為區間多天使用)",
        level=2,
    )
    doc.add_paragraph(input_inpatient_med if input_inpatient_med else "（無內容）")

    word_output = BytesIO()
    doc.save(word_output)
    word_data = word_output.getvalue()

    st.download_button(
        label=f"📥 下載 Word 照會檔 ({suffix_str}.docx)",
        data=word_data,
        file_name=f"{suffix_str}.docx",
        mime=(
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ),
    )
  else:
    st.info(
        "💡 提示：若需下載 Word 檔，請在 requirements.txt 中新增 python-docx"
    )

  def reset_consult_form():
    st.session_state["consult_chart_no"] = ""
    st.session_state["consult_subjective"] = ""
    st.session_state["consult_chemo_drug"] = ""
    st.session_state["consult_lab_report"] = ""
    st.session_state["consult_inpatient_med"] = ""

  st.button("🔄 一鍵重置", on_click=reset_consult_form, key="btn_reset_consult")

  st.divider()
  st.subheader("📋 NotebookLM 提示詞（上傳檔案後直接貼上送出）")
  render_left_copy_box("請以範本的語氣和口吻 去編寫此次ADR照會 套用我給的資料", key_prefix="adr_prompt")
