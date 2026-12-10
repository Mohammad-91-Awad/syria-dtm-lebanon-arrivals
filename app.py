import json
import streamlit as st
import pandas as pd
import plotly.express as px

# Page Configuration
st.set_page_config(
    page_title="Syrian Returnees and Arrivals from Lebanon During 2026",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Donor-Grade Executive Styling (Clean Light Theme, Left-to-Right)
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #0f172a 0%, #1e3a8a 100%);
        color: #ffffff;
        padding: 24px 30px;
        border-radius: 12px;
        margin-bottom: 22px;
        box-shadow: 0 4px 12px rgba(15, 23, 42, 0.12);
    }
    .main-header h1 {
        color: #ffffff !important;
        margin: 0;
        font-size: 1.9rem;
        font-weight: 800;
    }
    .main-header p {
        color: #cbd5e1 !important;
        margin: 8px 0 0 0;
        font-size: 1.02rem;
    }
    div[data-testid="stMetric"] {
        background-color: #f8fafc;
        border: 1px solid #cbd5e1;
        padding: 16px 20px;
        border-radius: 10px;
        border-left: 5px solid #1d4ed8;
        box-shadow: 0 2px 4px rgba(0,0,0,0.04);
    }
    div[data-testid="stMetric"] label {
        color: #334155 !important;
        font-weight: 700 !important;
        font-size: 0.9rem !important;
    }
    div[data-testid="stMetricValue"] {
        color: #0f172a !important;
    }
    .insight-box {
        background-color: #eff6ff;
        border: 1px solid #bfdbfe;
        border-left: 6px solid #1d4ed8;
        padding: 20px 26px;
        border-radius: 10px;
        margin: 18px 0 24px 0;
        color: #1e293b;
    }
    .insight-title {
        color: #1e3a8a;
        font-weight: 800;
        font-size: 1.15rem;
        margin-bottom: 10px;
    }
    .insight-box ul {
        margin: 0;
        padding-left: 20px;
        line-height: 1.75;
        font-size: 0.98rem;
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

# ==================== SIDEBAR (CASCADING FILTERS) ====================
st.sidebar.title("🎛️ Interactive Filters")
st.sidebar.caption("Filter displacement and humanitarian needs data by geography and vulnerability indicators:")

all_govs = sorted(df['Governorate'].unique())
selected_govs = st.sidebar.multiselect("1. Governorate:", options=all_govs, default=all_govs)

available_districts = sorted(df[df['Governorate'].isin(selected_govs)]['District'].unique())
selected_districts = st.sidebar.multiselect("2. District:", options=available_districts, default=available_districts)

all_needs = sorted(df['1st Priority Need'].unique())
selected_needs = st.sidebar.multiselect("3. First Priority Need:", options=all_needs, default=all_needs)

all_suff = sorted(df['Income_Suff_Clean'].unique())
selected_suff = st.sidebar.multiselect("4. Income Sufficiency:", options=all_suff, default=all_suff)

filtered_df = df[
    (df['Governorate'].isin(selected_govs)) &
    (df['District'].isin(selected_districts)) &
    (df['1st Priority Need'].isin(selected_needs)) &
    (df['Income_Suff_Clean'].isin(selected_suff))
]

# ==================== EXECUTIVE HEADER ====================
st.markdown("""
<div class="main-header">
    <h1>🗺️ Syrian Returnees and Arrivals from Lebanon During 2026</h1>
    <p>Emergency Tracking (DTM - Round 25) | Comprehensive Humanitarian Needs, Demographic Profile & Livelihood Assessment</p>
</div>
""", unsafe_allow_html=True)

if filtered_df.empty:
    st.warning("⚠️ No records match the selected filters. Please adjust your selection in the sidebar.")
    st.stop()

# ==================== 1. KEY PERFORMANCE INDICATORS (KPIs) ====================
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
k1.metric("👥 Total Arrivals", f"{total_ind:,}", f"{total_locs:,} Assessed Locations")
k2.metric("🇸🇾 Syrian Returnees", f"{total_syr:,}", f"{(total_syr/total_ind*100) if total_ind else 0:.1f}% of Total")
k3.metric("🇱🇧 Lebanese Arrivals", f"{total_leb:,}", f"{(total_leb/total_ind*100) if total_ind else 0:.2f}% of Total")
k4.metric("🧒 Children (<18 Years)", f"{total_children:,}", f"{children_pct:.1f}% of Population")
k5.metric("⚠️ Locations with Risks", f"{risk_locs:,}", f"{risk_pct:.1f}% of Locations", delta_color="inverse")

# ==================== 2. DYNAMIC KEY INSIGHTS FOR DONORS ====================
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
    <div class="insight-title">💡 Executive Key Insights (Selected Scope):</div>
    <ul>
        <li><b>Geographic Concentration:</b> <b>{top_gov_name}</b> hosts the highest concentration of arrivals with <b>{top_gov_val:,} individuals</b>, accounting for <b>{top_gov_share:.1f}%</b> of the total population across <b>{total_govs}</b> governorates.</li>
        <li><b>Urgent Humanitarian Priority:</b> <b>"{top_need_name}"</b> is reported as the #1 priority need across <b>{top_need_locs:,} locations</b> (<b>{top_need_share:.1f}%</b> of all assessed communities).</li>
        <li><b>Child Vulnerability:</b> Children under 18 represent <b>{children_pct:.1f}%</b> (<b>{total_children:,} children</b>), underscoring urgent funding needs for education, nutrition, and child protection interventions.</li>
        <li><b>Severe Livelihood Gap:</b> While arrivals engage in income-generating activities in <b>{len(working_df):,} locations</b>, earnings are reported as <b>not sufficient at all</b> to cover basic needs in <b>{not_suff_share:.1f}%</b> of those communities.</li>
    </ul>
</div>
""", unsafe_allow_html=True)

# ==================== 3. OFFICIAL SYRIA CHOROPLETH MAP & RANKING ====================
col_map, col_bar = st.columns([1.3, 1])

all_govs_meta = df[['Governorate', 'Governorate Pcode']].drop_duplicates()
agg_df = filtered_df.groupby(['Governorate Pcode'], as_index=False).agg(
    Total_Individuals=('Total number of individual  currently sleeping here', 'sum'),
    Locations=('Location', 'count'),
    Syrians=('Total number of Syrian currently sleeping here', 'sum'),
    Lebanese=('Total number of Lebanese currently sleeping here', 'sum')
)
map_df = all_govs_meta.merge(agg_df, on='Governorate Pcode', how='left').fillna(0)
for c in ['Total_Individuals', 'Locations', 'Syrians', 'Lebanese']:
    map_df[c] = map_df[c].astype(int)

with col_map:
    st.subheader("📍 Geographic Distribution Across Syria (Admin-1)")
    fig_map = px.choropleth(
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
        labels={
            "Total_Individuals": "Total Arrivals",
            "Locations": "Assessed Locations",
            "Syrians": "Syrian Returnees",
            "Lebanese": "Lebanese Arrivals"
        }
    )
    fig_map.update_geos(
        fitbounds="locations",
        visible=False,
        bgcolor="rgba(0,0,0,0)"
    )
    fig_map.update_layout(
        margin={"r": 0, "t": 10, "l": 0, "b": 0},
        height=470,
        paper_bgcolor="#f8fafc",
        coloraxis_colorbar=dict(title="Arrivals")
    )
    st.plotly_chart(fig_map, use_container_width=True)

with col_bar:
    st.subheader("📊 Host Governorates Ranking")
    gov_sorted = map_df[map_df['Total_Individuals'] > 0].sort_values(by="Total_Individuals", ascending=True)
    fig_gov = px.bar(
        gov_sorted,
        x="Total_Individuals",
        y="Governorate",
        orientation="h",
        text_auto=",",
        color="Total_Individuals",
        color_continuous_scale="Blues",
        labels={"Total_Individuals": "Total Arrivals (Individuals)", "Governorate": "Governorate"}
    )
    fig_gov.update_layout(
        showlegend=False,
        coloraxis_showscale=False,
        height=470,
        margin={"r": 15, "t": 10, "l": 10, "b": 10},
        plot_bgcolor="#ffffff",
        paper_bgcolor="#f8fafc"
    )
    st.plotly_chart(fig_gov, use_container_width=True)

st.divider()

# ==================== 4. SECTORAL & HUMANITARIAN TABS ====================
tab1, tab2, tab3, tab4 = st.tabs([
    "🎯 Priority Needs",
    "👨‍👩‍👧‍👦 Demographic Profile",
    "💼 Livelihoods & Income",
    "⚠️ Protection Risks"
])

with tab1:
    c_n1, c_n2 = st.columns(2)
    with c_n1:
        needs1_df = filtered_df['1st Priority Need'].value_counts().reset_index()
        needs1_df.columns = ['Priority Need', 'Locations']
        fig_n1 = px.pie(needs1_df, names='Priority Need', values='Locations', title="1st Priority Need (by Assessed Locations)", hole=0.45)
        st.plotly_chart(fig_n1, use_container_width=True)
    with c_n2:
        needs2_df = filtered_df['2nd Priority Need'].dropna().str.strip().value_counts().reset_index()
        needs2_df.columns = ['Priority Need', 'Locations']
        fig_n2 = px.bar(needs2_df.head(7), x='Locations', y='Priority Need', orientation='h', title="2nd Priority Need (Top 7 Sectors)", text_auto=True, color_discrete_sequence=['#f97316'])
        fig_n2.update_layout(yaxis={'categoryorder': 'total ascending'})
        st.plotly_chart(fig_n2, use_container_width=True)

with tab2:
    demo_data = pd.DataFrame({
        'Demographic Group': ['Adult Men', 'Adult Women', 'Girls (<18)', 'Boys (<18)'],
        'Syrian Returnees': [
            filtered_df['# Male (Syrian nationals)'].sum(),
            filtered_df['# Female (Syrian nationals)'].sum(),
            filtered_df['# girls (Syrian nationals)'].sum(),
            filtered_df['# Boys (Syrian nationals)'].sum()
        ],
        'Lebanese Arrivals': [
            filtered_df['# Male (Lebanese nationals)'].sum(),
            filtered_df['# Female (Lebanese nationals)'].sum(),
            filtered_df['# girls (Lebanese nationals)'].sum(),
            filtered_df['# Boys (Lebanese nationals)'].sum()
        ]
    })
    demo_melted = demo_data.melt(id_vars='Demographic Group', var_name='Nationality', value_name='Individuals')
    fig_demo = px.bar(demo_melted, x='Demographic Group', y='Individuals', color='Nationality', barmode='group', text_auto=',', title="Age, Gender, and Nationality Disaggregation")
    st.plotly_chart(fig_demo, use_container_width=True)

with tab3:
    c_w1, c_w2 = st.columns(2)
    with c_w1:
        suff_df = filtered_df['Income_Suff_Clean'].value_counts().reset_index()
        suff_df.columns = ['Income Sufficiency', 'Locations']
        fig_suff = px.pie(suff_df, names='Income Sufficiency', values='Locations', title="Income Sufficiency to Cover Basic Needs", hole=0.4)
        st.plotly_chart(fig_suff, use_container_width=True)
    with c_w2:
        inc_cols = [c for c in filtered_df.columns if c.startswith('What are the main sources of income')]
        inc_list = []
        for c in inc_cols:
            lbl = c.split('/')[1].strip()
            cnt = (filtered_df[c].astype(str).str.strip() == '1').sum()
            if cnt > 0:
                inc_list.append({'Income Source': lbl, 'Locations': cnt})
        inc_df = pd.DataFrame(inc_list).sort_values(by='Locations', ascending=True)
        fig_inc = px.bar(inc_df, x='Locations', y='Income Source', orientation='h', text_auto=True, title="Primary Sources of Income (Reported Locations)", color_discrete_sequence=['#10b981'])
        st.plotly_chart(fig_inc, use_container_width=True)

with tab4:
    risk_cols = [c for c in filtered_df.columns if c.startswith('What are the main problems')]
    risk_list = []
    for c in risk_cols:
        lbl = c.split('/')[1].strip().split('(')[0].strip()
        cnt = (filtered_df[c].astype(str).str.strip() == '1').sum()
        risk_list.append({'Protection Risk': lbl, 'Locations': cnt})
    risk_df = pd.DataFrame(risk_list).sort_values(by='Locations', ascending=True)
    fig_risk = px.bar(risk_df, x='Locations', y='Protection Risk', orientation='h', text_auto=True, title="Reported Protection Concerns & Risks", color_discrete_sequence=['#ef4444'])
    st.plotly_chart(fig_risk, use_container_width=True)

# ==================== 5. LOCATION-LEVEL DATA EXPLORER & EXPORT ====================
st.subheader("📋 Location-Level Humanitarian Data Explorer")
display_cols = [
    'Governorate', 'District', 'Sub-district', 'Location',
    'Total number of individual  currently sleeping here',
    'Total number of Syrian currently sleeping here',
    'Total number of Lebanese currently sleeping here',
    '1st Priority Need', 'Income_Suff_Clean'
]
table_df = filtered_df[display_cols].rename(columns={
    'Total number of individual  currently sleeping here': 'Total Arrivals',
    'Total number of Syrian currently sleeping here': 'Syrian Returnees',
    'Total number of Lebanese currently sleeping here': 'Lebanese Arrivals',
    'Income_Suff_Clean': 'Income Sufficiency'
}).sort_values(by='Total Arrivals', ascending=False)

st.dataframe(table_df, use_container_width=True, height=350)

csv_export = table_df.to_csv(index=False).encode('utf-8-sig')
st.download_button(
    label="📥 Download Filtered Dataset (CSV)",
    data=csv_export,
    file_name="Syrian_Returnees_Arrivals_Lebanon_2026_Filtered.csv",
    mime="text/csv"
)
