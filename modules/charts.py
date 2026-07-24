import streamlit as st
import plotly.express as px


def show_charts(df):

    st.subheader("📈 Dashboard Charts")

    # PM Utilization
    pm_util = (
        df.groupby("ForPM", as_index=False)["Total Time"]
        .sum()
        .sort_values("Total Time", ascending=False)
    )

    fig = px.bar(
        pm_util,
        x="ForPM",
        y="Total Time",
        text="Total Time",
        title="PM Utilization"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # PM Injections
    pm_inj = (
        df.groupby("ForPM", as_index=False)["NoofInjection"]
        .sum()
        .sort_values("NoofInjection", ascending=False)
    )

    fig = px.bar(
        pm_inj,
        x="ForPM",
        y="NoofInjection",
        text="NoofInjection",
        title="PM Injections"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # Category Utilization
    category = (
        df.groupby("Datafile Category", as_index=False)["Total Time"]
        .sum()
    )

    fig = px.pie(
        category,
        names="Datafile Category",
        values="Total Time",
        title="Category-wise Utilization"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    # Project Type
    project = (
        df.groupby("Project Type", as_index=False)["Total Time"]
        .sum()
    )

    fig = px.pie(
        project,
        names="Project Type",
        values="Total Time",
        title="Project Type Distribution"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )