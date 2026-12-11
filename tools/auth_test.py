"""Check that the booth can upload to Google Drive.

Uploads simplebooth-icon.png to the Drive folder below using the service
account key in config/service_account.json, and prints the new file's ID.

  .venv/bin/python tools/auth_test.py
"""
from pathlib import Path

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload
from google.oauth2.service_account import Credentials

ROOT = Path(__file__).resolve().parent.parent
CRED_FILE = ROOT / 'config' / 'service_account.json'
TEST_FILE = ROOT / 'simplebooth-icon.png'


def upload_to_folder(folder_id):
  """Upload a file to Google Drive
  """
  connection = False
  creds = None

  if CRED_FILE.exists():
    creds = Credentials.from_service_account_file(str(CRED_FILE))
  if not creds:
    print(f"Not able to connect to Google Drive. Check that {CRED_FILE} exists.")
    return None, False
  else:
    print("Connection made!")
    connection = True

  try:
    service = build('drive', 'v3', credentials=creds)

    file_metadata = {
      'name': 'simplebooth_upload_test.png',
      'parents': [folder_id]
    }

    media = MediaFileUpload(str(TEST_FILE), mimetype='image/png', resumable=True)

    file = service.files().create(body=file_metadata, media_body=media, fields='id').execute()
    print(f'File ID: {file.get("id")}')
    return file.get('id'), connection
  except HttpError as error:
    print(f'This error is your reward: {error}')
    file = None
    return  file, connection



if __name__ == '__main__':
  upload_to_folder(folder_id='1FEH74jojf7WPOYk0ILqexKMs-ezGwGnE')
