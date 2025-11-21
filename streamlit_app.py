import streamlit as st
import requests
import time

# Config
API_BASE = "http://localhost:8000"

st.set_page_config(page_title="SaaS Multi-Tenant Tester", layout="wide")

st.title("🚀 Multi-Tenant SaaS Tester")

# Sidebar Navigation
role = st.sidebar.radio("Select Role", ["Superadmin", "Tenant User"])

if role == "Superadmin":
    st.header("🔑 Superadmin Console")
    
    # Login (Fake)
    if "admin_logged_in" not in st.session_state:
        st.session_state.admin_logged_in = False

    if not st.session_state.admin_logged_in:
        with st.form("admin_login"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login")
            
            if submitted:
                if username == "admin" and password == "admin":
                    st.session_state.admin_logged_in = True
                    st.success("Logged in!")
                    st.rerun()
                else:
                    st.error("Invalid credentials (try admin/admin)")
    else:
        st.success("Logged in as Superadmin")
        if st.button("Logout"):
            st.session_state.admin_logged_in = False
            st.rerun()

        st.divider()
        
        # Create Tenant
        st.subheader("Create New Tenant")
        with st.form("create_tenant"):
            col1, col2 = st.columns(2)
            name = col1.text_input("Tenant Name (e.g. Acme Corp)")
            slug = col2.text_input("Slug (subdomain)", help="e.g. acme").lower()
            apps = st.multiselect("Enabled Apps", ["inventory", "crm", "payroll"])
            
            submitted = st.form_submit_button("Provision Tenant")
            
            if submitted:
                if not name or not slug:
                    st.error("Name and Slug are required")
                else:
                    payload = {
                        "name": name,
                        "slug": slug,
                        "enabled_apps": apps,
                        "settings": {}
                    }
                    try:
                        res = requests.post(f"{API_BASE}/master/tenants/", json=payload)
                        if res.status_code == 200:
                            st.success(f"Tenant '{name}' created! Database provisioning in background...")
                            st.info(f"You can now access this tenant at: {slug}.localhost")
                        else:
                            st.error(f"Error: {res.text}")
                    except Exception as e:
                        st.error(f"Connection Error: {e}")

        st.divider()
        st.subheader("Existing Tenants")
        try:
            res = requests.get(f"{API_BASE}/master/tenants/")
            if res.status_code == 200:
                tenants = res.json()
                if tenants:
                    # Convert to DataFrame for better display
                    import pandas as pd
                    df = pd.DataFrame(tenants)
                    st.dataframe(df, use_container_width=True)
                else:
                    st.info("No tenants found.")
            else:
                st.error(f"Error fetching tenants: {res.text}")
        except Exception as e:
            st.error(f"Connection Error: {e}")

elif role == "Tenant User":
    st.header("🏢 Tenant Portal")
    
    # Tenant Context
    tenant_slug = st.sidebar.text_input("Enter Tenant Slug", value="acme", help="The subdomain of the tenant you want to access")
    
    if not tenant_slug:
        st.warning("Please enter a tenant slug to proceed.")
        st.stop()

    # Construct Tenant URL (for display/logic)
    tenant_host = f"{tenant_slug}.localhost:8000"
    
    st.info(f"Accessing Tenant Context: **{tenant_host}**")

    tab1, tab2, tab3 = st.tabs(["Login", "Register", "Dashboard"])

    with tab2:
        st.subheader("Register New User")
        with st.form("register_user"):
            new_email = st.text_input("Email")
            new_name = st.text_input("Full Name")
            new_pass = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign Up")
            
            if submitted:
                payload = {"email": new_email, "full_name": new_name, "password": new_pass}
                headers = {"Host": tenant_host}
                try:
                    res = requests.post(f"{API_BASE}/api/v1/users", json=payload, headers=headers)
                    if res.status_code == 200:
                        st.success("User created! Please login.")
                    else:
                        st.error(f"Error: {res.text}")
                except Exception as e:
                    st.error(f"Connection Error: {e}")

    with tab1:
        st.subheader("Login")
        with st.form("login_user"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login")
            
            if submitted:
                payload = {"email": email, "password": password}
                headers = {"Host": tenant_host}
                try:
                    res = requests.post(f"{API_BASE}/api/v1/login", json=payload, headers=headers)
                    if res.status_code == 200:
                        data = res.json()
                        st.session_state.user_token = data # In real app, this would be a token
                        st.session_state.user_info = data
                        st.session_state.current_tenant = tenant_slug
                        st.success(f"Welcome {data['full_name']}!")
                        st.rerun()
                    else:
                        st.error(f"Login failed: {res.text}")
                except Exception as e:
                    st.error(f"Connection Error: {e}")

    with tab3:
        if "user_info" in st.session_state and st.session_state.get("current_tenant") == tenant_slug:
            user = st.session_state.user_info
            st.write(f"Logged in as: **{user['full_name']}**")
            
            st.divider()
            st.subheader("Tenant Products")
            
            # List Products
            headers = {"Host": tenant_host}
            try:
                res = requests.get(f"{API_BASE}/api/v1/products", headers=headers)
                if res.status_code == 200:
                    products = res.json()
                    if products:
                        st.dataframe(products)
                    else:
                        st.info("No products found.")
                elif res.status_code == 403:
                     st.warning("This tenant does not have the 'Inventory' module enabled.")
                else:
                    st.error(f"Error fetching products: {res.text}")
            except Exception as e:
                st.error(f"Error: {e}")

            st.divider()
            st.subheader("Add Product")
            with st.form("add_product"):
                p_name = st.text_input("Product Name")
                p_price = st.number_input("Price", min_value=0)
                submitted = st.form_submit_button("Add")
                
                if submitted:
                    payload = {"name": p_name, "price": int(p_price)}
                    try:
                        res = requests.post(f"{API_BASE}/api/v1/products", json=payload, headers=headers)
                        if res.status_code == 200:
                            st.success("Product added!")
                            st.rerun()
                        else:
                            st.error(f"Error: {res.text}")
                    except Exception as e:
                        st.error(f"Error: {e}")
            
            if st.button("Logout"):
                del st.session_state.user_info
                st.rerun()
        else:
            st.info("Please login to view the dashboard.")
