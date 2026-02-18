#!/usr/bin/env python
# coding: utf-8

# In[1]:


import streamlit as st
import pandas as pd
import numpy as np

# --- 1. DATA INITIALIZATION ---
def load_data():
    # Reported Losses Triangle from AXIS data
    reported_data = {
        '12': [889815, 577419, 744518, 1513333, 909916, 845318, 877907, 851210, 971452, 1379538],
        '24': [1203102, 1000430, 1125315, 2007405, 1402171, 1356933, 1487914, 1411099, 1631186, np.nan],
        '36': [1393716, 1178197, 1319472, 2224931, 1559389, 1560856, 1758255, 1696685, np.nan, np.nan],
        '48': [1510831, 1277443, 1420390, 2340122, 1699960, 1687194, 1890415, np.nan, np.nan, np.nan],
        '60': [1553817, 1395226, 1460306, 2421799, 1771478, 1771596, np.nan, np.nan, np.nan, np.nan],
        '72': [1629741, 1424466, 1501854, 2479163, 1817926, np.nan, np.nan, np.nan, np.nan, np.nan],
        '84': [1688559, 1479217, 1553581, 2539689, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan],
        '96': [1712401, 1542443, 1590022, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan],
        '108': [1760352, 1557208, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan],
        '120': [1780398, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan, np.nan]
    }
    years = [2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017]
    triangle = pd.DataFrame(reported_data, index=years)
    
    premiums = {
        2008: 2687181, 2009: 2791763, 2010: 2947410, 2011: 3314961, 
        2012: 3415463, 2013: 3707065, 2014: 3870999, 2015: 3686417, 
        2016: 3705625, 2017: 3933368
    }
    return triangle, premiums

# --- 2. CALCULATION LOGIC ---
def calculate_reserves(triangle, premiums, technique, avg_method, elr, tail):
    # ATA Factors
    cols = triangle.columns
    ata_factors = []
    for i in range(len(cols) - 1):
        curr, nxt = cols[i], cols[i+1]
        mask = triangle[curr].notna() & triangle[nxt].notna()
        c_val, n_val = triangle.loc[mask, curr], triangle.loc[mask, nxt]
        
        if avg_method == 'Arithmetic':
            ata_factors.append((n_val / c_val).mean())
        elif avg_method == 'Geometric':
            ata_factors.append(np.exp(np.log(n_val / c_val).mean()))
        elif avg_method == 'Volume Weighted':
            ata_factors.append(n_val.sum() / c_val.sum())
    
    # CDFs
    cdf_list = [tail]
    for f in reversed(ata_factors):
        cdf_list.insert(0, cdf_list[0] * f)
    cdfs = pd.Series(cdf_list, index=cols)
    
    # Estimation
    results = []
    for year in triangle.index:
        row = triangle.loc[year].dropna()
        latest, age = row.iloc[-1], row.index[-1]
        current_cdf = cdfs[age]
        prem = premiums.get(year, 0)
        
        if technique == 'Chain Ladder':
            ult = latest * current_cdf
        elif technique == 'ELR':
            ult = prem * elr
        elif technique == 'Bornhuetter-Ferguson (B-F)':
            ult = latest + (prem * elr * (1 - 1/current_cdf))
        
        results.append({
            'Accident Year': year,
            'Latest Reported': latest,
            'CDF': current_cdf,
            'Ultimate Losses': ult,
            'IBNR': ult - latest
        })
    return pd.DataFrame(results).set_index('Accident Year'), pd.Series(ata_factors, index=cols[:-1])

# --- 3. STREAMLIT UI ---
st.set_page_config(page_title="AXIS Reserving Calculator", layout="wide")
st.title("📊 AXIS Loss Reserving Calculator")

triangle, premiums = load_data()

# Sidebar for User Selection
st.sidebar.header("Calculation Settings")
tech = st.sidebar.selectbox("Select Reserving Technique", ["Chain Ladder", "ELR", "Bornhuetter-Ferguson (B-F)"])
avg = st.sidebar.selectbox("Averaging Method (ATA)", ["Volume Weighted", "Arithmetic", "Geometric"])

st.sidebar.markdown("---")
st.sidebar.header("Scenario Selection")
scenario = st.sidebar.radio("Select Scenario", ["Baseline", "Optimistic", "Pessimistic"])

# Map Scenario to Values
if scenario == "Baseline":
    sel_elr, sel_tail = 0.68, 1.037
elif scenario == "Optimistic":
    sel_elr, sel_tail = 0.60, 1.010
else: # Pessimistic
    sel_elr, sel_tail = 0.75, 1.100

# Overrides
st.sidebar.markdown("---")
st.sidebar.subheader("Manual Overrides")
final_elr = st.sidebar.slider("Expected Loss Ratio", 0.40, 0.90, sel_elr)
final_tail = st.sidebar.slider("Tail Factor", 1.0, 1.20, sel_tail)

# Run Calculations
results_df, ata_series = calculate_reserves(triangle, premiums, tech, avg, final_elr, final_tail)

# Layout: Results Display
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader(f"Ultimate Loss & IBNR Estimates ({scenario} Scenario)")
    st.dataframe(results_df.style.format("{:,.0f}"), use_container_width=True)
    
    total_ibnr = results_df['IBNR'].sum()
    st.metric("Total IBNR Reserve Required", f"${total_ibnr:,.0f}")

with col2:
    st.subheader("Selected ATA Factors")
    st.table(ata_series.rename("Link Ratio"))

st.markdown("---")
st.subheader("Reported Losses Triangle (Input Data)")
st.dataframe(triangle.style.format("{:,.0f}", na_rep="-"))

# Download functionality
csv = results_df.to_csv().encode('utf-8')
st.download_button("Download Results as CSV", csv, "axis_reserves.csv", "text/csv")


# In[ ]:




