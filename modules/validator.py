import streamlit as st

# Required columns in uploaded report
REQUIRED_COLUMNS = [
    
    "ProjectNo",
    "ProjectName",
    "Copy",
    "Run",
    "Subject",
    "Experiment",
    "Instrument",
    "Datafile",
    "InjectionType",
    "FirstInjectionDt",
    "InjectedBy",
    "InjectedDate",
    "Result",
    "ResultEntryBy",
    "NoofInjection",
    "Columm",
    "RunTime",
    "Analyst",
    "ForPM",
    "SamplePreparationBy",
    "SamplePrepareDate",
    "Remarks"
]


def validate_columns(df):
    """Validate uploaded dataframe"""

    missing = []

    for column in REQUIRED_COLUMNS:
        if column not in df.columns:
            missing.append(column)

    if len(missing) == 0:
        return True, []

    return False, missing