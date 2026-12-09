# Life Admin

A personal dashboard for the paperwork that never stops: IDs and insurance that expire, home bills, and paychecks, in one place, with a single search across your Mac and Google Drive.

![Home screen with sample data](docs/home-screenshot.png)

*Screenshot uses sample data.*

## Features

- **One Add tab.** Upload a photo, screenshot, PDF or text file and give it an optional name. Claude reads it, works out whether it is an ID or policy, a bill or a paycheck, fills in the date and amount, saves the file to a Life Admin Uploads folder in your Google Drive, and adds the record. You can edit or undo it right away.
- **Expiry tracker** for passports, licenses, car and home insurance, registration. Alerts at 90, 30 and 7 days and on the day, as macOS notifications, a Dock badge and a menu bar count.
- **Home bills** with due dates, amounts and repeat schedules. "Mark paid" moves a repeating bill to its next date.
- **Paychecks** with gross and net pay and year totals.
- **One search box** over your tracked records, files on your Mac (through Spotlight, so the app copies and indexes nothing) and Google Drive.
- **Google Sheets sync** so the same records are on your phone and other devices. Edits made in the Sheet come back into the app.
- **A Connections tab** to see, test, add, edit, turn off and remove everything the app is linked to.

## What you need

The app is one HTML file with no build step and no dependencies. It runs in two ways:

| Mode | How | What works |
| --- | --- | --- |
| **Browser preview** | Open `index.html` in any browser | Everything except file search and Google. Records stay in that browser. |
| **Full app** | Publish `index.html` as an artifact in [Claude](https://claude.ai) and install it as a Mac app | Everything, including Spotlight search, alerts, Google Drive search and Google Sheets sync, using your own connected Google account. |

Google access goes through Claude's Drive and Sheets connections, so the full app needs a Claude account. A standalone Google sign-in is a possible future addition (see Contributing).

## Setup (full app)

1. **Connect Google in Claude.** In Claude, connect the Google Drive and Google Sheets connectors. You sign in on Google's own page and approve access.
2. **Create the Sheet.** Make a Google Sheet with a tab named `Records` and this header in `A1:M1`:
   `id, kind, title, category, date, amount, recur, gross, net, file, notes, paid, lastPaid`
3. **Publish the page.** Publish `index.html` as an artifact and declare these capabilities:
   - `desktop`
   - `sample` with images on (reads uploaded documents)
   - `mcp` with `Google Sheets` (`get_values`, `update_values`) and `Google Drive` (`search_files`, `create_file`), plus one `Gmail` entry (`search_threads`) for each Gmail account you want to search. Each account you connect in Claude is its own connector, named like `Gmail`, `Gmail ab12cd34`
4. **Tell the app which Sheet to use.** Open the Connections tab and add a Google Sheets connection (paste the Sheet's URL), or preset it in `config.local.json` (see Connections).
5. **Install it as a Mac app** from the Claude desktop app, then allow file access and alerts when asked.

## Connections

Everything the app reads from or syncs with is listed in one place: the **Connections** tab. Each connection shows its status and can be added, edited, tested, turned off or removed. Removing one only stops the app using it; nothing is deleted from Google or your Mac.

| Type | What it does | Settings |
| --- | --- | --- |
| Google Sheets | Syncs your records (one sync target at a time) | Spreadsheet ID or URL, tab name |
| Google Drive | Adds Drive files to search. Add several to cover different folders. | Optional folder ID or URL |
| Gmail | Searches a Gmail account for bills, pay stubs and renewals, and lists them for you to track. Read-only: only subjects and senders are read, never email bodies. Opt-in: it is only added when you add it (or list it in your config). | Which Gmail connector to use, optional extra search such as `newer_than:1y`. Add one connection per account. |
| Mac folder | Adds a folder to Spotlight search. Folders synced by Dropbox, OneDrive, iCloud or Google Drive for desktop work too. | Folder path |

The tab also lists synced cloud folders it detects on your Mac, with an Add button.

### Pre-filling connections with config.local.json

A fresh install can be seeded from a config file. Real values never go in the repository: the repo ships `config.example.json` with placeholders.

```json
{
  "connections": [
    { "type": "googleSheets", "name": "Life Admin Records", "spreadsheetId": "YOUR_SPREADSHEET_ID", "tab": "Records" },
    { "type": "googleDrive", "name": "Google Drive", "folderId": "YOUR_FOLDER_ID" },
    { "type": "gmail", "name": "Gmail", "server": "YOUR_GMAIL_CONNECTOR_NAME", "query": "" },
    { "type": "localFolder", "name": "Taxes", "path": "YOUR_FOLDER_PATH" }
  ]
}
```

Copy it to `config.local.json`, fill in your values, and publish it next to `index.html`. `config.local.json` is git-ignored. Entries still set to a `YOUR_...` placeholder are skipped. The file only seeds the first run; after that, manage connections in the Connections tab.

### Credentials

There are no username or password settings, on purpose. Google sign-in happens in Google's own window through Claude's connection, and the app never sees a password or token. Do not put secrets in `config.local.json`; it only holds IDs and paths.

## How it works

| Concern | Approach |
| --- | --- |
| Mac app | Claude's `desktop` capability installs the page as a native window with file access, notifications and a menu bar item. |
| Local storage | One JSON file in `~/LifeAdmin` (changeable), with a backup copy on every save. |
| Local search | `mdfind` (Spotlight), run with an argument list, not a shell string. |
| Sync | Three-way merge against the last synced state. Local edits win conflicts, Sheet edits are pulled in, deletions propagate both ways. |
| Safety | Text from files and Google is rendered as text, never HTML. Cells starting with `=`, `+`, `-` or `@` are neutralised before they reach the Sheet. |

## Tests

```
pip install playwright && playwright install chromium
python3 tests/sync_test.py
```

The test serves a temporary copy of the app with a fake config and a mocked Google connection. It checks that config seeds connections, Sheet edits are pulled in, deletions reach the Sheet, placeholders are ignored, and a connection can be added from a pasted URL, turned off and removed.

## Contributing

A connection type is an entry in the `TYPES` table in `index.html`, plus its fields in `openConn` and its status in `statusOf`. Ideas welcome:

- Reading amounts and due dates from the body of bill and pay-stub emails (Gmail search currently reads subjects and senders only)
- A standalone Google sign-in (OAuth client ID as a placeholder in the config) so the app runs without Claude
- Dropbox and OneDrive search through their own connectors

## License

MIT

## Scan my folders

On the Add tab, **Scan folders** searches the Mac folders listed in Connections for passports, licenses, visas, insurance, pay stubs and bills. You tick the files you want, and each one is copied to Google Drive and added as a record with the dates Claude reads from it (page 1 of a PDF is read on the Mac with `sips`, so nothing extra is downloaded). Nothing is skipped, so SSN and tax papers are included (untick any you do not want). Documents with no expiry go to a **Vault** tab, with full numbers shown. Files already backed up are not offered again. Test: `python3 tests/scan_test.py`.
