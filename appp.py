import streamlit as st
import json
import os
import hashlib
from datetime import datetime

# ==========================================
# 1. CORE SYSTEM LOGIC (Backend)
# ==========================================
DATA_FILE = "rickshaw_data_web.json"
AUDIT_FILE = "audit_history_web.txt"
DEFAULT_PARTNERS = ["Jazib Ali", "M. Abdullah Ch", "Agha Changaiz Khan"]

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r') as file:
            data = json.load(file)
            # Ensure new keys exist for older saves
            if "investments" not in data:
                data["investments"] = {p: 0.0 for p in data.get("partners_list", [])}
            if "drivers" not in data:
                data["drivers"] = {}
            return data
            
    # First time setup
    profiles, users, investments = {}, {}, {}
    for p in DEFAULT_PARTNERS:
        profiles[p] = {"name": p, "photo_path": "Empty", "contact": "Not Set", "role": "Partner/Owner"}
        users[p] = {"pin": "0000", "is_new": True}
        investments[p] = 0.0
        
    return {
        "vehicles": {}, 
        "profiles": profiles, 
        "partners_list": DEFAULT_PARTNERS, 
        "users": users,
        "investments": investments,
        "drivers": {} # New Database for Drivers
    }

def save_data(data):
    with open(DATA_FILE, 'w') as file:
        json.dump(data, file, indent=4)

def write_audit_log(user, message):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    user_tag = f"[{user}]" if user else "[SYSTEM]"
    raw_string = f"[{timestamp}] {user_tag} {message}"
    signature = hashlib.md5(raw_string.encode()).hexdigest()[:8]
    with open(AUDIT_FILE, 'a') as file:
        file.write(f"{raw_string} | Hash: {signature}\n")

# Initialize session state
if 'app_data' not in st.session_state:
    st.session_state.app_data = load_data()
if 'current_user' not in st.session_state:
    st.session_state.current_user = None

data = st.session_state.app_data

# ==========================================
# 2. USER INTERFACE (Frontend)
# ==========================================
st.set_page_config(page_title="Rickshaw Hisaab", page_icon="🛺", layout="centered")

# --- LOGIN SCREEN ---
if st.session_state.current_user is None:
    st.title("🛺 Rickshaw Hisaab")
    st.subheader("Owners Portal Login")
    
    user_list = list(data["users"].keys())
    
    if not user_list:
        st.error("No active partners found. System locked.")
    else:
        display_users = []
        for u in user_list:
            icon = "🖼️" if data["profiles"][u].get("photo_path", "Empty") == "Empty" else "📸"
            display_users.append(f"{icon} {u}")
            
        selected_display = st.selectbox("Select Your Profile", display_users)
        selected_user = selected_display.split(" ", 1)[1] 
        
        entered_pin = st.text_input("Enter 4-Digit PIN", type="password")
        
        if st.button("Log In", use_container_width=True):
            if entered_pin == data["users"][selected_user]["pin"]:
                st.session_state.current_user = selected_user
                st.rerun()
            else:
                st.error("❌ Incorrect PIN.")

# --- MAIN APP (LOGGED IN) ---
else:
    current_user = st.session_state.current_user
    
    # Check if they need to change their default PIN
    if data["users"].get(current_user, {}).get("is_new", False):
        st.warning("⚠️ Security Alert: You are using the temporary PIN (0000). Please set a new one.")
        new_pin = st.text_input("New 4-Digit PIN", type="password", max_chars=4)
        confirm_pin = st.text_input("Confirm New PIN", type="password", max_chars=4)
        
        if st.button("Update PIN", type="primary"):
            if len(new_pin) == 4 and new_pin.isdigit() and new_pin == confirm_pin:
                data["users"][current_user]["pin"] = new_pin
                data["users"][current_user]["is_new"] = False
                save_data(data)
                write_audit_log(current_user, "Changed their PIN.")
                st.success("✅ PIN updated successfully!")
                st.rerun()
            else:
                st.error("❌ PINs must match and be exactly 4 numbers.")
                
    # Normal App Operation
    else:
        st.sidebar.title(f"👤 {current_user}")
        menu = st.sidebar.radio("Navigation", [
            "📝 Add Daily Record", 
            "💰 My Dashboard", 
            "📊 Financial Reports",
            "💼 Investments & Capital",
            "🚙 Manage Fleet",
            "🧑‍✈️ Manage Drivers",
            "🤝 Manage Partners",
            "🔒 Audit Log"
        ])
        
        if st.sidebar.button("🚪 Log Out"):
            st.session_state.current_user = None
            st.rerun()

        # --- MENU: ADD RECORD ---
        if menu == "📝 Add Daily Record":
            st.header("Add Daily Record")
            
            if not data["vehicles"]:
                st.warning("You need to add a vehicle to the fleet first in 'Manage Fleet'!")
            elif not data["drivers"]:
                st.warning("⚠️ You must add at least one Driver in 'Manage Drivers' before logging a trip!")
            elif not data["partners_list"]:
                st.error("No active partners to split profits with!")
            else:
                with st.form("add_record_form"):
                    vid = st.selectbox("Select Vehicle", list(data["vehicles"].keys()))
                    driver_selected = st.selectbox("Select Driver for this Trip", list(data["drivers"].keys()))
                    record_date = st.date_input("Date")
                    
                    st.divider()
                    rev = st.number_input("Gross Revenue (Rs)", min_value=0.0, step=100.0)
                    fuel = st.number_input("Fuel Cost (Rs)", min_value=0.0, step=50.0)
                    liters = st.number_input("Fuel Consumed (Liters)", min_value=0.0, step=1.0)
                    dist = st.number_input("Distance Driven (km)", min_value=0.0, step=1.0)
                    maint = st.number_input("Maintenance/Wear & Tear (Rs)", min_value=0.0, step=100.0)
                    
                    submitted = st.form_submit_button("Save Record", type="primary")
                    
                    if submitted:
                        net = rev - fuel
                        driver_cut = net * 0.50
                        pool = driver_cut - maint
                        share = pool / len(data["partners_list"])
                        mileage = (dist / liters) if liters > 0 else 0
                        
                        record = {
                            "date": str(record_date), 
                            "driver_name": driver_selected,
                            "gross_revenue": rev, 
                            "fuel_cost": fuel,
                            "fuel_liters": liters, 
                            "distance_km": dist, 
                            "mileage_km_per_liter": round(mileage, 2),
                            "wear_and_tear_cost": maint, 
                            "driver_payout": driver_cut, 
                            "partners_pool_net": pool, 
                            "individual_shares": {p: round(share, 2) for p in data["partners_list"]}
                        }
                        
                        data["vehicles"][vid]["records"].append(record)
                        save_data(data)
                        write_audit_log(current_user, f"ADDED RECORD | Veh: {vid} | Driver: {driver_selected} | Gross: Rs{rev}")
                        st.success("✅ Daily record saved securely!")

        # --- MENU: MY DASHBOARD ---
        elif menu == "💰 My Dashboard":
            st.header("Personal Dashboard")
            total_earned = 0
            my_investment = data["investments"].get(current_user, 0.0)
            
            st.info(f"**Your Initial Investment:** Rs {my_investment:,.2f}")
            
            for vid, v_data in data["vehicles"].items():
                records = v_data.get("records", [])
                vid_earned = sum(r.get("individual_shares", {}).get(current_user, 0) for r in records)
                if vid_earned > 0:
                    st.metric(label=f"Earnings from {vid}", value=f"Rs {vid_earned:,.2f}")
                    total_earned += vid_earned
                    
            st.divider()
            st.metric(label="Total Lifetime Earnings", value=f"Rs {total_earned:,.2f}")

        # --- MENU: FINANCIAL REPORTS ---
        elif menu == "📊 Financial Reports":
            st.header("Financial Reports")
            if not data["vehicles"]:
                st.info("No vehicles in the system yet.")
            else:
                vid = st.selectbox("Select Vehicle to View", ["All Vehicles"] + list(data["vehicles"].keys()))
                
                records = []
                if vid == "All Vehicles":
                    for v_data in data["vehicles"].values():
                        records.extend(v_data.get("records", []))
                else:
                    records = data["vehicles"][vid].get("records", [])
                
                if not records:
                    st.info("No records found.")
                else:
                    tab1, tab2, tab3 = st.tabs(["💰 Income", "📉 Expenditure", "🤝 Partner Splits"])
                    
                    with tab1:
                        total_gross = sum(r['gross_revenue'] for r in records)
                        st.metric("Total Gross Revenue", f"Rs {total_gross:,.2f}")
                        st.write("This is the total amount collected before any deductions.")
                        
                    with tab2:
                        total_fuel = sum(r['fuel_cost'] for r in records)
                        total_maint = sum(r['wear_and_tear_cost'] for r in records)
                        total_driver = sum(r['driver_payout'] for r in records)
                        total_exp = total_fuel + total_maint + total_driver
                        
                        st.metric("Total Business Expenditure", f"Rs {total_exp:,.2f}")
                        st.write(f"- **Fuel Costs:** Rs {total_fuel:,.2f}")
                        st.write(f"- **Wear & Tear / Maintenance:** Rs {total_maint:,.2f}")
                        st.write(f"- **Driver Payouts:** Rs {total_driver:,.2f}")
                        
                    with tab3:
                        partner_totals = {}
                        for r in records:
                            for p_name, p_share in r['individual_shares'].items():
                                partner_totals[p_name] = partner_totals.get(p_name, 0) + p_share
                        
                        st.subheader("Total Lifetime Partner Earnings")
                        for partner, total in partner_totals.items():
                            st.write(f"**{partner}:** Rs {total:,.2f}")

        # --- MENU: INVESTMENTS & CAPITAL ---
        elif menu == "💼 Investments & Capital":
            st.header("Business Investments")
            
            total_investment = sum(data["investments"].values())
            st.metric("Total Fleet Capital (All Partners)", f"Rs {total_investment:,.2f}")
            st.divider()
            
            st.subheader("Individual Partner Investments")
            for p_name in data["partners_list"]:
                st.write(f"**{p_name}:** Rs {data['investments'].get(p_name, 0.0):,.2f}")
                
            st.divider()
            st.subheader("Update Investment")
            with st.form("update_investment"):
                target_partner = st.selectbox("Select Partner", data["partners_list"])
                new_amount = st.number_input("New Total Investment Amount (Rs)", min_value=0.0, step=1000.0)
                if st.form_submit_button("Update"):
                    data["investments"][target_partner] = new_amount
                    save_data(data)
                    write_audit_log(current_user, f"Updated {target_partner}'s investment to Rs{new_amount}")
                    st.success("✅ Investment updated successfully!")
                    st.rerun()

        # --- MENU: MANAGE FLEET ---
        elif menu == "🚙 Manage Fleet":
            st.header("Manage Fleet")
            new_vid = st.text_input("New Vehicle Registration (e.g., RIK-1234)").strip().upper()
            if st.button("Add Vehicle", type="primary"):
                if new_vid and new_vid not in data["vehicles"]:
                    data["vehicles"][new_vid] = {"records": []}
                    save_data(data)
                    write_audit_log(current_user, f"NEW VEHICLE ADDED: {new_vid}")
                    st.success(f"✅ Vehicle {new_vid} added!")
                else:
                    st.error("Invalid or duplicate registration.")

        # --- MENU: MANAGE DRIVERS ---
        elif menu == "🧑‍✈️ Manage Drivers":
            st.header("Driver Database")
            
            tab1, tab2 = st.tabs(["📋 View/Edit Drivers", "➕ Add New Driver"])
            
            with tab1:
                if not data["drivers"]:
                    st.info("No drivers have been added to the system yet.")
                else:
                    selected_driver = st.selectbox("Select Driver", list(data["drivers"].keys()))
                    d_info = data["drivers"][selected_driver]
                    
                    with st.form("edit_driver"):
                        st.subheader(f"Editing Record: {selected_driver}")
                        d_name = st.text_input("Full Name", value=d_info.get("name", ""))
                        d_fname = st.text_input("Father's Name", value=d_info.get("father_name", ""))
                        d_cnic = st.text_input("CNIC Number", value=d_info.get("cnic", ""))
                        d_contact = st.text_input("Contact Number", value=d_info.get("contact", ""))
                        d_emergency = st.text_input("Emergency Contact", value=d_info.get("emergency", ""))
                        d_license = st.text_input("License Number", value=d_info.get("license", ""))
                        d_address = st.text_area("Home Address", value=d_info.get("address", ""))
                        
                        if st.form_submit_button("Update Driver", type="primary"):
                            data["drivers"][selected_driver] = {
                                "name": d_name, "father_name": d_fname, "cnic": d_cnic,
                                "contact": d_contact, "emergency": d_emergency, 
                                "license": d_license, "address": d_address
                            }
                            # Update dictionary key if they change the driver's core name
                            if d_name and d_name != selected_driver:
                                data["drivers"][d_name] = data["drivers"].pop(selected_driver)
                            
                            save_data(data)
                            write_audit_log(current_user, f"UPDATED DRIVER DETAILS: {d_name}")
                            st.success("✅ Driver updated securely!")
                            
            with tab2:
                with st.form("add_new_driver"):
                    st.subheader("Add Official Driver Details")
                    new_d_name = st.text_input("Full Name *")
                    new_d_fname = st.text_input("Father's Name")
                    new_d_cnic = st.text_input("CNIC Number *")
                    new_d_contact = st.text_input("Contact Number *")
                    new_d_emergency = st.text_input("Emergency Contact")
                    new_d_license = st.text_input("License Number")
                    new_d_address = st.text_area("Home Address")
                    
                    st.caption("Fields marked with * are required.")
                    
                    if st.form_submit_button("Save New Driver", type="primary"):
                        if not new_d_name or not new_d_cnic or not new_d_contact:
                            st.error("❌ Name, CNIC, and Contact Number are required!")
                        elif new_d_name in data["drivers"]:
                            st.error("❌ A driver with this exact name already exists.")
                        else:
                            data["drivers"][new_d_name] = {
                                "name": new_d_name, "father_name": new_d_fname, "cnic": new_d_cnic,
                                "contact": new_d_contact, "emergency": new_d_emergency, 
                                "license": new_d_license, "address": new_d_address
                            }
                            save_data(data)
                            write_audit_log(current_user, f"ADDED DRIVER: {new_d_name}")
                            st.success(f"✅ Driver {new_d_name} added to the company database!")

        # --- MENU: MANAGE PARTNERS ---
        elif menu == "🤝 Manage Partners":
            st.header("Manage Partners")
            
            tab1, tab2 = st.tabs(["➕ Add Partner", "❌ Remove Partner"])
            
            with tab1:
                new_name = st.text_input("New Partner's Full Name").strip()
                if st.button("Add Partner"):
                    if new_name and new_name not in data["users"]:
                        data["partners_list"].append(new_name)
                        data["profiles"][new_name] = {"name": new_name, "photo_path": "Empty", "contact": "Not Set", "role": "Partner/Owner"}
                        data["users"][new_name] = {"pin": "0000", "is_new": True}
                        data["investments"][new_name] = 0.0
                        save_data(data)
                        write_audit_log(current_user, f"NEW PARTNER ADDED: {new_name}")
                        st.success(f"✅ {new_name} added! Temporary PIN is 0000.")
                        st.rerun()
                    else:
                        st.error("Name is empty or already exists.")
                        
            with tab2:
                st.warning("Removing a partner prevents them from logging in and excludes them from future profits. Past records remain unchanged.")
                remove_target = st.selectbox("Select Partner to Remove", data["partners_list"])
                
                if st.button("Remove Partner", type="primary"):
                    if len(data["partners_list"]) <= 1:
                        st.error("❌ Cannot remove the last partner!")
                    elif remove_target == current_user:
                        st.error("❌ You cannot remove yourself while logged in.")
                    else:
                        data["partners_list"].remove(remove_target)
                        if remove_target in data["users"]: del data["users"][remove_target]
                        if remove_target in data["profiles"]: del data["profiles"][remove_target]
                        
                        save_data(data)
                        write_audit_log(current_user, f"REMOVED PARTNER: {remove_target}")
                        st.success(f"✅ {remove_target} has been removed from the business.")
                        st.rerun()

        # --- MENU: AUDIT LOG ---
        elif menu == "🔒 Audit Log":
            st.header("Immutable Audit History")
            if os.path.exists(AUDIT_FILE):
                with open(AUDIT_FILE, 'r') as file:
                    st.text_area("Log Data", file.read(), height=400, disabled=True)
            else:
                st.info("No audit history yet.")
