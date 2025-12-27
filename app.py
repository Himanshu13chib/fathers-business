import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime

# --- 1. PAGE SETUP (Professional Look) ---
st.set_page_config(page_title="Business Master", page_icon="🌾", layout="wide")

# Custom CSS to force the table to look clean like Excel
st.markdown("""
    <style>
    .main { background-color: #f4f4f4; }
    h1 { color: #1f77b4; }
    div[data-testid="stMetricValue"] { font-size: 24px; color: #2ca02c; }
    </style>
""", unsafe_allow_html=True)

# --- 2. DATA ENGINE (The "Brain") ---
if 'inventory_db' not in st.session_state:
    # DEFINING EXACT HEADERS FROM YOUR SCREENSHOT
    columns = [
        'Date', 'Product Name', 
        'Quantity Received', 'Quantity Sold', 'Stock Left', 
        'Cost Price', 'Selling Price', 
        'Total Purchase', 'Total Sales', 'Profit', 'Remarks'
    ]
    st.session_state.inventory_db = pd.DataFrame(columns=columns)

def update_ledger(date, product, qty_rec, qty_sold, cost, sell, remarks):
    """
    Adds a new row and recalculates 'Stock Left' automatically.
    """
    df = st.session_state.inventory_db
    
    # 1. Calculate Financials
    total_purchase = qty_rec * cost
    total_sales = qty_sold * sell
    profit = (sell - cost) * qty_sold if qty_sold > 0 else 0
    
    # 2. Calculate Running Stock Logic
    # We find the previous stock for this SPECIFIC product
    prod_data = df[df['Product Name'] == product]
    if not prod_data.empty:
        last_stock = prod_data.iloc[-1]['Stock Left']
    else:
        last_stock = 0
        
    current_stock = last_stock + qty_rec - qty_sold
    
    # 3. Create the New Row with EXACT HEADERS
    new_row = {
        'Date': date.strftime("%d/%m/%Y"), # Format like 24/10/2025
        'Product Name': product,
        'Quantity Received': qty_rec if qty_rec > 0 else 0,
        'Quantity Sold': qty_sold if qty_sold > 0 else 0,
        'Stock Left': current_stock,
        'Cost Price': cost,
        'Selling Price': sell,
        'Total Purchase': total_purchase,
        'Total Sales': total_sales,
        'Profit': profit,
        'Remarks': remarks
    }
    
    # 4. Save
    st.session_state.inventory_db = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)

# --- 3. SIDEBAR (The Control Center) ---
st.sidebar.title("🚜 Business Controls")
page = st.sidebar.radio("Go To:", ["Dashboard", "Data Entry", "View Ledger (Excel)"])
st.sidebar.markdown("---")

# Product Filter (Applied to all pages)
all_products = ["Wheat", "Urea", "DAP", "Sarson", "Cow Feed", "Gandyal", "Him Cal", "Liv 52"]
selected_product_filter = st.sidebar.selectbox("Select Product to View:", ["All"] + all_products)

# --- 4. DATA ENTRY PAGE ---
if page == "Data Entry":
    st.title("📝 Add New Transaction")
    st.info("Enter your daily sales or purchases here. The app will calculate the rest.")
    
    with st.form("entry_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            i_date = st.date_input("Date", datetime.now())
            i_prod = st.selectbox("Product Name", all_products)
            i_type = st.radio("Transaction Type", ["Sale (Selling)", "Purchase (Receiving)"])
            i_remarks = st.text_input("Remarks", placeholder="e.g. Bal 1650 Kishore")
            
        with col2:
            # Smart Inputs: Logic to toggle fields based on type
            if i_type == "Purchase (Receiving)":
                i_qty_rec = st.number_input("Quantity Received", min_value=1)
                i_qty_sold = 0.0
                st.markdown("---")
                i_cost = st.number_input("Cost Price (₹)", min_value=0.0)
                i_sell = 0.0 # Not selling yet
            else:
                i_qty_rec = 0.0
                i_qty_sold = st.number_input("Quantity Sold", min_value=1)
                st.markdown("---")
                i_cost = st.number_input("Cost Price (Original Buy Price)", min_value=0.0)
                i_sell = st.number_input("Selling Price (₹)", min_value=0.0)

        submitted = st.form_submit_button("💾 Save Record")
        if submitted:
            update_ledger(i_date, i_prod, i_qty_rec, i_qty_sold, i_cost, i_sell, i_remarks)
            st.success("Saved successfully! Check the 'View Ledger' tab.")

# --- 5. VIEW LEDGER (Matches Your Screenshot EXACTLY) ---
elif page == "View Ledger (Excel)":
    st.title("📋 Digital Track Record")
    
    # Filter Data
    df_view = st.session_state.inventory_db
    if selected_product_filter != "All":
        df_view = df_view[df_view['Product Name'] == selected_product_filter]
    
    if not df_view.empty:
        # Display the Main Table with EXACT HEADERS
        st.dataframe(
            df_view.style.format({
                "Cost Price": "₹{:.2f}", 
                "Selling Price": "₹{:.2f}",
                "Total Purchase": "₹{:.2f}",
                "Total Sales": "₹{:.2f}",
                "Profit": "₹{:.2f}",
                "Quantity Received": "{:.1f}",
                "Quantity Sold": "{:.1f}",
                "Stock Left": "{:.1f}"
            }), 
            use_container_width=True,
            height=500
        )
    else:
        st.warning("No records found. Go to 'Data Entry' to add your first batch.")

# --- 6. DASHBOARD (Analytics) ---
elif page == "Dashboard":
    st.title("📊 Master Analysis")
    
    df = st.session_state.inventory_db
    if selected_product_filter != "All":
        df = df[df['Product Name'] == selected_product_filter]

    if not df.empty:
        # 1. Top KPI Cards
        total_profit = df['Profit'].sum()
        current_stock = df.iloc[-1]['Stock Left'] if not df.empty else 0
        total_sales = df['Total Sales'].sum()
        
        kpi1, kpi2, kpi3 = st.columns(3)
        kpi1.metric("📦 Remaining Bags (Stock Left)", f"{current_stock}")
        kpi2.metric("💰 Total Sales", f"₹{total_sales:,.0f}")
        kpi3.metric("📈 Total Profit", f"₹{total_profit:,.0f}")
        
        st.markdown("---")
        
        # 2. Charts
        c1, c2 = st.columns(2)
        
        with c1:
            st.subheader("📉 Stock Depletion (Remaining Bags)")
            # Line chart showing Stock Left dropping over time
            fig_stock = px.line(df, x='Date', y='Stock Left', markers=True, title="How Stock is Reducing")
            st.plotly_chart(fig_stock, use_container_width=True)
            
        with c2:
            st.subheader("🥧 Profit Analysis")
            if total_profit > 0:
                # Pie chart of Profit vs Cost
                fig_pie = px.pie(values=[total_profit, total_sales-total_profit], names=['Profit', 'Cost'], title="Profit Margin")
                st.plotly_chart(fig_pie, use_container_width=True)
            else:
                st.info("No profit recorded yet.")
                
    else:
        st.info("No data available for analysis.")