import json
import streamlit as st
import pandas as pd
import plotly.express as px

# إعدادات الصفحة
st.set_page_config(
    page_title="Syria DTM - Arrivals from Lebanon (R25)",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# تنسيق CSS مخصص لبطاقات KPIs والاستنتاجات
st.markdown("""
<style>
    div[data-testid="stMetric"] {
        background-color: #1e293b;
        border: 1px solid #334155;
        padding: 16px 20px;
        border-radius: 10px;
        border-left: 5px solid #38bdf8;
    }
    .insight-box {
        background-color: #0f172a;
        border: 1px solid #334155;
        border-left: 5px solid #10b981;
        padding: 15px 20px;
        border-radius: 8px;
        margin-bottom: 15px;
    }
    .insight-title {
        color: #38bdf8;
        font-weight: bold;
        font-size: 1.05rem;
        margin-bottom: 8px;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    df = pd.read_csv("DTM SYRIA - EMT - Arrivals from Lebanon R25 - 17.11.2026.csv")
    df.columns = df.columns.str.strip()
    
    num_cols = [
        'Total number of Lebanese currently sleeping here',
        'Total number of Syrian currently sleeping here',
        'Total number of individual  currently sleeping here',
        '# Male (Lebanese nationals)', '# Female (Lebanese nationals)',
        '# Boys (Lebanese nationals)', '# girls (Lebanese nationals)',
        '# Male (Syrian nationals)', '# Female (Syrian nationals)',
        '# Boys (Syrian nationals)', '# girls (Syrian nationals)'
    ]
    for col in num_cols:
        df[col] = df[col].astype(str).str.strip().replace({'-': '0', '': '0', 'nan': '0'}).str.replace(',', '')
        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
        
    df['1st Priority Need'] = df['1st Priority Need'].astype(str).str.strip()
    df['Income_Suff_Clean'] = df['Based on your knowledge, Is this income sufficient to cover arrivals from Lebanon basic needs?'].fillna('Not Working / N/A').str.strip()
    
    with open("syria_governorates.geojson", "r", encoding="utf-8") as f:
        geojson = json.load(f)
        
    return df, geojson

df, syria_geojson = load_data()

# ==================== الشريط الجانبي (الفلاتر المتدرجة) ====================
st.sidebar.title("🎛️ لوحة التحكم والفلاتر")
st.sidebar.markdown("استخدم الفلاتر لتخصيص التحليل على مستوى المحافظات والمناطق:")

# 1. فلتر المحافظة
all_govs = sorted(df['Governorate'].unique())
selected_govs = st.sidebar.multiselect("1️⃣ المحافظة (Governorate):", options=all_govs, default=all_govs)

# 2. فلتر المنطقة (يتحدث تلقائياً حسب المحافظات المختارة)
available_districts = sorted(df[df['Governorate'].isin(selected_govs)]['District'].unique())
selected_districts = st.sidebar.multiselect("2️⃣ المنطقة (District):", options=available_districts, default=available_districts)

# 3. فلتر الاحتياج الأول
all_needs = sorted(df['1st Priority Need'].unique())
selected_needs = st.sidebar.multiselect("3️⃣ الاحتياج الأول (1st Priority Need):", options=all_needs, default=all_needs)

# 4. فلتر كفاية الدخل
all_suff = sorted(df['Income_Suff_Clean'].unique())
selected_suff = st.sidebar.multiselect("4️⃣ كفاية الدخل (Income Sufficiency):", options=all_suff, default=all_suff)

# تطبيق الفلاتر
filtered_df = df[
    (df['Governorate'].isin(selected_govs)) &
    (df['District'].isin(selected_districts)) &
    (df['1st Priority Need'].isin(selected_needs)) &
    (df['Income_Suff_Clean'].isin(selected_suff))
]

# ==================== الترويسة الرئيسية ====================
st.title("🗺️ لوحة تتبع وتحليل الوافدين من لبنان إلى سوريا (DTM - الجولة 25)")
st.markdown("**تقييم الطوارئ (EMT)** | بيانات شاملة للتركيبة السكانية، الاحتياجات الإنسانية، وسبل العيش عبر المحافظات السورية.")

if filtered_df.empty:
    st.warning("⚠️ لا توجد بيانات مطابقة للفلاتر المختارة. يرجى تعديل خيارات التصفية من القائمة الجانبية.")
    st.stop()

# ==================== 1. بطاقات المؤشرات الرئيسية (KPIs) ====================
total_ind = filtered_df['Total number of individual  currently sleeping here'].sum()
total_syr = filtered_df['Total number of Syrian currently sleeping here'].sum()
total_leb = filtered_df['Total number of Lebanese currently sleeping here'].sum()
total_locs = len(filtered_df)
total_govs = filtered_df['Governorate'].nunique()

total_children = (
    filtered_df['# Boys (Syrian nationals)'].sum() + filtered_df['# girls (Syrian nationals)'].sum() +
    filtered_df['# Boys (Lebanese nationals)'].sum() + filtered_df['# girls (Lebanese nationals)'].sum()
)
children_pct = (total_children / total_ind * 100) if total_ind > 0 else 0

risk_locs = (filtered_df['Do returnees facing any  problems or risks?'].str.strip() == 'Yes').sum()
risk_pct = (risk_locs / total_locs * 100) if total_locs > 0 else 0

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("👥 إجمالي الوافدين", f"{total_ind:,}", f"{total_locs:,} موقع تقييمي")
k2.metric("🇸🇾 المواطنون السوريون", f"{total_syr:,}", f"{(total_syr/total_ind*100) if total_ind else 0:.1f}%")
k3.metric("🇱🇧 المواطنون اللبنانيون", f"{total_leb:,}", f"{(total_leb/total_ind*100) if total_ind else 0:.2f}%")
k4.metric("🧒 الأطفال (<18 عاماً)", f"{total_children:,}", f"{children_pct:.1f}% من الإجمالي")
k5.metric("⚠️ مواقع تواجه مخاطر", f"{risk_locs:,}", f"{risk_pct:.1f}% من المواقع", delta_color="inverse")

# ==================== 2. الاستنتاجات الذكية الديناميكية (Key Insights) ====================
top_gov_row = filtered_df.groupby('Governorate')['Total number of individual  currently sleeping here'].sum().sort_values(ascending=False)
top_gov_name = top_gov_row.index[0]
top_gov_val = top_gov_row.iloc[0]
top_gov_share = (top_gov_val / total_ind * 100) if total_ind else 0

top_need_series = filtered_df['1st Priority Need'].value_counts()
top_need_name = top_need_series.index[0]
top_need_locs = top_need_series.iloc[0]
top_need_share = (top_need_locs / total_locs * 100) if total_locs else 0

working_df = filtered_df[filtered_df['Do those arriving from Lebanon work?'].str.strip() == 'Yes']
not_suff_locs = (working_df['Income_Suff_Clean'] == 'Not sufficient at all').sum()
not_suff_share = (not_suff_locs / len(working_df) * 100) if len(working_df) > 0 else 0

st.markdown(f"""
<div class="insight-box">
    <div class="insight-title">💡 أبرز الاستنتاجات الفورية (Key Insights) للنطاق المحدد:</div>
    <ul>
        <li><b>التركز الجغرافي:</b> تتصدر محافظة <b>{top_gov_name}</b> قائمة الاستقبال بـ <b>{top_gov_val:,} فرداً</b> (ما يعادل <b>{top_gov_share:.1f}%</b> من إجمالي الوافدين في النطاق المحدد عبر <b>{total_govs}</b> محافظات).</li>
        <li><b>الأولوية الإنسانية القصوى:</b> يمثل <b>"{top_need_name}"</b> الاحتياج الأول في <b>{top_need_locs:,} موقعاً</b> (بنسبة <b>{top_need_share:.1f}%</b> من المواقع المقيمة).</li>
        <li><b>التركيبة الديموغرافية الهشة:</b> يشكل الأطفال دون 18 عاماً نسبة <b>{children_pct:.1f}%</b> (<b>{total_children:,} طفلاً</b>)، مما يضاعف الحاجة لخدمات التعليم وحماية الطفل.</li>
        <li><b>فجوة سبل العيش:</b> يعمل الوافدون في <b>{len(working_df):,} موقعاً</b>، إلا أن الدخل <b>غير كافٍ على الإطلاق</b> لتغطية الاحتياجات الأساسية في <b>{not_suff_share:.1f}%</b> من تلك المواقع.</li>
    </ul>
</div>
""", unsafe_allow_html=True)

# ==================== 3. الخريطة الرسمية وترتيب المحافظات ====================
col_map, col_bar = st.columns([1.35, 1])

map_df = filtered_df.groupby(['Governorate', 'Governorate Pcode'], as_index=False).agg(
    Total_Individuals=('Total number of individual  currently sleeping here', 'sum'),
    Locations=('Location', 'count'),
    Syrians=('Total number of Syrian currently sleeping here', 'sum'),
    Lebanese=('Total number of Lebanese currently sleeping here', 'sum')
)

with col_map:
    st.subheader("📍 التوزع الجغرافي على خريطة سوريا الرسمية")
    fig_map = px.choropleth_mapbox(
        map_df,
        geojson=syria_geojson,
        locations="Governorate Pcode",
        featureidkey="properties.ADM1_PCODE",
        color="Total_Individuals",
        hover_name="Governorate",
        hover_data={
            "Total_Individuals": ":,",
            "Locations": True,
            "Syrians": ":,",
            "Lebanese": ":,",
            "Governorate Pcode": False
        },
        color_continuous_scale="YlOrRd",
        mapbox_style="carto-darkmatter",
        zoom=5.7,
        center={"lat": 34.85, "lon": 38.6},
        opacity=0.85,
        labels={"Total_Individuals": "عدد الأفراد"}
    )
    fig_map.update_layout(margin={"r": 0, "t": 0, "l": 0, "b": 0}, height=460)
    st.plotly_chart(fig_map, use_container_width=True)

with col_bar:
    st.subheader("📊 المحافظات الأكثر استقبالاً")
    gov_sorted = map_df.sort_values(by="Total_Individuals", ascending=True)
    fig_gov = px.bar(
        gov_sorted,
        x="Total_Individuals",
        y="Governorate",
        orientation="h",
        text_auto=",",
        color="Total_Individuals",
        color_continuous_scale="Blues",
        labels={"Total_Individuals": "إجمالي الوافدين", "Governorate": "المحافظة"}
    )
    fig_gov.update_layout(showlegend=False, coloraxis_showscale=False, height=460, margin={"r": 10, "t": 10, "l": 10, "b": 10})
    st.plotly_chart(fig_gov, use_container_width=True)

st.divider()

# ==================== 4. تبويبات التحليل التفصيلي ====================
tab1, tab2, tab3, tab4 = st.tabs([
    "🎯 الاحتياجات الأولوية",
    "👨‍👩‍👧‍👦 التركيبة الديموغرافية",
    "💼 العمل وكفاية الدخل",
    "⚠️ مخاطر الحماية"
])

with tab1:
    c_n1, c_n2 = st.columns(2)
    with c_n1:
        needs1_df = filtered_df['1st Priority Need'].value_counts().reset_index()
        needs1_df.columns = ['الاحتياج', 'عدد المواقع']
        fig_n1 = px.pie(needs1_df, names='الاحتياج', values='عدد المواقع', title="الاحتياج الأول (1st Priority Need)", hole=0.45)
        st.plotly_chart(fig_n1, use_container_width=True)
    with c_n2:
        needs2_df = filtered_df['2nd Priority Need'].dropna().str.strip().value_counts().reset_index()
        needs2_df.columns = ['الاحتياج', 'عدد المواقع']
        fig_n2 = px.bar(needs2_df.head(7), x='عدد المواقع', y='الاحتياج', orientation='h', title="الاحتياج الثاني (2nd Priority Need)", text_auto=True, color_discrete_sequence=['#f97316'])
        fig_n2.update_layout(yaxis={'categoryorder': 'total ascending'})
        st.plotly_chart(fig_n2, use_container_width=True)

with tab2:
    demo_data = pd.DataFrame({
        'الفئة': ['رجال (Men)', 'نساء (Women)', 'فتيات (Girls)', 'فتيان (Boys)'],
        'سوريون': [
            filtered_df['# Male (Syrian nationals)'].sum(),
            filtered_df['# Female (Syrian nationals)'].sum(),
            filtered_df['# girls (Syrian nationals)'].sum(),
            filtered_df['# Boys (Syrian nationals)'].sum()
        ],
        'لبنانيون': [
            filtered_df['# Male (Lebanese nationals)'].sum(),
            filtered_df['# Female (Lebanese nationals)'].sum(),
            filtered_df['# girls (Lebanese nationals)'].sum(),
            filtered_df['# Boys (Lebanese nationals)'].sum()
        ]
    })
    demo_melted = demo_data.melt(id_vars='الفئة', var_name='الجنسية', value_name='العدد')
    fig_demo = px.bar(demo_melted, x='الفئة', y='العدد', color='الجنسية', barmode='group', text_auto=',', title="توزيع الوافدين حسب العمر والجنس والجنسية")
    st.plotly_chart(fig_demo, use_container_width=True)

with tab3:
    c_w1, c_w2 = st.columns(2)
    with c_w1:
        suff_df = filtered_df['Income_Suff_Clean'].value_counts().reset_index()
        suff_df.columns = ['كفاية الدخل', 'عدد المواقع']
        fig_suff = px.pie(suff_df, names='كفاية الدخل', values='عدد المواقع', title="مدى كفاية الدخل لتغطية الاحتياجات الأساسية", hole=0.4)
        st.plotly_chart(fig_suff, use_container_width=True)
    with c_w2:
        inc_cols = [c for c in filtered_df.columns if c.startswith('What are the main sources of income')]
        inc_list = []
        for c in inc_cols:
            lbl = c.split('/')[1].strip()
            cnt = (filtered_df[c].astype(str).str.strip() == '1').sum()
            if cnt > 0:
                inc_list.append({'مصدر الدخل': lbl, 'عدد المواقع': cnt})
        inc_df = pd.DataFrame(inc_list).sort_values(by='عدد المواقع', ascending=True)
        fig_inc = px.bar(inc_df, x='عدد المواقع', y='مصدر الدخل', orientation='h', text_auto=True, title="أهم مصادر الدخل للوافدين", color_discrete_sequence=['#10b981'])
        st.plotly_chart(fig_inc, use_container_width=True)

with tab4:
    risk_cols = [c for c in filtered_df.columns if c.startswith('What are the main problems')]
    risk_list = []
    for c in risk_cols:
        lbl = c.split('/')[1].strip().split('(')[0].strip()
        cnt = (filtered_df[c].astype(str).str.strip() == '1').sum()
        risk_list.append({'نوع الخطر': lbl, 'عدد المواقع': cnt})
    risk_df = pd.DataFrame(risk_list).sort_values(by='عدد المواقع', ascending=True)
    fig_risk = px.bar(risk_df, x='عدد المواقع', y='نوع الخطر', orientation='h', text_auto=True, title="مخاطر الحماية والمشاكل التي يواجهها العائدون", color_discrete_sequence=['#ef4444'])
    st.plotly_chart(fig_risk, use_container_width=True)

# ==================== 5. جدول البيانات التفاعلي وزر التحميل ====================
st.subheader("📋 استكشاف البيانات التفصيلية على مستوى المواقع")
display_cols = [
    'Governorate', 'District', 'Sub-district', 'Location',
    'Total number of individual  currently sleeping here',
    'Total number of Syrian currently sleeping here',
    'Total number of Lebanese currently sleeping here',
    '1st Priority Need', 'Income_Suff_Clean'
]
table_df = filtered_df[display_cols].sort_values(by='Total number of individual  currently sleeping here', ascending=False)
st.dataframe(table_df, use_container_width=True, height=350)

csv_export = table_df.to_csv(index=False).encode('utf-8-sig')
st.download_button(
    label="📥 تحميل البيانات المفلترة (CSV)",
    data=csv_export,
    file_name="syria_dtm_filtered_data.csv",
    mime="text/csv"
)