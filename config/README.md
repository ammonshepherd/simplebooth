# config/

Credentials and other private settings. Everything in this folder except
this README is ignored by git: **never commit these files.** Keep them
readable only by the `pi` user (`chmod 700 config && chmod 600 config/*`
on the Pi, leaving this README alone if you like).

| File | Used by |
|---|---|
| `service_account.json` | Google service account key for uploading strips to Drive (`CRED_FILE` in `simplebooth.py`, and `tools/auth_test.py`) |
| `settings.yaml`, `client_secrets.json`, `mycreds.json`, `simplebooth-credentials.json` | An older PyDrive/OAuth login that the current code no longer uses |
