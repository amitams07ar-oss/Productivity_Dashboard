import pandas as pd


# ==========================================================
# PROJECT TYPE
# ==========================================================

def get_project_type(project):

    if pd.isna(project):
        return "Unknown"

    project = str(project).strip().upper()

    # 1. Instrument Calibration
    if project.startswith("CAL"):
        return "Instrument Calibration"

    # 2. Training
    elif project.startswith("TRA"):
        return "Training"

    # 3. AP Projects
    elif project.startswith("AP"):

        # AP with "." = MV
        if "." in project:
            return "MV"

        # AP without "." = MD
        else:
            return "MD"

    # 4. Everything else = Study
    else:
        return "Study"


# ==========================================================
# DATAFILE CATEGORY
# ==========================================================

def get_datafile_category(datafile):

    if pd.isna(datafile):
        return "Others"

    datafile = str(datafile).strip().upper()

    # Run
    if datafile.startswith("RUN"):
        return "Run"

    # EQ
    elif datafile.startswith("EQ"):
        return "EQ"

    # SPC
    elif datafile.startswith("SPC"):
        return "SPC"

    # COV
    elif datafile.startswith("COV"):
        return "COV"

    # Investigation
    elif datafile.startswith("INV"):
        return "Investigation"

    # ISR
    elif datafile.startswith("ISR"):
        return "ISR"

    # Additional QC
    elif datafile.startswith("NQC"):
        return "Additional QC"

    # IS Variation
    elif "IS VARIABILITY" in datafile:
        return "IS Variation"

    # Initiation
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

    # Everything else
    else:
        return "Others"


# ==========================================================
# INSTRUMENT CATEGORY
# ==========================================================

def get_instrument_category(instrument):

    if pd.isna(instrument):
        return "Unknown"

    # Convert to string
    instrument = str(instrument).strip()

    # Normalize multiple spaces
    clean = " ".join(instrument.split())

    # ------------------------------------------------------
    # SPECIAL CASE: ICP-MS
    #
    # Example:
    # ICP-MS-01_Louis Pasteur
    #
    # Required:
    # ICP-MS
    # ------------------------------------------------------

    if clean.upper().startswith("ICP-MS"):
        return "ICP-MS"

    # ------------------------------------------------------
    # Split by underscore
    # ------------------------------------------------------

    parts = [
        part.strip()
        for part in clean.split("_")
        if part.strip()
    ]

    # If nothing is available
    if not parts:
        return "Others"

    # ------------------------------------------------------
    # Remove suffixes that are not part of the
    # instrument category
    #
    # Example:
    #
    # MS-56_Annie Besant_TripleQuad6500_Plus
    #
    # Becomes:
    #
    # MS-56
    # Annie Besant
    # TripleQuad6500
    #
    # Result = TripleQuad6500
    # ------------------------------------------------------

    unwanted_suffixes = {
        "PLUS"
    }

    while (
        len(parts) > 1
        and parts[-1].upper() in unwanted_suffixes
    ):
        parts.pop()

    # ------------------------------------------------------
    # Category is the last remaining section
    # ------------------------------------------------------

    category = parts[-1].strip()

    if category:
        return category

    return "Others"


# ==========================================================
# INJECTION TYPE
# ==========================================================

def correct_injection_type(category, injection_type):

    if (
        category in ["EQ", "SPC", "COV"]
        and str(injection_type).strip().upper()
        == "RUN-EXPERIMENT"
    ):
        return "System Suitability"

    return injection_type


# ==========================================================
# MAIN TRANSFORMATION
# ==========================================================

def transform_data(df):

    # Make a copy of uploaded dataframe
    df = df.copy()

    # ======================================================
    # TOTAL TIME
    # ======================================================

    df["Total Time"] = (
        pd.to_numeric(
            df["NoofInjection"],
            errors="coerce"
        ).fillna(0)
        *
        pd.to_numeric(
            df["RunTime"],
            errors="coerce"
        ).fillna(0)
    )

    # ======================================================
    # PROJECT TYPE
    # ======================================================

    # Your Excel column is ProjectNo

    df["Project Type"] = (
        df["ProjectNo"]
        .apply(get_project_type)
    )

    # ======================================================
    # DATAFILE CATEGORY
    # ======================================================

    df["Datafile Category"] = (
        df["Datafile"]
        .apply(get_datafile_category)
    )

    # ======================================================
    # INSTRUMENT CATEGORY
    # ======================================================

    df["Instrument Category"] = (
        df["Instrument"]
        .apply(get_instrument_category)
    )

    # ======================================================
    # CORRECTED INJECTION TYPE
    # ======================================================

    df["InjectionType Corrected"] = df.apply(
        lambda row: correct_injection_type(
            row["Datafile Category"],
            row["InjectionType"]
        ),
        axis=1
    )

    # ======================================================
    # CLEAN RESULT
    # ======================================================

    df["Result"] = (
        df["Result"]
        .astype(str)
        .str.strip()
    )

    # Standardize result values
    df["Result"] = df["Result"].replace(
        {
            "PASS": "Pass",
            "pass": "Pass",

            "FAIL": "Fail",
            "fail": "Fail",

            "DEEM FAIL": "Deem Fail",
            "deem fail": "Deem Fail",

            "PASS- WITH EXCEPTION":
                "Pass- With exception",

            "PASS-WITH EXCEPTION":
                "Pass- With exception",

            "pass- with exception":
                "Pass- With exception"
        }
    )

    # ======================================================
    # RETURN TRANSFORMED DATA
    # ======================================================

    return df