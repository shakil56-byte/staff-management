import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime, timedelta
import hashlib

# Page config
st.set_page_config(page_title="স্টাফ ম্যানেজমেন্ট সিস্টেম", layout="wide")

# ============ DATA FILES ============
USERS_FILE = "users.json"
ATTENDANCE_FILE = "attendance.csv"
SALARY_FILE = "salary.csv"

# Initialize files if they don't exist
def init_files():
    if not os.path.exists(USERS_FILE):
        default_users = {
            "admin": hashlib.sha256("admin123".encode()).hexdigest(),
            "staff1": hashlib.sha256("staff123".encode()).hexdigest(),
            "staff2": hashlib.sha256("staff123".encode()).hexdigest()
        }
        with open(USERS_FILE, 'w') as f:
            json.dump(default_users, f)
    
    if not os.path.exists(ATTENDANCE_FILE):
        df = pd.DataFrame(columns=['স্টাফ_নাম', 'তারিখ', 'আসার_সময়', 'যাওয়ার_সময়', 'স্ট্যাটাস'])
        df.to_csv(ATTENDANCE_FILE, index=False)
    
    if not os.path.exists(SALARY_FILE):
        df = pd.DataFrame(columns=['স্টাফ_নাম', 'মাসিক_বেতন', 'উপস্থিত_দিন', 'বোনাস', 'সর্বমোট_বেতন', 'মাস_সাল'])
        df.to_csv(SALARY_FILE, index=False)

init_files()

# ============ AUTHENTICATION FUNCTIONS ============
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(username, password):
    with open(USERS_FILE, 'r') as f:
        users = json.load(f)
    return username in users and users[username] == hash_password(password)

def get_user_type(username):
    return "admin" if username == "admin" else "staff"

# ============ ATTENDANCE FUNCTIONS ============
def record_attendance(staff_name, check_in_time=None, check_out_time=None):
    df = pd.read_csv(ATTENDANCE_FILE)
    today = datetime.now().strftime("%Y-%m-%d")
    
    # Check if entry exists for today
    existing = df[(df['স্টাফ_নাম'] == staff_name) & (df['তারিখ'] == today)]
    
    if check_in_time and not existing.empty:
        # Update check-out time
        df.loc[(df['স্টাফ_নাম'] == staff_name) & (df['তারিখ'] == today), 'যাওয়ার_সময়'] = check_out_time
        df.loc[(df['স্টাফ_নাম'] == staff_name) & (df['তারিখ'] == today), 'স্ট্যাটাস'] = 'সম্পূর্ণ'
    else:
        # Add new check-in entry
        new_entry = {
            'স্টাফ_নাম': staff_name,
            'তারিখ': today,
            'আসার_সময়': check_in_time,
            'যাওয়ার_সময়': '',
            'স্ট্যাটাস': 'চলমান'
        }
        df = pd.concat([df, pd.DataFrame([new_entry])], ignore_index=True)
    
    df.to_csv(ATTENDANCE_FILE, index=False)
    return True

def get_attendance_stats(staff_name=None, month=None):
    df = pd.read_csv(ATTENDANCE_FILE)
    
    if staff_name:
        df = df[df['স্টাফ_নাম'] == staff_name]
    
    if month:
        df['তারিখ'] = pd.to_datetime(df['তারিখ'])
        df = df[df['তারিখ'].dt.to_period('M') == month]
    
    present_days = df[df['স্ট্যাটাস'] == 'সম্পূর্ণ'].shape[0] + df[df['স্ট্যাটাস'] == 'চলমান'].shape[0]
    return {
        'মোট_দিন': present_days,
        'সম্পূর্ণ_দিন': df[df['স্ট্যাটাস'] == 'সম্পূর্ণ'].shape[0]
    }

# ============ SALARY FUNCTIONS ============
def calculate_salary(staff_name, base_salary, month=None):
    if not month:
        month = pd.Period(datetime.now(), freq='M')
    
    stats = get_attendance_stats(staff_name, month)
    present_days = stats['মোট_দিন']
    
    # Assume 26 working days per month
    daily_rate = base_salary / 26
    earned_salary = daily_rate * present_days
    
    return {
        'উপস্থিত_দিন': present_days,
        'বেতন': round(earned_salary, 2)
    }

def update_salary(staff_name, base_salary, bonus=0, month=None):
    df = pd.read_csv(SALARY_FILE)
    
    if not month:
        month = datetime.now().strftime("%Y-%m")
    
    calc = calculate_salary(staff_name, base_salary, pd.Period(month, freq='M'))
    earned_salary = calc['বেতন']
    total_salary = earned_salary + bonus
    
    # Remove old entry if exists
    df = df[~((df['স্টাফ_নাম'] == staff_name) & (df['মাস_সাল'] == month))]
    
    new_entry = {
        'স্টাফ_নাম': staff_name,
        'মাসিক_বেতন': base_salary,
        'উপস্থিত_দিন': calc['উপস্থিত_দিন'],
        'বোনাস': bonus,
        'সর্বমোট_বেতন': total_salary,
        'মাস_সাল': month
    }
    
    df = pd.concat([df, pd.DataFrame([new_entry])], ignore_index=True)
    df.to_csv(SALARY_FILE, index=False)
    return True

# ============ SESSION STATE ============
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.username = None
    st.session_state.user_type = None

# ============ LOGIN PAGE ============
def login_page():
    st.markdown("<h1 style='text-align: center; color: #2E86AB;'>স্টাফ ম্যানেজমেন্ট সিস্টেম</h1>", unsafe_allow_html=True)
    st.markdown("<h3 style='text-align: center;'>লগইন করুন</h3>", unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.write("")
        username = st.text_input("ইউজারনেম", placeholder="admin অথবা staff1")
        password = st.text_input("পাসওয়ার্ড", type="password", placeholder="পাসওয়ার্ড লিখুন")
        
        if st.button("লগইন করুন", use_container_width=True):
            if verify_password(username, password):
                st.session_state.logged_in = True
                st.session_state.username = username
                st.session_state.user_type = get_user_type(username)
                st.success(f"স্বাগতম, {username}!")
                st.rerun()
            else:
                st.error("❌ ইউজারনেম বা পাসওয়ার্ড ভুল!")
        
        st.divider()
        st.write("📝 **ডেমো অ্যাকাউন্ট:**")
        st.write("- **Admin:** admin / admin123")
        st.write("- **Staff:** staff1 / staff123")

# ============ ADMIN DASHBOARD ============
def admin_dashboard():
    st.title("📊 এডমিন ড্যাশবোর্ড")
    
    # Sidebar
    with st.sidebar:
        st.write(f"লগইনঃ **{st.session_state.username}**")
        if st.button("লগআউট করুন"):
            st.session_state.logged_in = False
            st.session_state.username = None
            st.session_state.user_type = None
            st.rerun()
    
    # Tabs
    tab1, tab2, tab3, tab4 = st.tabs(["📈 ড্যাশবোর্ড", "📝 উপস্থিতি", "💰 বেতন", "⚙️ সেটিংস"])
    
    # TAB 1: Dashboard
    with tab1:
        col1, col2, col3 = st.columns(3)
        
        attendance_df = pd.read_csv(ATTENDANCE_FILE)
        salary_df = pd.read_csv(SALARY_FILE)
        
        with col1:
            st.metric("মোট স্টাফ", len(attendance_df['স্টাফ_নাম'].unique()))
        with col2:
            st.metric("আজ উপস্থিত", len(attendance_df[attendance_df['তারিখ'] == datetime.now().strftime("%Y-%m-%d")]))
        with col3:
            st.metric("এই মাসের রেকর্ড", len(attendance_df))
        
        st.subheader("📊 সর্বশেষ উপস্থিতি")
        st.dataframe(attendance_df.tail(10), use_container_width=True)
    
    # TAB 2: Attendance
    with tab2:
        st.subheader("📅 উপস্থিতি রেকর্ড")
        attendance_df = pd.read_csv(ATTENDANCE_FILE)
        
        # Filter options
        col1, col2 = st.columns(2)
        with col1:
            staff_filter = st.selectbox("স্টাফ নির্বাচন করুন", 
                                       ['সবাই'] + list(attendance_df['স্টাফ_নাম'].unique()))
        with col2:
            date_range = st.date_input("তারিখ নির্বাচন করুন", 
                                      value=(datetime.now() - timedelta(days=30), datetime.now()))
        
        filtered_df = attendance_df.copy()
        filtered_df['তারিখ'] = pd.to_datetime(filtered_df['তারিখ'])
        
        if staff_filter != 'সবাই':
            filtered_df = filtered_df[filtered_df['স্টাফ_নাম'] == staff_filter]
        
        filtered_df = filtered_df[(filtered_df['তারিখ'] >= pd.Timestamp(date_range[0])) & 
                                 (filtered_df['তারিখ'] <= pd.Timestamp(date_range[1]))]
        
        st.dataframe(filtered_df, use_container_width=True)
        
        # Statistics
        if not filtered_df.empty:
            st.subheader("📊 পরিসংখ্যান")
            stats = filtered_df.groupby('স্টাফ_নাম').size()
            st.bar_chart(stats)
    
    # TAB 3: Salary
    with tab3:
        st.subheader("💰 বেতন ব্যবস্থাপনা")
        salary_df = pd.read_csv(SALARY_FILE)
        
        if not salary_df.empty:
            st.dataframe(salary_df, use_container_width=True)
        else:
            st.info("এখনো কোন বেতন রেকর্ড নেই")
        
        st.divider()
        st.subheader("➕ নতুন বেতন যোগ করুন")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            staff_name = st.text_input("স্টাফের নাম")
        with col2:
            base_salary = st.number_input("মাসিক বেতন", min_value=0, step=500)
        with col3:
            bonus = st.number_input("বোনাস", min_value=0, step=100)
        
        if st.button("বেতন যোগ করুন"):
            if staff_name:
                update_salary(staff_name, base_salary, bonus)
                st.success(f"✅ {staff_name} এর বেতন যোগ হয়েছে")
                st.rerun()
            else:
                st.error("স্টাফের নাম লিখুন")
    
    # TAB 4: Settings
    with tab4:
        st.subheader("⚙️ সেটিংস")
        
        if st.button("সব ডাটা ডাউনলোড করুন"):
            st.download_button(
                label="উপস্থিতি ডাউনলোড করুন",
                data=pd.read_csv(ATTENDANCE_FILE).to_csv(index=False),
                file_name=f"attendance_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )
            st.download_button(
                label="বেতন ডাউনলোড করুন",
                data=pd.read_csv(SALARY_FILE).to_csv(index=False),
                file_name=f"salary_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv"
            )

# ============ STAFF DASHBOARD ============
def staff_dashboard():
    st.title("👤 স্টাফ পেজ")
    
    # Sidebar
    with st.sidebar:
        st.write(f"স্বাগতম: **{st.session_state.username}**")
        if st.button("লগআউট করুন"):
            st.session_state.logged_in = False
            st.session_state.username = None
            st.session_state.user_type = None
            st.rerun()
    
    tab1, tab2 = st.tabs(["⏱️ আসা-যাওয়া", "📊 আমার রেকর্ড"])
    
    # TAB 1: Check In/Out
    with tab1:
        st.subheader("⏱️ উপস্থিতি রেজিস্টার করুন")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("✅ অফিসে আসার সময় রেকর্ড করুন", use_container_width=True):
                current_time = datetime.now().strftime("%H:%M:%S")
                record_attendance(st.session_state.username, check_in_time=current_time)
                st.success(f"✅ আসার সময় রেকর্ড হয়েছে: {current_time}")
        
        with col2:
            if st.button("❌ অফিস ছাড়ার সময় রেকর্ড করুন", use_container_width=True):
                current_time = datetime.now().strftime("%H:%M:%S")
                record_attendance(st.session_state.username, check_in_time=None, check_out_time=current_time)
                st.success(f"❌ যাওয়ার সময় রেকর্ড হয়েছে: {current_time}")
        
        # Today's status
        st.divider()
        attendance_df = pd.read_csv(ATTENDANCE_FILE)
        today_records = attendance_df[(attendance_df['স্টাফ_নাম'] == st.session_state.username) & 
                                      (attendance_df['তারিখ'] == datetime.now().strftime("%Y-%m-%d"))]
        
        if not today_records.empty:
            st.info("📅 আজকের রেকর্ড:")
            st.dataframe(today_records, use_container_width=True)
        else:
            st.warning("আজ এখনো কোন রেকর্ড নেই")
    
    # TAB 2: My Records
    with tab2:
        st.subheader("📊 আমার উপস্থিতি রেকর্ড")
        
        attendance_df = pd.read_csv(ATTENDANCE_FILE)
        my_records = attendance_df[attendance_df['স্টাফ_নাম'] == st.session_state.username]
        
        if not my_records.empty:
            # Stats
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("মোট উপস্থিত", len(my_records))
            with col2:
                st.metric("সম্পূর্ণ দিন", len(my_records[my_records['স্ট্যাটাস'] == 'সম্পূর্ণ']))
            with col3:
                st.metric("চলমান", len(my_records[my_records['স্ট্যাটাস'] == 'চলমান']))
            
            st.divider()
            st.dataframe(my_records, use_container_width=True)
        else:
            st.info("এখনো কোন রেকর্ড নেই")

# ============ MAIN APP ============
if not st.session_state.logged_in:
    login_page()
else:
    if st.session_state.user_type == "admin":
        admin_dashboard()
    else:
        staff_dashboard()
