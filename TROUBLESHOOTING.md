# CricIQ troubleshooting

### Start opens and closes

Extract the complete package. In a GitHub checkout, first install Python 3.14 x64 and Node.js 24, then run `.\Install.bat` to create the local environment and build `dist`. The separate portable edition already contains `runtime` and `dist`. Open PowerShell in the project folder and run `& '.\Start CricIQ.cmd'`. Starting the launcher again can reopen an existing server. The server is local to your machine.

### Slow startup or no browser tab

The initial load reads libraries, aggregates 7,517 match records and loads model files. Leave the console open. Once startup finishes, visit [the local app](http://127.0.0.1:8124/) manually if your browser association did not open. Use Ctrl+C in the hosting console to stop. For a different port, run the following in PowerShell.

```powershell
$env:CRICIQ_PORT='8210'
& '.\Start CricIQ.cmd'
```

### Extraction failures or a missing DLL

Use Windows x64 and a short path in a writable directory. Re-extract if a file was skipped. Check the ZIP with `Get-FileHash .\CricIQ-Windows-x64.zip -Algorithm SHA256` against the supplied checksum. If a required Microsoft C++ runtime is missing on a clean PC, use [Microsoft's x64 redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe). Avoid downloading individual DLL files. No global Python environment is necessary for the portable release.

### Installation check

Run `.\Install.bat` to confirm local initialization. The portable runtime has an isolated package path. Do not add other Python libraries to it. Source-only installations use a local virtual environment with Python 3.14. Run `.\.venv\Scripts\python.exe` in place of `.\runtime\python.exe` in developer commands. Installation of missing dependencies or downloading new archives requires network access.

### Data or model errors

Inspect `criciq.log` and keep `models/current.txt`, its matching JSON and joblib artifact together. Restore the release files from the ZIP or rerun preparation and training in that order. Switching the model version without restoring the corresponding historical data changes inference. The archive is static until refreshed. No matches from a paid feed are included.

### Live input and lineups

Enter 12.5 for 12 overs and 5 legal deliveries. The next legal ball is 13.0. An external JSON feed must support browser cross-origin requests. A keeper might not have a recorded stumping in a sparse archive. Use the keeper confirmation control or manually select eleven unique players per side. A historical player may have played for both franchises. Remove any overlap in the XIs.

### Saved history

SQLite is initialized in `data/criciq.db`. Run from a writable folder, outside the ZIP. Stop the server before copying this file as a backup. Exporting a report does not back up the database. Favorites and history share one record, so deleting a row removes it from both views. Browser preferences remain in local storage.

### Developer build

From a fresh source checkout run `npm.cmd ci` and `npm.cmd run build` with Node 24. Vite may log nonfatal module directive warnings for Framer Motion. The bundled site works offline, including the API explorer at `/docs`. For browser QA, choose an installed Chrome or Edge browser as described in the README.

