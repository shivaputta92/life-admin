# Life Admin

**One place for the paperwork that never stops.** Passports, licenses, insurance, bills, paychecks, birth certificates, visas: find any of it in seconds, get warned before it expires, and keep safe copies in your own Google Drive.

<p align="center">
  <img src="docs/home-screenshot.png" alt="Life Admin home screen with expiring IDs, bills due and net pay" width="900">
</p>

<p align="center"><sub>Screenshots use invented sample data.</sub></p>

**Also on your phone:** [Life Admin for Android](https://github.com/shivaputta92/life-admin-android) is a view-only companion app. This Mac app is the admin (uploads, scans, Claude reads your documents); the Android app finds your records sheet in your own Google Drive and lets you view, search and download.

## What it does

1. **Search everything from one box.** Ask for "passport", "pay stub" or "birth certificate" and get your tracked records, files on your Mac (through Spotlight) and files in Google Drive together.
2. **A tab for each kind of thing.** IDs and policies, home bills, paychecks and a Vault for documents that do not expire (certificates, Social Security cards, titles, tax papers). Open a tab to see everything you have, no searching needed.
3. **Safe copies, organized.** Every document is copied to Google Drive, sorted into folders such as Passports, Immigration and Paychecks and Tax, and every record is kept in a Google Sheet you can open on your phone.
4. **It reads documents for you.** Drop in a photo, scan or PDF, or scan your Mac folders. Claude reads each file, works out what it is, fills in the dates, numbers and amounts, files it in Drive and adds the record.

And the app watches the dates: macOS alerts at 90, 30 and 7 days and on the day, plus a Dock badge and a menu bar count.

## A look around

| | |
| --- | --- |
| ![Search across records, Mac files and Google Drive](docs/search.png)<br>**Search.** Records, Mac files and Google Drive in one result. | ![IDs and policies with expiry countdowns](docs/ids.png)<br>**IDs and policies.** Every expiry date, colour-coded. |
| ![Home bills with due dates and amounts](docs/bills.png)<br>**Home bills.** Due dates, amounts and repeats. "Mark paid" rolls a monthly bill to the next date. | ![Paychecks with gross and net pay and year totals](docs/paychecks.png)<br>**Paychecks.** Gross and net per check, with year totals. Net pay has an eye icon to hide it. |
| ![Vault for documents that do not expire](docs/vault.png)<br>**Vault.** Certificates, SSN cards, titles, tax papers, all in one list. | ![Add a document or scan your folders](docs/add.png)<br>**Add.** Drop a file in, or scan your Mac folders and tick what to keep. |
| ![Connections list](docs/connections.png)<br>**Connections.** See, test, turn off or remove everything the app is linked to. | |

## Features

- **One Add tab.** Upload a photo, screenshot, PDF or text file and give it an optional name. Claude reads it, decides if it is an ID or policy, a bill, a paycheck or a Vault document, fills in the details, saves the file to Google Drive and adds the record. You can edit or undo it right away.
- **Scan my folders.** On the Add tab, **Scan folders** searches the Mac folders listed in Connections (Downloads, an external drive, anything you add) for passports, licenses, visas, insurance, pay stubs and bills. You tick the files to keep, and each one is copied to Drive and added as a record. Page 1 of a PDF is read on the Mac with `sips` and Spotlight text, so nothing extra is downloaded. Files already backed up are not offered again. Nothing is skipped by default, so SSN and tax papers are included; untick any you do not want.
- **Expiry tracker** for passports, licenses, car and home insurance, registration and immigration documents.
- **Home bills** with due dates, amounts and repeat schedules.
- **Paychecks** with gross and net pay and year totals. Net pay can be hidden with one click.
- **Vault** for documents with no expiry date. Full numbers are shown, nothing is masked.
- **Drive folders by type.** New uploads go into Passports, Birth and Marriage Certificates, Immigration, Driver Licenses, Paychecks and Tax, Vehicles and Car Insurance, Health Insurance, Home and Bills, or Other Documents. The folders are created inside a `Life Admin Uploads` folder the first time they are needed.
- **Google Sheets sync** so the same records are on your phone and other devices. Edits made in the Sheet come back into the app.
- **A Connections tab** to see, test, add, edit, turn off and remove everything the app is linked to.

## Privacy and security

Read this before you put real documents in.

- **Your data stays in your accounts.** Records live in a JSON file in `~/LifeAdmin` on your Mac, a Google Sheet in your Google account and files in your Google Drive. There is no Life Admin server.
- **Full numbers are stored in plain text.** The Vault and the notes show full passport, license, SSN and policy numbers, and the Sheet holds the same text. That is convenient and also sensitive: keep the Drive folder and the Sheet private, do not share them broadly, and turn on 2-step verification for the Google account.
- **Claude reads your documents.** To pull out dates and numbers, the app sends the document (page 1 of a PDF, or the image) to Claude through your own Claude account. If you would rather not do that for a file, untick it in the scan list or do not add it.
- **No passwords in the app.** Google sign-in happens in Google's own window through Claude's connection. The app never sees a password or token.
- **Nothing is deleted without you.** Removing a connection only stops the app using it. The app never deletes your files from Drive or your Mac.
- **Safe rendering.** Text from files and Google is shown as text, never HTML, and spreadsheet cells starting with `=`, `+`, `-` or `@` are neutralised before they reach the Sheet.

## What you need

The app is one HTML file with no build step and no dependencies. It runs in two ways:

| Mode | How | What works |
| --- | --- | --- |
| **Browser preview** | Open `index.html` in any browser | Everything except file search, folder scan and Google. Records stay in that browser. |
| **Full app** | Publish `index.html` as an artifact in [Claude](https://claude.ai) and install it as a Mac app | Everything, including Spotlight search, folder scan, alerts, Google Drive search and Google Sheets sync, using your own connected Google account. |

Google access goes through Claude's Drive and Sheets connections, so the full app needs a Claude account. A standalone Google sign-in is a possible future addition (see Contributing).

## Setup (full app)

1. **Connect Google in Claude.** In Claude, connect the Google Drive and Google Sheets connectors. You sign in on Google's own page and approve access.
2. **Create the Sheet.** Make a Google Sheet with a tab named `Records` and this header in `A1:M1`:
   `id, kind, title, category, date, amount, recur, gross, net, file, notes, paid, lastPaid`
   (`kind` is `expiry`, `bill`, `pay` or `doc`.)
3. **Publish the page.** Publish `index.html` as an artifact and declare these capabilities:
   - `desktop`
   - `sample` with images on (reads uploaded documents)
   - `mcp` with `Google Sheets` (`get_values`, `update_values`) and `Google Drive` (`search_files`, `create_file`), plus one `Gmail` entry (`search_threads`) for each Gmail account you want to search. Each account you connect in Claude is its own connector, named like `Gmail`, `Gmail ab12cd34`
4. **Tell the app which Sheet to use.** Open the Connections tab and add a Google Sheets connection (paste the Sheet's URL), or preset it in `config.local.json` (see Connections).
5. **Add the folders you want scanned** (for example Downloads, or an external drive) as Mac folder connections.
6. **Install it as a Mac app** from the Claude desktop app, then allow file access and alerts when asked.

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
python3 tests/scan_test.py
```

Both tests serve a temporary copy of the app with a fake config and mocked Google, Mac and Claude connections. `sync_test.py` checks that config seeds connections, Sheet edits are pulled in, deletions reach the Sheet, placeholders are ignored, and a connection can be added from a pasted URL, turned off and removed. `scan_test.py` checks the folder scan, the Drive upload, the Vault and that already backed-up files are not offered twice.

### Regenerating the screenshots

The pictures in `docs/` are made from invented sample data, so no real information is in the repository:

```
python3 docs/make_screenshots.py
```

## Contributing

A connection type is an entry in the `TYPES` table in `index.html`, plus its fields in `openConn` and its status in `statusOf`. Ideas welcome:

- Scan folders on a schedule, so new files are picked up without pressing a button
- Reading amounts and due dates from the body of bill and pay-stub emails (Gmail search currently reads subjects and senders only)
- A standalone Google sign-in (OAuth client ID as a placeholder in the config) so the app runs without Claude
- Dropbox and OneDrive search through their own connectors

Please never commit real documents, numbers or IDs. `config.local.json` is git-ignored for that reason.

## License

MIT
