"""Browser test for the Sheets sync merge and the connection config.

Needs: pip install playwright && playwright install chromium
Run:   python3 tests/sync_test.py
Serves a temp copy of the app with a fake config.local.json and a mocked Google connection.
"""
import asyncio, http.server, json, pathlib, shutil, tempfile, threading
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
HEADER = ["id","kind","title","category","date","amount","recur","gross","net","file","notes","paid","lastPaid"]
SHEET_ID = "TEST_SHEET_ID_0123456789"
import base64
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==")
MOCK = """
(()=>{
window.__sheet=[%s];window.__calls=[];
const mcp={callTool:async(server,tool,input)=>{
  window.__calls.push([server,tool,input]);
  if(tool==='get_values')return{payload:{range:input.range,values:window.__sheet.map(r=>[...r])}};
  if(tool==='update_values'){window.__sheet=input.values.map(r=>[...r]);return{payload:{}}}
  if(tool==='search_files')return{payload:{files:String(input.query).includes('modifiedTime')?[{id:'f1',title:'Car insurance 2027.pdf',viewUrl:'https://drive.google.com/file/d/f1/view',modifiedTime:'2026-12-01T00:00:00Z',mimeType:'application/pdf'}]:[]}};
  if(tool==='create_file')return{payload:{id:input.mimeType?'fold1':'drv1',viewUrl:input.mimeType?undefined:'https://drive.google.com/file/d/drv1/view'}};
  if(tool==='search_threads')return{payload:{threads:[{id:'abc123',messages:[{id:'abc123',subject:'Your insurance renewal',sender:'billing@example.com'}],messageCount:1}]}};
}};
const sample=async(prompt,opts)=>{window.__prompts=(window.__prompts||[]).concat([[prompt,!!(opts&&opts.images)]]);return{text:'Here: '+JSON.stringify({kind:'expiry',title:'Passport (US)',category:'Passport',date:'2027-03-04',amount:'',notes:'Renew 6 months early.'})}};
sample.limits=async()=>({images:true});
window.claude={use:async n=>n==='mcp'?mcp:n==='sample'?sample:null};
})();
""" % json.dumps(HEADER)

def serve(directory):
    handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=directory, **k)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

async def run(p, config):
    tmp = tempfile.mkdtemp()
    shutil.copy(ROOT / "index.html", tmp)
    if config is not None:
        pathlib.Path(tmp, "config.local.json").write_text(json.dumps(config))
    srv = serve(tmp)
    b = await p.chromium.launch()
    pg = await b.new_page()
    errors = []
    pg.on("pageerror", lambda e: errors.append(str(e)))
    await pg.add_init_script(MOCK)
    await pg.goto(f"http://127.0.0.1:{srv.server_port}/index.html")
    await pg.wait_for_timeout(700)
    return b, pg, errors, srv

async def main():
  async with async_playwright() as p:
      # 1. A real Sheet ID in config.local.json turns sync on and is used for every call.
      b, pg, errors, srv = await run(p, {"connections": [{"type": "googleSheets", "name": "Test sheet", "spreadsheetId": SHEET_ID, "tab": "Records"}]})
      # Add tab: upload a picture, Claude reads it, the file goes to Drive, the record is saved and synced.
      assert "+ ID or policy" not in await pg.inner_text("#main") and "+ Bill" not in await pg.inner_text("#main")
      await pg.click(".nl:has-text('Add')")
      await pg.fill("input[type=text]", "Passport")
      await pg.set_input_files("input[type=file]", {"name": "scan.png", "mimeType": "image/png", "buffer": PNG})
      await pg.wait_for_selector("text=Added", timeout=8000)
      added = await pg.inner_text("#main")
      assert "Passport" in added and "Mar 4, 2027" in added and "Open file" in added, added
      prompts = await pg.evaluate("window.__prompts")
      assert prompts and prompts[0][1] is True, prompts
      await pg.wait_for_timeout(3500)
      sheet = await pg.evaluate("window.__sheet")
      assert sheet[1][2] == "Passport" and sheet[1][4] == "2027-03-04" and "drv1" in sheet[1][9], sheet
      await pg.click(".nl:has-text('IDs')")
      assert "+ Add" not in await pg.inner_text("#main")
      calls = await pg.evaluate("window.__calls")
      assert all(c[2]["spreadsheetId"] == SHEET_ID for c in calls if c[1] in ("get_values", "update_values")), calls

      # 2. An edit made in the Sheet and a new row without an id are pulled in.
      await pg.evaluate("""()=>{const s=window.__sheet;s[1][4]='2027-05-05';
        s.push(['','bill','Water','Water / Sewer','12/20/2026','45.5','monthly','','','','','','']);}""")
      await pg.click(".nl:has-text('Connections')")
      assert "Test sheet" in await pg.inner_text("#main")
      await pg.click("text=Sync now")
      await pg.wait_for_timeout(900)
      await pg.click(".nl:has-text('Home bills')")
      assert "Water" in await pg.inner_text("#main")
      await pg.click(".nl:has-text('IDs')")
      assert "May 5, 2027" in await pg.inner_text("#main")

      # 3. Deleting a record in the app removes its row from the Sheet.
      await pg.click("text=Renew / edit")
      await pg.click("text=Delete")
      await pg.click("text=Click again")
      await pg.wait_for_timeout(3500)
      titles = [r[2] for r in (await pg.evaluate("window.__sheet"))[1:] if r[2]]
      assert titles == ["Water"], titles
      # Check all: one click tests every connection and the summary counts active ones.
      await pg.click(".nl:has-text('Connections')")
      await pg.click("button:text-is('Check all')")
      await pg.wait_for_timeout(800)
      conn = await pg.inner_text("#main")
      assert "active" in conn and "Search works" in conn and "2 active" in conn, conn
      # 8. Sync now: pulls the Sheet, scans Gmail and Drive, lists new finds once, and Dismiss removes one.
      await pg.click(".nl:has-text('Home')")
      await pg.click("#navlinks button:text-is('Sync now')")
      await pg.wait_for_timeout(800)
      home = await pg.inner_text("#main")
      assert "New finds (1)" in home and "Car insurance 2027.pdf" in home, home
      await pg.click("#navlinks button:text-is('Sync now')")
      await pg.wait_for_timeout(800)
      assert "New finds (1)" in await pg.inner_text("#main")
      await pg.click("button:text-is('Dismiss')")
      await pg.wait_for_timeout(300)
      assert "New finds" not in await pg.inner_text("#main")
      await pg.click("#navlinks button:text-is('Sync now')")
      await pg.wait_for_timeout(800)
      assert "New finds" not in await pg.inner_text("#main")
      assert not errors, errors
      await b.close(); srv.shutdown()

      # 4. The placeholders in config.example.json seed nothing: no Sheets connection, no Sheet calls.
      b, pg, errors, srv = await run(p, json.loads(open(ROOT / "config.example.json").read()))
      await pg.wait_for_timeout(800)
      calls = await pg.evaluate("window.__calls")
      assert not [c for c in calls if c[0] == "Google Sheets"], calls
      await pg.click(".nl:has-text('Connections')")
      text = await pg.inner_text("#main")
      assert "Google Drive" in text and "Sheet …" not in text, text

      # 5. Add a Sheets connection from the Connections tab by pasting a URL: the ID is extracted and sync starts.
      await pg.click("text=+ Add connection")
      await pg.select_option(".modal select", "googleSheets")
      await pg.fill(".modal input[placeholder*='Paste']", "https://docs.google.com/spreadsheets/d/" + SHEET_ID + "/edit#gid=0")
      await pg.click(".modal .btn.pri")
      await pg.wait_for_timeout(1000)
      calls = await pg.evaluate("window.__calls")
      assert [c for c in calls if c[1] == "get_values" and c[2]["spreadsheetId"] == SHEET_ID], calls
      assert "Synced" in await pg.inner_text("#main")

      # 6. Turn off, then remove (two clicks) the connection.
      row = pg.locator(".row", has_text="Google Sheets").first
      await row.get_by_text("Turn off").click()
      assert "Off" in await pg.inner_text("#main")
      await row.get_by_text("Remove").click()
      await row.get_by_text("Confirm remove").click()
      await pg.wait_for_timeout(300)
      assert "Sheet …" not in await pg.inner_text("#main")
      # 7. Gmail: add the connection, search shows the email, the scan lists it, Track stores only title and link.
      await pg.click("text=+ Add connection")
      await pg.select_option(".modal select", "gmail")
      await pg.click(".modal .btn.pri")
      await pg.wait_for_timeout(300)
      await pg.click("text=Find bills & stubs")
      await pg.wait_for_timeout(500)
      assert "Your insurance renewal" in await pg.inner_text("#main")
      await pg.click("button:text-is('Track…')")
      await pg.click(".modal button:text-is('Bill')")
      await pg.fill(".modal input[type=date]", "2027-01-15")
      await pg.click(".modal .btn.pri")
      await pg.wait_for_timeout(300)
      await pg.click(".nl:has-text('Home bills')")
      assert "Your insurance renewal" in await pg.inner_text("#main")
      calls = await pg.evaluate("window.__calls")
      gm = [c for c in calls if c[0] == "Gmail"]
      assert gm and all(c[1] == "search_threads" for c in gm), gm
      # Check all: one click tests every connection and the summary counts active ones.
      await pg.click(".nl:has-text('Connections')")
      await pg.click("button:text-is('Check all')")
      await pg.wait_for_timeout(800)
      conn = await pg.inner_text("#main")
      assert "active" in conn and "Search works" in conn and "2 active" in conn, conn
      # 8. Sync now: pulls the Sheet, scans Gmail and Drive, lists new finds once, and Dismiss removes one.
      await pg.click(".nl:has-text('Home')")
      await pg.click("#navlinks button:text-is('Sync now')")
      await pg.wait_for_timeout(800)
      home = await pg.inner_text("#main")
      assert "New finds (1)" in home and "Car insurance 2027.pdf" in home, home
      await pg.click("#navlinks button:text-is('Sync now')")
      await pg.wait_for_timeout(800)
      assert "New finds (1)" in await pg.inner_text("#main")
      await pg.click("button:text-is('Dismiss')")
      await pg.wait_for_timeout(300)
      assert "New finds" not in await pg.inner_text("#main")
      await pg.click("#navlinks button:text-is('Sync now')")
      await pg.wait_for_timeout(800)
      assert "New finds" not in await pg.inner_text("#main")
      assert not errors, errors
      await b.close(); srv.shutdown()
      print("all tests passed")

asyncio.run(main())
