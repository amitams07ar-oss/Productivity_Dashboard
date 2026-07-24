import pandas as pd


def calculate_summary(df):

    summary = {}

    summary["Total Runs"] = len(df)

    summary["Total Injections"] = df["NoofInjection"].sum()

    summary["Total Utilization"] = df["Total Time"].sum()

    summary["Total PM"] = df["ForPM"].nunique()

    return summary