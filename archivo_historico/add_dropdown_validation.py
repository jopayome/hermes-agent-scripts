#!/usr/bin/env python3
import sys
from pathlib import Path

gw_dir = Path("/root/.hermes/skills/productivity/google-workspace/scripts")
sys.path.insert(0, str(gw_dir))

from google_api import build_service

def main():
    service = build_service("sheets", "v4")
    sheet_id = "1CjyU3gqUM-nO1fZnH8-z2T5U7oq1aqaNROqq70tDTHA"

    validation_rule = {
        "setDataValidation": {
            "range": {
                "sheetId": 0,
                "startRowIndex": 10,
                "endRowIndex": 48,
                "startColumnIndex": 4,
                "endColumnIndex": 5
            },
            "rule": {
                "condition": {
                    "type": "ONE_OF_LIST",
                    "values": [
                        {"userEnteredValue": "C"},
                        {"userEnteredValue": "NC"},
                        {"userEnteredValue": "NA"}
                    ]
                },
                "inputMessage": "Seleccione C (Cumple), NC (No Cumple) o NA (No Aplica)",
                "strict": True,
                "showCustomUi": True
            }
        }
    }

    service.spreadsheets().batchUpdate(
        spreadsheetId=sheet_id,
        body={"requests": [validation_rule]}
    ).execute()
    print("Dropdown validation added successfully!")

if __name__ == "__main__":
    main()
