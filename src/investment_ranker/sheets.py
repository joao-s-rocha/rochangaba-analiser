import gspread
import pandas as pd
from google.oauth2.service_account import Credentials

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


def export_dataframe(
    frame: pd.DataFrame,
    spreadsheet_id: str,
    worksheet_name: str,
    service_account_file: str,
) -> None:
    credentials = Credentials.from_service_account_file(service_account_file, scopes=SCOPES)
    client = gspread.authorize(credentials)
    spreadsheet = client.open_by_key(spreadsheet_id)
    try:
        worksheet = spreadsheet.worksheet(worksheet_name)
    except gspread.WorksheetNotFound:
        worksheet = spreadsheet.add_worksheet(title=worksheet_name, rows=1000, cols=30)

    clean = frame.fillna("")
    worksheet.clear()
    worksheet.update([clean.columns.tolist(), *clean.astype(str).values.tolist()])
