# config/

Credentials and other private settings. Everything in this folder except
this README is ignored by git: **never commit these files.** Keep them
readable only by the `pi` user (`chmod 700 config && chmod 600 config/*.json`
on the Pi).

| File | Used by |
|---|---|
| `service_account.json` | Google service account key for uploading strips to Drive (`CRED_FILE` in `simplebooth.py`, and `tools/auth_test.py`). It belongs to the `simplebooth-370217` Google Cloud project. |
