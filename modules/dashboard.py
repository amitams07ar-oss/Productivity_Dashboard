import streamlit as st
import pandas as pd


def create_summary(df):

    if df.empty:
        return pd.DataFrame(
            columns=[
                "ForPM",
                "Runs",
                "Injections",
                "Utilization"
            ]
        )

    summary = (
        df.groupby("ForPM", as_index=False)
        .agg(
            Runs=("Datafile", "count"),
            Injections=("NoofInjection", "sum"),
            Utilization=("Total Time", "sum")
        )
    )

    summary["Utilization"] = summary["Utilization"].round(2)

    summary = summary.sort_values("ForPM")

    return summary


def show_tab(df, title, categories):

    st.subheader(title)

    filtered = df[
        df["Datafile Category"].isin(categories)
    ].copy()

    st.caption(f"Records Found : {len(filtered)}")

    # Debug (remove later)
    with st.expander("View Filtered Records"):

        st.dataframe(
            filtered[
                [
                    "ForPM",
                    "Datafile",
                    "Project Type",
                    "Datafile Category",
                    "NoofInjection",
                    "Total Time"
                ]
            ],
            use_container_width=True
        )

    summary = create_summary(filtered)

    st.dataframe(
        summary,
        use_container_width=True,
        hide_index=True
    )


import streamlit as st
import pandas as pd


def create_summary(df):

    if df.empty:
        return pd.DataFrame(
            columns=[
                "ForPM",
                "Runs",
                "Injections",
                "Utilization"
            ]
        )

    summary = (
        df.groupby("ForPM", as_index=False)
        .agg(
            Runs=("Datafile", "count"),
            Injections=("NoofInjection", "sum"),
            Utilization=("Total Time", "sum")
        )
    )

    summary["Utilization"] = summary["Utilization"].round(2)

    summary = summary.sort_values("ForPM")

    return summary


def show_tab(df, title, categories):

    st.subheader(title)

    filtered = df[
        df["Datafile Category"].isin(categories)
    ].copy()

    st.caption(f"Records Found : {len(filtered)}")

    # Debug (remove later)
    with st.expander("View Filtered Records"):

        st.dataframe(
            filtered[
                [
                    "ForPM",
                    "Datafile",
                    "Project Type",
                    "Datafile Category",
                    "NoofInjection",
                    "Total Time"
                ]
            ],
            use_container_width=True
        )

    summary = create_summary(filtered)

    st.dataframe(
        summary,
        use_container_width=True,
        hide_index=True
    )


def show_dashboard(df):

    # -----------------------------
    # Main Filter
    # -----------------------------

    study_df = df[
        df["Project Type"]
        .astype(str)
        .str.strip()
        .eq("Study")
    ].copy()

    st.success(
        f"Study Records : {len(study_df)}"
    )

    tabs = st.tabs(
        [
            "Run",
            "Initiation",
            "EQ/SPC/COV",
            "ISR",
            "Investigation",
            "IS Variation",
            "Others"
        ]
    )

    with tabs[0]:
        show_tab(
            study_df,
            "Run",
            ["Run"]
        )

    with tabs[1]:
        show_tab(
            study_df,
            "Initiation",
            ["Initiation"]
        )

    with tabs[2]:
        show_tab(
            study_df,
            "EQ / SPC / COV",
            ["EQ", "SPC", "COV"]
        )

    with tabs[3]:
        show_tab(
            study_df,
            "ISR",
            ["ISR"]
        )

    with tabs[4]:
        show_tab(
            study_df,
            "Investigation",
            ["Investigation"]
        )

    with tabs[5]:
        show_tab(
            study_df,
            "IS Variation",
            ["IS Variation"]
        )

    with tabs[6]:
        show_tab(
            study_df,
            "Others",
            ["Others"]
        )
def show_dashboard(df):

    # ==========================================================
    # SIDEBAR FILTERS
    # ==========================================================

    st.sidebar.header("🔍 Dashboard Filters")

    # Project Type
    project_type = st.sidebar.multiselect(
        "Project Type",
        options=sorted(df["Project Type"].dropna().unique()),
        default=["Study"]
    )

    # Datafile Category
    datafile_category = st.sidebar.multiselect(
        "Datafile Category",
        options=sorted(df["Datafile Category"].dropna().unique()),
        default=sorted(df["Datafile Category"].dropna().unique())
    )

    # Injection Type
    injection_type = st.sidebar.multiselect(
        "Injection Type",
        options=sorted(df["InjectionType Corrected"].dropna().unique()),
        default=sorted(df["InjectionType Corrected"].dropna().unique())
    )
    # ==========================================================
# Result
# ==========================================================

    result_options = [
        "Pass",
        "Fail",
        "Deem Fail",
        "Pass- With exception"
    ]

    result = st.sidebar.multiselect(
        "Result",
        options=result_options,
        default=result_options
    )
    # PM
    pm = st.sidebar.multiselect(
        "PM",
        options=sorted(df["ForPM"].dropna().unique()),
        default=sorted(df["ForPM"].dropna().unique())
    )

    # ==========================================================
    # APPLY FILTERS
    # ==========================================================

    filtered_df = df[
        (df["Project Type"].isin(project_type))
        & (df["Datafile Category"].isin(datafile_category))
        & (df["InjectionType Corrected"].isin(injection_type))
        & (df["Result"].isin(result))
        & (df["ForPM"].isin(pm))
    ].copy()

    st.success(f"Filtered Records : {len(filtered_df)}")

    # ==========================================================
    # TABS
    # ==========================================================

    tabs = st.tabs([
        "Run",
        "Initiation",
        "EQ / SPC / COV",
        "ISR",
        "Investigation",
        "IS Variation",
        "Others"
    ])

    with tabs[0]:
        show_tab(filtered_df, "Run", ["Run"])

    with tabs[1]:
        show_tab(filtered_df, "Initiation", ["Initiation"])

    with tabs[2]:
        show_tab(filtered_df, "EQ / SPC / COV", ["EQ", "SPC", "COV"])

    with tabs[3]:
        show_tab(filtered_df, "ISR", ["ISR"])

    with tabs[4]:
        show_tab(filtered_df, "Investigation", ["Investigation"])

    with tabs[5]:
        show_tab(filtered_df, "IS Variation", ["IS Variation"])

    with tabs[6]:
        show_tab(filtered_df, "Others", ["Others"])