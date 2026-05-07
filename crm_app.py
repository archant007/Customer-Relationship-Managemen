import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
from datetime import datetime

# ==========================================
# BACKEND: DATABASE MANAGEMENT
# ==========================================
class CRMDatabase:
    def __init__(self, db_name='crm_enterprise.db'):
        self.db_name = db_name
        self.init_db()

    def get_connection(self):
        # Using sqlite3 for local development
        return sqlite3.connect(self.db_name)

    def init_db(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            # SQLite Syntax: INTEGER PRIMARY KEY AUTOINCREMENT
            cursor.execute('''CREATE TABLE IF NOT EXISTS customers (
                                id INTEGER PRIMARY KEY AUTOINCREMENT,
                                name TEXT NOT NULL,
                                email TEXT UNIQUE,
                                phone TEXT,
                                company TEXT,
                                status TEXT DEFAULT 'Lead',
                                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
            
            cursor.execute('''CREATE TABLE IF NOT EXISTS interactions (
                                id INTEGER PRIMARY KEY AUTOINCREMENT,
                                customer_id INTEGER,
                                type TEXT,
                                notes TEXT,
                                date TEXT,
                                FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE)''')
            conn.commit()

    def run_query(self, query, params=(), is_select=False):
        try:
            with self.get_connection() as conn:
                if is_select:
                    return pd.read_sql_query(query, conn, params=params)
                else:
                    conn.execute(query, params)
                    conn.commit()
                    return True
        except Exception as e:
            st.error(f"Database Error: {e}")
            return pd.DataFrame() if is_select else False

# Initialize Database
db = CRMDatabase()

# ==========================================
# FRONTEND: STREAMLIT UI
# ==========================================
st.set_page_config(page_title="Pro-CRM System", layout="wide", page_icon="💼")

# Custom CSS for a professional look
st.markdown("""
    <style>
    .main { background-color: #f5f7f9; }
    .stMetric { background-color: #ffffff; padding: 15px; border-radius: 10px; box-shadow: 0 2px 4px rgba(0,0,0,0.05); }
    </style>
    """, unsafe_allow_html=True)

# Sidebar Navigation
st.sidebar.title("💼 Enterprise CRM")
st.sidebar.markdown("---")
menu = ["📈 Dashboard", "👥 Customer Management", "📞 Interaction Logs", "🔍 Advanced Search"]
choice = st.sidebar.radio("Navigation", menu)

# --- PAGE 1: DASHBOARD ---
if choice == "📈 Dashboard":
    st.title("Business Analytics Dashboard")
    
    df_cust = db.run_query("SELECT * FROM customers", is_select=True)
    df_inter = db.run_query("SELECT * FROM interactions", is_select=True)

    if not df_cust.empty:
        # Top Metrics
        m1, m2, m3 = st.columns(3)
        m1.metric("Total Customers", len(df_cust))
        m2.metric("Total Interactions", len(df_inter))
        # Case sensitive check for 'Status' vs 'status' based on column name in query
        lead_count = len(df_cust[df_cust['status'] == 'Lead'])
        m3.metric("New Leads", lead_count)

        st.markdown("---")
        
        # Charts Row
        c1, c2 = st.columns([1, 1])
        
        with c1:
            st.subheader("Sales Pipeline Distribution")
            fig = px.pie(df_cust, names='status', hole=0.4, 
                         color_discrete_sequence=px.colors.qualitative.Pastel)
            st.plotly_chart(fig, use_container_width=True)
            
        with c2:
            st.subheader("Recent Customer Activity")
            if not df_inter.empty:
                # Merge for better display
                recent = db.run_query('''SELECT c.name, i.type, i.date 
                                       FROM interactions i JOIN customers c ON i.customer_id = c.id 
                                       ORDER BY i.id DESC LIMIT 5''', is_select=True)
                st.table(recent)
            else:
                st.info("No interactions logged yet.")
    else:
        st.info("The database is currently empty. Please add a customer to begin.")

# --- PAGE 2: CUSTOMER MANAGEMENT ---
elif choice == "👥 Customer Management":
    st.title("Customer Directory")
    
    tab1, tab2, tab3 = st.tabs(["View Customers", "➕ Add New", "🗑️ Delete"])

    with tab1:
        df = db.run_query("SELECT * FROM customers", is_select=True)
        if not df.empty:
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.write("No customers found.")

    with tab2:
        with st.form("add_customer"):
            col1, col2 = st.columns(2)
            name = col1.text_input("Customer Name*")
            email = col2.text_input("Email Address")
            phone = col1.text_input("Phone Number")
            company = col2.text_input("Company Name")
            status = st.selectbox("Pipeline Status", ["Lead", "Opportunity", "Negotiation", "Closed Won", "Closed Lost"])
            
            submitted = st.form_submit_button("Save Customer")
            if submitted:
                if name:
                    db.run_query("INSERT INTO customers (name, email, phone, company, status) VALUES (?,?,?,?,?)", 
                                 (name, email, phone, company, status))
                    st.success(f"Successfully added {name}")
                    st.rerun()
                else:
                    st.error("Customer Name is required.")

    with tab3:
        cust_list = db.run_query("SELECT id, name FROM customers", is_select=True)
        if not cust_list.empty:
            # Create a label for the dropdown
            cust_options = {row['id']: f"{row['name']} (ID: {row['id']})" for _, row in cust_list.iterrows()}
            delete_id = st.selectbox("Select Customer to Remove", options=list(cust_options.keys()), 
                                    format_func=lambda x: cust_options[x])
            
            if st.button("Permanently Delete", type="primary"):
                db.run_query("DELETE FROM customers WHERE id = ?", (delete_id,))
                st.warning("Customer Deleted.")
                st.rerun()

# --- PAGE 3: INTERACTION LOGS ---
elif choice == "📞 Interaction Logs":
    st.title("Interaction Tracker")
    
    customers = db.run_query("SELECT id, name FROM customers", is_select=True)
    
    if not customers.empty:
        with st.expander("📝 Log New Interaction", expanded=True):
            c_dict = dict(zip(customers['name'], customers['id']))
            selected_name = st.selectbox("Select Customer", list(c_dict.keys()))
            
            col1, col2 = st.columns(2)
            i_type = col1.selectbox("Type", ["Phone Call", "Email", "In-Person Meeting", "Video Call"])
            i_date = col2.date_input("Date", datetime.now())
            notes = st.text_area("Interaction Details")
            
            if st.button("Save Log"):
                db.run_query("INSERT INTO interactions (customer_id, type, notes, date) VALUES (?,?,?,?)",
                             (c_dict[selected_name], i_type, notes, str(i_date)))
                st.success("Interaction saved!")
        
        st.markdown("---")
        history = db.run_query('''SELECT i.id, c.name as Customer, i.type, i.notes, i.date 
                                  FROM interactions i JOIN customers c ON i.customer_id = c.id''', is_select=True)
        st.dataframe(history, use_container_width=True)
    else:
        st.error("Please add customers before logging interactions.")

# --- PAGE 4: ADVANCED SEARCH ---
elif choice == "🔍 Advanced Search":
    st.title("Deep Search Engine")
    search_term = st.text_input("Enter name, email, or company name...")
    
    if search_term:
        term = f'%{search_term}%'
        query = "SELECT * FROM customers WHERE name LIKE ? OR email LIKE ? OR company LIKE ?"
        results = db.run_query(query, (term, term, term), is_select=True)
        
        if not results.empty:
            st.write(f"Found {len(results)} matching records:")
            st.dataframe(results, use_container_width=True)
        else:
            st.info("No matching records found.")
