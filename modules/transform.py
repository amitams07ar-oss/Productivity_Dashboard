import pandas as pd


# ==========================================================
# Project Type
# ==========================================================

def get_project_type(project):

    if pd.isna(project):
        return "Unknown"

    project = str(project).strip().upper()

    # Instrument Calibration
    if project.startswith("CAL"):
        return "Instrument Calibration"

    # Training
    elif project.startswith("TRA"):
        return "Training"

    # AP Projects
    elif project.startswith("AP"):

        # AP with dot = MV
        if "." in project:
            return "MV"

        # AP without dot = MD
        else:
            return "MD"

    # Remaining Projects
    else:
        return "Study"


# ==========================================================
# Datafile Category
# ==========================================================

def get_datafile_category(datafile):

    if pd.isna(datafile):
        return "Others"

    datafile = str(datafile).strip().upper()

    if datafile.startswith("RUN"):
        return "Run"

    elif datafile.startswith("EQ"):
        return "EQ"

    elif datafile.startswith("SPC"):
        return "SPC"

    elif datafile.startswith("COV"):
        return "COV"

    elif datafile.startswith("INV"):
        return "Investigation"

    elif datafile.startswith("ISR"):
        return "ISR"

    elif datafile.startswith("NQC"):
        return "Additional QC"

    elif "IS VARIABILITY" in datafile:
        return "IS Variation"

    elif (
        datafile.startswith("ACBQ")
        or datafile.startswith("BMS")
        or datafile.startswith("BSC")
        or datafile.startswith("BULK")
        or datafile.startswith("STOCK")
        or datafile.startswith("STOCKCHECK")
        or datafile.startswith("EST")
    ):
        return "Initiation"

    else:
        return "Others"


# ==========================================================
# Correct Injection Type
# ==========================================================

def correct_injection_type(category, injection_type):

    if (
        category in ["EQ", "SPC", "COV"]
        and str(injection_type).strip().upper() == "RUN-EXPERIMENT"
    ):
        return "System Suitability"

    return injection_type


# ==========================================================
# Main Transformation
# ==========================================================

def transform_data(df):

    # -----------------------------
    # Total Time
    # -----------------------------
    df["Total Time"] = (
        pd.to_numeric(df["NoofInjection"], errors="coerce").fillna(0)
        * pd.to_numeric(df["RunTime"], errors="coerce").fillna(0)
    )

    # -----------------------------
    # Project Type
    # -----------------------------
    df["Project Type"] = df["ProjectNo"].apply(get_project_type)

    # -----------------------------
    # Datafile Category
    # -----------------------------
    df["Datafile Category"] = df["Datafile"].apply(get_datafile_category)

    # -----------------------------
    # Injection Type Corrected
    # -----------------------------
    df["InjectionType Corrected"] = df.apply(
        lambda row: correct_injection_type(
            row["Datafile Category"],
            row["InjectionType"]
        ),
        axis=1
    )
    # ==========================================================
# Clean Result Column
# ==========================================================

    df["Result"] = (
        df["Result"]
        .astype(str)
        .str.strip()
        .replace({
            "PASS": "Pass",
            "FAIL": "Fail",
            "DEEM FAIL": "Deem Fail",
            "PASS- WITH EXCEPTION": "Pass- With exception"
        })
    )
    return df