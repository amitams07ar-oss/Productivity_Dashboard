import streamlit as st
import pandas as pd
st.set_page_config(
    page_title="LC-MS/MS PM Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)
from modules.validator import validate_columns
from modules.transform import transform_data
from modules.calculations import calculate_summary
from modules.dashboard import show_dashboard
from modules.charts import show_charts

def load_css():

    with open("style.css") as f:

        st.markdown(
            f"<style>{f.read()}</style>",
            unsafe_allow_html=True,
        )

load_css()
# ==========================================================
# PAGE CONFIGURATION
# ==========================================================

st.set_page_config(
    page_title="LC-MS/MS PM Utilization Dashboard",
    page_icon="📊",
    layout="wide"
)

# ==========================================================
# TITLE
# ==========================================================

st.title("📊 LC-MS/MS PM Utilization Dashboard")

st.markdown(
    "Upload the **Report_Injection** Excel file to generate PM-wise utilization statistics."
)

st.divider()

# ==========================================================
# FILE UPLOAD
# ==========================================================

uploaded_file = st.file_uploader(
    "Upload Report_Injection.xlsx",
    type=["xlsx"]
)

# ==========================================================
# STOP IF NO FILE
# ==========================================================

if uploaded_file is None:
    st.info("Please upload an Excel file to continue.")
    st.stop()

# ==========================================================
# READ FILE
# ==========================================================

try:

    df = pd.read_excel(uploaded_file)

except Exception as e:

    st.error("Unable to read Excel file.")
    st.exception(e)
    st.stop()

# ==========================================================
# VALIDATE FILE
# ==========================================================

valid, missing_columns = validate_columns(df)

if not valid:

    st.error("Required columns are missing.")

    st.write("Missing Columns:")

    for col in missing_columns:
        st.write(f"• {col}")

    st.stop()

# ==========================================================
# TRANSFORM DATA
# ==========================================================

df = transform_data(df)

# ==========================================================
# SUMMARY CARDS
# ==========================================================

summary = calculate_summary(df)

st.subheader("Overall Statistics")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        "Total Runs",
        f"{summary['Total Runs']:,}"
    )

with col2:
    st.metric(
        "Total Injections",
        f"{summary['Total Injections']:,}"
    )

with col3:
    total_utilization_hours = (
        summary["Total Utilization"] / 60
    )

    st.metric(
        "Total Utilization (Hrs)",
        f"{total_utilization_hours:,.2f}"
    )

with col4:
    st.metric(
        "Total PM",
        summary["Total PM"]
    )

st.divider()

# ==========================================================
# DEBUG (Remove Later)
# ==========================================================

with st.expander("Debug Information"):

    st.write("Project Type")

    st.write(
        df["Project Type"]
        .value_counts()
    )

    st.write("Datafile Category")

    st.write(
        df["Datafile Category"]
        .value_counts()
    )

    st.write("PM List")

    st.write(
        sorted(
            df["ForPM"]
            .dropna()
            .unique()
        )
    )

st.divider()

# ==========================================================
# DASHBOARD
# ==========================================================

show_dashboard(df)
st.divider()

show_charts(df)
st.subheader("Run Records Check")

run_check = df[
    df["Datafile"]
    .astype(str)
    .str.contains("RUN", case=False, na=False)
]

st.dataframe(
    run_check[
        [
            "ForPM",
            "ProjectNo",
            "Datafile",
            "Project Type",
            "Datafile Category"
        ]
    ],
    use_container_width=True
)