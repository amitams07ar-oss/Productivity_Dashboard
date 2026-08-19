
import streamlit as st
import pandas as pd

# Optional AgGrid support
try:
    from st_aggrid import AgGrid, GridOptionsBuilder
    AGGRID_AVAILABLE = True
except ImportError:
    AGGRID_AVAILABLE = False


# ==========================================================
# CONSTANTS
# ==========================================================

EDITABLE_MAPPING_COLUMNS = [
    "No. of Instruments",
    "Days (Working)",
    "Days (Month)"
]

CALCULATED_COLUMNS = [
    "Utilization Per Instrument",
    "Per day utilization per instrument (working days)",
    "Per day utilization per instrument (whole month)"
]

INSTRUMENT_TABLE_COLUMNS = [
    "Instrument Category", "Runs", "Injections", "Utilization (Hrs)",
    "No. of Instruments", "Utilization Per Instrument",
    "Days (Working)", "Per day utilization per instrument (working days)",
    "Days (Month)", "Per day utilization per instrument (whole month)"
]

PM_TABLE_COLUMNS = [
    "ForPM", "Runs", "Injections", "Utilization (Hrs)",
    "No. of Instruments", "Utilization Per Instrument",
    "Days (Working)", "Per day utilization per instrument (working days)",
    "Days (Month)", "Per day utilization per instrument (whole month)"
]


# ==========================================================
# COMMON HELPERS
# ==========================================================

def normalize_column_name(column):
    return (
        str(column).strip().lower()
        .replace("_", " ")
        .replace("-", " ")
    )


def find_import_column(df, required_name):
    target = normalize_column_name(required_name)
    for column in df.columns:
        if normalize_column_name(column) == target:
            return column
    return None


def create_group_summary(df, group_column):
    if df.empty:
        return pd.DataFrame(
            columns=[group_column, "Runs", "Injections", "Utilization (Hrs)"]
        )

    # Use Run when available; otherwise Datafile
    run_col = "Run" if "Run" in df.columns else "Datafile"

    summary = (
        df.groupby(group_column, as_index=False)
        .agg(
            Runs=(run_col, "count"),
            Injections=("NoofInjection", "sum"),
            Utilization=("Total Time", "sum")
        )
    )

    summary["Utilization (Hrs)"] = (
        pd.to_numeric(summary["Utilization"], errors="coerce")
        .fillna(0) / 60
    ).round(2)

    summary.drop(columns=["Utilization"], inplace=True)

    summary["Runs"] = (
        pd.to_numeric(summary["Runs"], errors="coerce")
        .fillna(0).astype(int)
    )
    summary["Injections"] = (
        pd.to_numeric(summary["Injections"], errors="coerce")
        .fillna(0).astype(int)
    )

    return summary.reset_index(drop=True)


def create_total_row(df, group_column):
    if df.empty:
        return pd.DataFrame()

    total = {group_column: "TOTAL"}

    total["Runs"] = int(
        pd.to_numeric(df["Runs"], errors="coerce").fillna(0).sum()
    )
    total["Injections"] = int(
        pd.to_numeric(df["Injections"], errors="coerce").fillna(0).sum()
    )
    total["Utilization (Hrs)"] = round(
        pd.to_numeric(df["Utilization (Hrs)"], errors="coerce")
        .fillna(0).sum(), 2
    )

    # ------------------------------------------------------
    # Overall utilization per instrument
    # ------------------------------------------------------
    total_instruments = 0

    if "No. of Instruments" in df.columns:
        total_instruments = pd.to_numeric(
            df["No. of Instruments"], errors="coerce"
        ).fillna(0).sum()

        total["No. of Instruments"] = round(
            total_instruments, 0
        )

    if total_instruments > 0:
        total["Utilization Per Instrument"] = round(
            total["Utilization (Hrs)"] / total_instruments,
            2
        )
    else:
        total["Utilization Per Instrument"] = 0

    if "Days (Working)" in df.columns:
        total["Days (Working)"] = "TOTAL"

    if "Per day utilization per instrument (working days)" in df.columns:
        # Use the total utilization-per-instrument value,
        # not the sum of individual daily values.
        working_days = pd.to_numeric(
            df["Days (Working)"], errors="coerce"
        ).dropna()

        if len(working_days) > 0 and working_days.iloc[0] > 0:
            total["Per day utilization per instrument (working days)"] = round(
                total["Utilization Per Instrument"] / working_days.iloc[0],
                2
            )
        else:
            total["Per day utilization per instrument (working days)"] = 0

    if "Days (Month)" in df.columns:
        total["Days (Month)"] = "TOTAL"

    if "Per day utilization per instrument (whole month)" in df.columns:
        # Use the total utilization-per-instrument value,
        # not the sum of individual monthly values.
        month_days = pd.to_numeric(
            df["Days (Month)"], errors="coerce"
        ).dropna()

        if len(month_days) > 0 and month_days.iloc[0] > 0:
            total["Per day utilization per instrument (whole month)"] = round(
                total["Utilization Per Instrument"] / month_days.iloc[0],
                2
            )
        else:
            total["Per day utilization per instrument (whole month)"] = 0

    return pd.DataFrame([total])


def create_mapping_signature(mapping, key_column):
    if mapping is None or mapping.empty:
        return tuple()

    cols = [
        key_column,
        "No. of Instruments",
        "Days (Working)",
        "Days (Month)"
    ]

    temp = mapping[cols].copy()
    temp[key_column] = temp[key_column].astype(str).str.strip()

    for col in EDITABLE_MAPPING_COLUMNS:
        temp[col] = pd.to_numeric(temp[col], errors="coerce")

    temp = temp.fillna("__BLANK__")
    temp = temp.sort_values(key_column)

    return tuple(
        tuple(row)
        for row in temp.itertuples(index=False, name=None)
    )


def validate_mapping_values(df):
    messages = []

    for col in EDITABLE_MAPPING_COLUMNS:
        values = df[col]
        numeric = pd.to_numeric(values, errors="coerce")

        if (values.notna() & numeric.isna()).any():
            messages.append(f"{col}: numeric values only.")

        if (numeric.notna() & (numeric <= 0)).any():
            messages.append(f"{col}: value must be greater than 0.")

    return messages


# ==========================================================
# INSTRUMENT MAPPING
# ==========================================================

def initialize_instrument_mapping(df):
    if "Instrument Category" not in df.columns:
        return pd.DataFrame(columns=[
            "Instrument Category", "No. of Instruments",
            "Days (Working)", "Days (Month)"
        ])

    categories = (
        df["Instrument Category"].dropna().astype(str).str.strip()
    )
    categories = sorted(categories[categories != ""].unique())

    return pd.DataFrame({
        "Instrument Category": categories,
        "No. of Instruments": pd.NA,
        "Days (Working)": pd.NA,
        "Days (Month)": pd.NA
    })


def import_instrument_mapping(uploaded_file):
    try:
        imported = pd.read_excel(uploaded_file)
    except Exception as e:
        return None, f"Unable to read Excel file: {e}"

    required = [
        "Instrument Category",
        "No. of Instruments",
        "Days (Working)",
        "Days (Month)"
    ]

    rename = {}
    missing = []

    for req in required:
        found = find_import_column(imported, req)
        if found is None:
            missing.append(req)
        else:
            rename[found] = req

    if missing:
        return None, "Missing required columns: " + ", ".join(missing)

    mapping = imported[list(rename.keys())].rename(columns=rename).copy()
    mapping["Instrument Category"] = (
        mapping["Instrument Category"].astype(str).str.strip()
    )
    mapping = mapping[mapping["Instrument Category"] != ""]

    for col in EDITABLE_MAPPING_COLUMNS:
        mapping[col] = pd.to_numeric(mapping[col], errors="coerce")

    if mapping[EDITABLE_MAPPING_COLUMNS].isna().any().any():
        return None, "Please enter valid numeric values. Blank values are not allowed."

    for col in EDITABLE_MAPPING_COLUMNS:
        if (mapping[col] <= 0).any():
            return None, f"Please enter valid numeric values. {col} must be greater than 0."

    mapping = (
        mapping.drop_duplicates("Instrument Category", keep="last")
        .reset_index(drop=True)
    )

    return mapping, None


def calculate_instrument_statistics(summary, mapping=None):
    result = summary.copy()

    for col in EDITABLE_MAPPING_COLUMNS:
        result[col] = pd.NA

    if mapping is not None and not mapping.empty:
        lookup = mapping.set_index("Instrument Category")
        for col in EDITABLE_MAPPING_COLUMNS:
            result[col] = result["Instrument Category"].map(lookup[col])

    result["Utilization (Hrs)"] = pd.to_numeric(
        result["Utilization (Hrs)"], errors="coerce"
    ).fillna(0)

    for col in EDITABLE_MAPPING_COLUMNS:
        result[col] = pd.to_numeric(result[col], errors="coerce")

    result["Utilization Per Instrument"] = result.apply(
        lambda r: r["Utilization (Hrs)"] / r["No. of Instruments"]
        if pd.notna(r["No. of Instruments"]) and r["No. of Instruments"] > 0
        else 0, axis=1
    )

    result["Per day utilization per instrument (working days)"] = result.apply(
        lambda r: r["Utilization Per Instrument"] / r["Days (Working)"]
        if (
            pd.notna(r["Utilization Per Instrument"])
            and pd.notna(r["Days (Working)"])
            and r["Days (Working)"] > 0
        )
        else 0,
        axis=1
    )

    result["Per day utilization per instrument (whole month)"] = result.apply(
        lambda r: r["Utilization Per Instrument"] / r["Days (Month)"]
        if (
            pd.notna(r["Utilization Per Instrument"])
            and pd.notna(r["Days (Month)"])
            and r["Days (Month)"] > 0
        )
        else 0,
        axis=1
    )

    for col in CALCULATED_COLUMNS:
        result[col] = pd.to_numeric(result[col], errors="coerce").fillna(0).round(2)

    return result


# ==========================================================
# PM MAPPING
# ==========================================================

def initialize_pm_mapping(df):
    if "ForPM" not in df.columns:
        return pd.DataFrame(columns=[
            "ForPM", "No. of Instruments",
            "Days (Working)", "Days (Month)"
        ])

    pms = df["ForPM"].dropna().astype(str).str.strip()
    pms = sorted(pms[pms != ""].unique())

    return pd.DataFrame({
        "ForPM": pms,
        "No. of Instruments": pd.NA,
        "Days (Working)": pd.NA,
        "Days (Month)": pd.NA
    })


def import_pm_mapping(uploaded_file):
    try:
        imported = pd.read_excel(uploaded_file)
    except Exception as e:
        return None, f"Unable to read Excel file: {e}"

    required = [
        "ForPM",
        "No. of Instruments",
        "Days (Working)",
        "Days (Month)"
    ]

    rename = {}
    missing = []

    for req in required:
        found = find_import_column(imported, req)
        if found is None:
            missing.append(req)
        else:
            rename[found] = req

    if missing:
        return None, "Missing required columns: " + ", ".join(missing)

    mapping = imported[list(rename.keys())].rename(columns=rename).copy()
    mapping["ForPM"] = mapping["ForPM"].astype(str).str.strip()
    mapping = mapping[mapping["ForPM"] != ""]

    for col in EDITABLE_MAPPING_COLUMNS:
        mapping[col] = pd.to_numeric(mapping[col], errors="coerce")

    if mapping[EDITABLE_MAPPING_COLUMNS].isna().any().any():
        return None, "Please enter valid numeric values. Blank values are not allowed."

    for col in EDITABLE_MAPPING_COLUMNS:
        if (mapping[col] <= 0).any():
            return None, f"Please enter valid numeric values. {col} must be greater than 0."

    mapping = (
        mapping.drop_duplicates("ForPM", keep="last")
        .reset_index(drop=True)
    )

    return mapping, None


def calculate_pm_statistics(summary, mapping=None):
    result = summary.copy()

    for col in EDITABLE_MAPPING_COLUMNS:
        result[col] = pd.NA

    if mapping is not None and not mapping.empty:
        lookup = mapping.set_index("ForPM")
        for col in EDITABLE_MAPPING_COLUMNS:
            result[col] = result["ForPM"].map(lookup[col])

    result["Utilization (Hrs)"] = pd.to_numeric(
        result["Utilization (Hrs)"], errors="coerce"
    ).fillna(0)

    for col in EDITABLE_MAPPING_COLUMNS:
        result[col] = pd.to_numeric(result[col], errors="coerce")

    result["Utilization Per Instrument"] = result.apply(
        lambda r: r["Utilization (Hrs)"] / r["No. of Instruments"]
        if pd.notna(r["No. of Instruments"]) and r["No. of Instruments"] > 0
        else 0, axis=1
    )

    result["Per day utilization per instrument (working days)"] = result.apply(
        lambda r: r["Utilization Per Instrument"] / r["Days (Working)"]
        if (
            pd.notna(r["Utilization Per Instrument"])
            and pd.notna(r["Days (Working)"])
            and r["Days (Working)"] > 0
        )
        else 0,
        axis=1
    )

    result["Per day utilization per instrument (whole month)"] = result.apply(
        lambda r: r["Utilization Per Instrument"] / r["Days (Month)"]
        if (
            pd.notna(r["Utilization Per Instrument"])
            and pd.notna(r["Days (Month)"])
            and r["Days (Month)"] > 0
        )
        else 0,
        axis=1
    )

    for col in CALCULATED_COLUMNS:
        result[col] = pd.to_numeric(result[col], errors="coerce").fillna(0).round(2)

    return result


# ==========================================================
# GENERIC EDITABLE MAPPING HANDLER
# ==========================================================

def update_global_mapping(
    edited_mapping,
    global_mapping,
    key_column
):
    current_keys = (
        edited_mapping[key_column]
        .astype(str).str.strip().tolist()
    )

    old_current = global_mapping[
        global_mapping[key_column].astype(str).str.strip().isin(current_keys)
    ].copy()

    if (
        create_mapping_signature(old_current, key_column)
        == create_mapping_signature(edited_mapping, key_column)
    ):
        return global_mapping, False

    remaining = global_mapping[
        ~global_mapping[key_column].astype(str).str.strip().isin(current_keys)
    ].copy()

    updated = pd.concat(
        [remaining, edited_mapping],
        ignore_index=True
    )

    updated = (
        updated.drop_duplicates(key_column, keep="last")
        .sort_values(key_column)
        .reset_index(drop=True)
    )

    return updated, True


# ==========================================================
# COMMON DATA EDITOR CONFIG
# ==========================================================

def mapping_column_config():

    return {
        "Runs": st.column_config.NumberColumn(
            "Runs", disabled=True, format="%,d"
        ),
        "Injections": st.column_config.NumberColumn(
            "Injections", disabled=True, format="%,d"
        ),
        "Utilization (Hrs)": st.column_config.NumberColumn(
            "Utilization (Hrs)", disabled=True, format="%,.2f"
        ),
        "No. of Instruments": st.column_config.NumberColumn(
            "No. of Instruments", min_value=1, step=1, format="%,.0f"
        ),
        "Utilization Per Instrument": st.column_config.NumberColumn(
            "Utilization Per Instrument", disabled=True, format="%,.2f"
        ),
        "Days (Working)": st.column_config.NumberColumn(
            "Days (Working)", min_value=1, step=1, format="%,.0f"
        ),
        "Per day utilization per instrument (working days)": st.column_config.NumberColumn(
            "Per day utilization per instrument (working days)",
            disabled=True, format="%,.2f"
        ),
        "Days (Month)": st.column_config.NumberColumn(
            "Days (Month)", min_value=1, step=1, format="%,.0f"
        ),
        "Per day utilization per instrument (whole month)": st.column_config.NumberColumn(
            "Per day utilization per instrument (whole month)",
            disabled=True, format="%,.2f"
        )
    }


# ==========================================================
# INSTRUMENT STATISTICS
# ==========================================================

def show_instrument_statistics(filtered, section_key):

    st.markdown("### 🔬 Instrument Category Statistics")

    if "Instrument Mapping" not in st.session_state:
        st.session_state["Instrument Mapping"] = initialize_instrument_mapping(
            st.session_state.get("dashboard_master_df", filtered)
        )

    if "instrument_editor_version" not in st.session_state:
        st.session_state["instrument_editor_version"] = 0

    button_key = f"import_instrument_mapping_button_{section_key}"

    if st.button("📥 Import Instrument Mapping", key=button_key):
        st.session_state["instrument_mapping_uploader_section"] = section_key

    if st.session_state.get("instrument_mapping_uploader_section") == section_key:

        uploader_key = f"instrument_mapping_uploader_{section_key}"

        uploaded = st.file_uploader(
            "Upload Instrument Mapping Excel",
            type=["xlsx"],
            key=uploader_key
        )

        if uploaded is not None:

            mapping, error = import_instrument_mapping(uploaded)

            if error:
                st.error(error)
            else:
                st.session_state["Instrument Mapping"] = mapping.copy()
                st.session_state["instrument_editor_version"] += 1
                st.session_state["instrument_mapping_uploader_section"] = None
                st.success("Instrument Mapping Imported Successfully.")
                st.rerun()

    summary = create_group_summary(
        filtered, "Instrument Category"
    )

    global_mapping = st.session_state["Instrument Mapping"].copy()

    table = calculate_instrument_statistics(
        summary, global_mapping
    )

    for col in INSTRUMENT_TABLE_COLUMNS:
        if col not in table.columns:
            table[col] = pd.NA

    table = table[INSTRUMENT_TABLE_COLUMNS]

    editor_key = (
        f"instrument_statistics_editor_{section_key}_"
        f"{st.session_state['instrument_editor_version']}"
    )

    config = mapping_column_config()
    config["Instrument Category"] = st.column_config.TextColumn(
        "Instrument Category", disabled=True
    )

    edited = st.data_editor(
        table,
        use_container_width=True,
        hide_index=True,
        num_rows="fixed",
        key=editor_key,
        column_config=config
    )

    invalid = validate_mapping_values(edited)

    if invalid:
        for msg in invalid:
            st.warning("Please enter valid numeric values. " + msg)
        return

    edited_mapping = edited[
        [
            "Instrument Category",
            "No. of Instruments",
            "Days (Working)",
            "Days (Month)"
        ]
    ].copy()

    for col in EDITABLE_MAPPING_COLUMNS:
        edited_mapping[col] = pd.to_numeric(
            edited_mapping[col], errors="coerce"
        )

    updated, changed = update_global_mapping(
        edited_mapping,
        global_mapping,
        "Instrument Category"
    )

    if changed:
        st.session_state["Instrument Mapping"] = updated
        st.session_state["instrument_editor_version"] += 1
        st.rerun()

    final_table = calculate_instrument_statistics(
        summary,
        st.session_state["Instrument Mapping"]
    )

    total = create_total_row(
        final_table,
        "Instrument Category"
    )

    if not total.empty:
        st.dataframe(
            total[INSTRUMENT_TABLE_COLUMNS],
            use_container_width=True,
            hide_index=True,
            column_config=mapping_column_config()
        )


# ==========================================================
# PM STATISTICS
# ==========================================================

def show_pm_statistics(filtered, section_key):

    st.markdown("### 👤 PM Statistics")

    if "PM Mapping" not in st.session_state:
        st.session_state["PM Mapping"] = initialize_pm_mapping(
            st.session_state.get("dashboard_master_df", filtered)
        )

    if "pm_editor_version" not in st.session_state:
        st.session_state["pm_editor_version"] = 0

    button_key = f"import_pm_mapping_button_{section_key}"

    if st.button("📥 Import PM Mapping", key=button_key):
        st.session_state["pm_mapping_uploader_section"] = section_key

    if st.session_state.get("pm_mapping_uploader_section") == section_key:

        uploader_key = f"pm_mapping_uploader_{section_key}"

        uploaded = st.file_uploader(
            "Upload PM Statistics Mapping Excel",
            type=["xlsx"],
            key=uploader_key
        )

        if uploaded is not None:

            mapping, error = import_pm_mapping(uploaded)

            if error:
                st.error(error)
            else:
                st.session_state["PM Mapping"] = mapping.copy()
                st.session_state["pm_editor_version"] += 1
                st.session_state["pm_mapping_uploader_section"] = None
                st.success("PM Mapping Imported Successfully.")
                st.rerun()

    summary = create_group_summary(
        filtered, "ForPM"
    )

    if summary.empty:
        st.info("No PM data available.")
        return

    global_mapping = st.session_state["PM Mapping"].copy()

    table = calculate_pm_statistics(
        summary,
        global_mapping
    )

    for col in PM_TABLE_COLUMNS:
        if col not in table.columns:
            table[col] = pd.NA

    table = table[PM_TABLE_COLUMNS]

    editor_key = (
        f"pm_statistics_editor_{section_key}_"
        f"{st.session_state['pm_editor_version']}"
    )

    config = mapping_column_config()
    config["ForPM"] = st.column_config.TextColumn(
        "ForPM", disabled=True
    )

    edited = st.data_editor(
        table,
        use_container_width=True,
        hide_index=True,
        num_rows="fixed",
        key=editor_key,
        column_config=config
    )

    invalid = validate_mapping_values(edited)

    if invalid:
        for msg in invalid:
            st.warning("Please enter valid numeric values. " + msg)
        return

    edited_mapping = edited[
        [
            "ForPM",
            "No. of Instruments",
            "Days (Working)",
            "Days (Month)"
        ]
    ].copy()

    for col in EDITABLE_MAPPING_COLUMNS:
        edited_mapping[col] = pd.to_numeric(
            edited_mapping[col], errors="coerce"
        )

    updated, changed = update_global_mapping(
        edited_mapping,
        global_mapping,
        "ForPM"
    )

    if changed:
        st.session_state["PM Mapping"] = updated
        st.session_state["pm_editor_version"] += 1
        st.rerun()

    final_table = calculate_pm_statistics(
        summary,
        st.session_state["PM Mapping"]
    )

    total = create_total_row(
        final_table,
        "ForPM"
    )

    if not total.empty:
        st.dataframe(
            total[PM_TABLE_COLUMNS],
            use_container_width=True,
            hide_index=True,
            column_config=mapping_column_config()
        )


# ==========================================================
# FILTERED RECORDS
# ==========================================================

def show_filtered_records(df):

    if df.empty:
        st.info("No records found for the selected filters.")
        return

    wanted = [
        "ForPM",
        "Instrument",
        "Instrument Category",
        "Datafile",
        "Project Type",
        "Datafile Category",
        "NoofInjection",
        "Total Time"
    ]

    available = [
        c for c in wanted if c in df.columns
    ]

    st.dataframe(
        df[available],
        use_container_width=True,
        hide_index=True
    )


# ==========================================================
# PM AG GRID - OPTIONAL LEGACY TABLE
# ==========================================================

def show_pm_aggrid(summary):

    if summary.empty:
        return

    if not AGGRID_AVAILABLE:
        return

    total = create_total_row(
        summary, "ForPM"
    )

    gb = GridOptionsBuilder.from_dataframe(summary)

    gb.configure_default_column(
        sortable=True,
        resizable=True,
        filter=True
    )

    gb.configure_column(
        "ForPM",
        filter="agTextColumnFilter"
    )

    gb.configure_column(
        "Runs",
        filter="agNumberColumnFilter"
    )

    gb.configure_column(
        "Injections",
        filter="agNumberColumnFilter"
    )

    gb.configure_column(
        "Utilization (Hrs)",
        filter="agNumberColumnFilter"
    )

    gb.configure_grid_options(
        pagination=False,
        pinnedBottomRowData=(
            total.to_dict(orient="records")
        )
    )

    AgGrid(
        summary,
        gridOptions=gb.build(),
        height=400,
        width="100%",
        theme="streamlit",
        allow_unsafe_jscode=False
    )


# ==========================================================
# TAB
# ==========================================================

def show_tab(df, title, categories):

    st.subheader(title)

    filtered = df[
        df["Datafile Category"].isin(categories)
    ].copy()

    st.caption(
        f"Records Found : {len(filtered):,}"
    )

    with st.expander("🔎 View Filtered Records"):
        show_filtered_records(filtered)

    section_key = (
        str(title)
        .replace(" ", "_")
        .replace("/", "_")
        .replace("(", "")
        .replace(")", "")
    )

    show_instrument_statistics(
        filtered,
        section_key
    )

    show_pm_statistics(
        filtered,
        section_key
    )


# ==========================================================
# ALL INCLUSIVE
# ==========================================================

def show_all_inclusive(df):

    st.subheader("ALL Inclusive")

    filtered = df.copy()

    st.caption(
        f"Records Found : {len(filtered):,}"
    )

    with st.expander("🔎 View Filtered Records"):
        show_filtered_records(filtered)

    show_instrument_statistics(
        filtered,
        "ALL_Inclusive"
    )

    show_pm_statistics(
        filtered,
        "ALL_Inclusive"
    )


# ==========================================================
# MAIN DASHBOARD
# ==========================================================

def show_dashboard(df):

    # ------------------------------------------------------
    # Save complete dataset
    # ------------------------------------------------------

    st.session_state[
        "dashboard_master_df"
    ] = df

    # ------------------------------------------------------
    # Initialize mappings once
    # ------------------------------------------------------

    if "Instrument Mapping" not in st.session_state:
        st.session_state[
            "Instrument Mapping"
        ] = initialize_instrument_mapping(df)

    if "PM Mapping" not in st.session_state:
        st.session_state[
            "PM Mapping"
        ] = initialize_pm_mapping(df)

    if "instrument_editor_version" not in st.session_state:
        st.session_state["instrument_editor_version"] = 0

    if "pm_editor_version" not in st.session_state:
        st.session_state["pm_editor_version"] = 0

    # ======================================================
    # SIDEBAR FILTERS
    # ======================================================

    st.sidebar.header("🔍 Dashboard Filters")

    project_options = sorted(
        df["Project Type"].dropna().astype(str).unique()
    )

    project_type = st.sidebar.multiselect(
        "Project Type",
        project_options,
        default=(
            ["Study"]
            if "Study" in project_options
            else project_options
        )
    )

    datafile_options = sorted(
        df["Datafile Category"].dropna().astype(str).unique()
    )

    datafile_category = st.sidebar.multiselect(
        "Datafile Category",
        datafile_options,
        default=datafile_options
    )

    injection_options = sorted(
        df["InjectionType Corrected"].dropna().astype(str).unique()
    )

    injection_type = st.sidebar.multiselect(
        "Injection Type",
        injection_options,
        default=injection_options
    )

    result_options = [
        "Pass",
        "Fail",
        "Deem Fail",
        "Pass- With exception"
    ]

    available_results = set(
        df["Result"].dropna().astype(str).unique()
    )

    existing_results = [
        x for x in result_options
        if x in available_results
    ]

    result = st.sidebar.multiselect(
        "Result",
        result_options,
        default=existing_results
    )

    pm_options = sorted(
        df["ForPM"].dropna().astype(str).unique()
    )

    pm = st.sidebar.multiselect(
        "PM",
        pm_options,
        default=pm_options
    )

    instrument_options = sorted(
        df["Instrument Category"].dropna().astype(str).unique()
    )

    instrument_category = st.sidebar.multiselect(
        "Instrument Category",
        instrument_options,
        default=instrument_options
    )

    # ======================================================
    # APPLY FILTERS
    # ======================================================

    filtered_df = df[
        df["Project Type"].isin(project_type)
        &
        df["Datafile Category"].isin(datafile_category)
        &
        df["InjectionType Corrected"].isin(injection_type)
        &
        df["Result"].isin(result)
        &
        df["ForPM"].isin(pm)
        &
        df["Instrument Category"].isin(instrument_category)
    ].copy()

    st.success(
        f"Filtered Records : {len(filtered_df):,}"
    )

    # ======================================================
    # TABS
    # ======================================================

    tabs = st.tabs([
        "🏃 Run",
        "🚀 Initiation",
        "⚙️ EQ / SPC / COV",
        "🔬 ISR",
        "⚠️ Investigation",
        "🧪 IS Variation",
        "📦 Others",
        "📊 ALL Inclusive"
    ])

    with tabs[0]:
        show_tab(filtered_df, "Run", ["Run"])

    with tabs[1]:
        show_tab(filtered_df, "Initiation", ["Initiation"])

    with tabs[2]:
        show_tab(
            filtered_df,
            "EQ / SPC / COV",
            ["EQ", "SPC", "COV"]
        )

    with tabs[3]:
        show_tab(filtered_df, "ISR", ["ISR"])

    with tabs[4]:
        show_tab(
            filtered_df,
            "Investigation",
            ["Investigation"]
        )

    with tabs[5]:
        show_tab(
            filtered_df,
            "IS Variation",
            ["IS Variation"]
        )

    with tabs[6]:
        show_tab(
            filtered_df,
            "Others",
            ["Others"]
        )

    with tabs[7]:
        show_all_inclusive(filtered_df)
