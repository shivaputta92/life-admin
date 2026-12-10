"""Builds the README screenshots from invented sample data (nothing personal).

Run: python3 docs/make_screenshots.py   (needs playwright + chromium)
"""
import asyncio, base64, datetime as dt, http.server, json, pathlib, shutil, tempfile, threading
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "docs"
PDF = base64.b64encode(b"%PDF-1.4 sample").decode()
T = dt.date.today()
d = lambda n: (T + dt.timedelta(days=n)).isoformat()
HEAD = "id kind title category date amount recur gross net file notes paid lastPaid".split()
F = "https://drive.google.com/file/d/SAMPLE/view"
ROWS = [
 ["e1","expiry","Passport: Alex Morgan (US)","Passport",d(1800),"","","","",F,"Passport no: 000000000. Issued 2021, valid 10 years.",""],
 ["e2","expiry","Passport: Sam Morgan (US)","Passport",d(24),"","","","",F,"Child passport, renew before summer travel.",""],
 ["e3","expiry","Driver license: Alex (Ohio)","Driver license",d(41),"","","","",F,"License no: AB123456.",""],
 ["e4","expiry","Car insurance: Sample Mutual, 2024 Sedan","Car insurance",d(68),"","","","",F,"Policy no: SM-0000-1111. 6-month term.",""],
 ["e5","expiry","Car registration: Sedan (plate ABC1234)","Car registration",d(120),"","","","",F,"Renew online.",""],
 ["e6","expiry","Home insurance: Example Home Co","Home insurance",d(160),"","","","",F,"Policy no: EH-2222.",""],
 ["b1","bill","Mortgage","Mortgage",d(6),"1842.50","monthly","","","","Autopay on the 15th.",""],
 ["b2","bill","Internet","Internet",d(9),"59.99","monthly","","","","",""],
 ["b3","bill","Electric","Electric",d(12),"96.20","monthly","","","","",""],
 ["b4","bill","HOA dues","HOA",d(25),"145","monthly","","","","",""],
 ["b5","bill","Property tax (2nd half)","Property tax",d(52),"2310","once","","","","",""],
 ["p1","pay","Acme Corp",  "",d(-5), "","","4615.38","3342.10",F,"Pay period 2 weeks.",""],
 ["p2","pay","Acme Corp",  "",d(-19),"","","4615.38","3342.10",F,"",""],
 ["p3","pay","Acme Corp",  "",d(-33),"","","4615.38","3338.55",F,"",""],
 ["p4","pay","Acme Corp",  "",d(-47),"","","4615.38","3342.10",F,"",""],
 ["p5","pay","Acme Corp",  "",d(-61),"","","4615.38","3342.10",F,"",""],
 ["v1","doc","Birth certificate: Sam Morgan","Birth certificate",d(-700),"","","","",F,"Certificate no: 000000. State file no: 0000000000.",""],
 ["v2","doc","Marriage certificate: Alex and Jordan Morgan","Marriage",d(-2100),"","","","",F,"Registered 2019. Registration no: 00/0000.",""],
 ["v3","doc","Vehicle title: 2024 Sedan","Vehicle title",d(-400),"","","","",F,"Title no: 00 0000 0000.",""],
 ["v4","doc","Social Security card: Sam Morgan","Social Security","","","","","",F,"SSN: 000-00-0000 (sample).",""],
 ["v5","doc","Employment authorization (EAD) card","Immigration",d(900),"","","","",F,"Category C26. Valid to 3 years from issue.",""],
 ["v6","doc","W-2 for last year: Alex Morgan","Tax",d(-300),"","","","",F,"Box 1 wages: 00,000.00.",""],
]
ROWS = [[str(x) for x in r] for r in ROWS]
SEED = [HEAD] + ROWS
MOCK = """
(()=>{
const files={};window.__calls=[];window.__SEED=%s;window.__sheet=window.__SEED.map(r=>[...r]);
const perms={'full-access':'granted',notifications:'granted','menu-bar':'granted'};
const desktop={
 install:{state:async()=>'installed'},
 permissions:{state:async n=>n?perms[n]:{...perms},request:async()=>({...perms}),manage:async()=>{}},
 window:{setOptions:async()=>({applied:'now'})},
 app:{dock:{setIcon:async()=>({written:true}),setBadge:async()=>true}},
 fs:{rm:async()=>{},readFile:async(p,enc)=>{if(p.endsWith('.pdf'))return enc==='base64'?'%s':new Uint8Array([1]);if(files[p]==null)throw new Error('ENOENT: '+p);return files[p]},
  writeFile:async(p,d)=>{files[p]=d},exists:async p=>files[p]!=null,mkdir:async()=>{},copyFile:async(a,b)=>{files[b]=files[a]},stat:async()=>({isDirectory:true}),readdir:async()=>[]},
 os:{homedir:async()=>'/Users/me',tmpdir:async()=>'/tmp'},shell:{openPath:async()=>{}},
 childProcess:{exec:async()=>({stdout:'',stderr:'',code:0}),spawn:()=>{let dcb=null;return{stdout:{on(c,f){if(c==='data')dcb=f}},stderr:{on(){}},on:(e,f)=>{if(e==='close')setTimeout(()=>{dcb&&dcb('/Users/me/Documents/Taxes/Alex passport scan.pdf\\n/Users/me/Downloads/passport renewal form.pdf\\n/Users/me/Documents/Family/Sam passport photo.jpg\\n');f(0)},20)}}}},
 notification:{show:async()=>{}},tray:{set:async()=>true,remove:async()=>{}}
};
const mcp={callTool:async(server,tool,input)=>{
 if(tool==='get_values')return{payload:{range:input.range,values:window.__sheet.map(r=>[...r])}};
 if(tool==='update_values'){window.__sheet=input.values.map(r=>[...r]);return{payload:{}}}
 if(tool==='search_files')return{payload:{files:/passport/i.test(JSON.stringify(input))?[{id:'a1',title:'Alex passport.pdf',name:'Alex passport.pdf',mimeType:'application/pdf',viewUrl:'https://drive.google.com/file/d/SAMPLE/view'},{id:'a2',title:'Sam passport.pdf',name:'Sam passport.pdf',mimeType:'application/pdf',viewUrl:'https://drive.google.com/file/d/SAMPLE/view'}]:[]}};
 if(tool==='search_threads')return{payload:{threads:[]}};
 return{payload:{}}},listTools:async()=>({servers:[{server:'Google Sheets'},{server:'Google Drive'}]})};
const sample=async()=>({text:'{}'});sample.limits=async()=>({images:true});
window.claude={use:async n=>n==='desktop'?desktop:n==='mcp'?mcp:n==='sample'?sample:null};
})();
""" % (json.dumps(SEED), PDF)

SHOTS = [("home", "Home", False), ("ids", "IDs & policies", False), ("bills", "Home bills", False),
         ("paychecks", "Paychecks", True), ("vault", "Vault", False), ("add", "Add", False),
         ("connections", "Connections", False), ("search", "Search", False)]

async def main():
    tmp = tempfile.mkdtemp()
    shutil.copy(ROOT / "index.html", tmp)
    pathlib.Path(tmp, "config.local.json").write_text(json.dumps({"connections": [
        {"type": "googleSheets", "name": "Life Admin Records", "spreadsheetId": "SAMPLE_SHEET_ID_0123456789", "tab": "Records"},
        {"type": "googleDrive", "name": "Google Drive"},
        {"type": "localFolder", "name": "Documents", "path": "/Users/me/Documents"},
        {"type": "localFolder", "name": "Downloads", "path": "/Users/me/Downloads"}]}))
    handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=tmp, **k)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        ctx = await b.new_context(viewport={"width": 1180, "height": 760}, device_scale_factor=2)
        pg = await ctx.new_page()
        await pg.add_init_script(MOCK)
        await pg.goto(f"http://127.0.0.1:{srv.server_port}/index.html"); await pg.wait_for_timeout(2500)
        for name, label, show_net in SHOTS:
            await pg.click(f".nl:has-text('{label}')"); await pg.wait_for_timeout(500)
            if name == "paychecks" and await pg.locator("button.eye[title='Show net pay']").count():
                await pg.locator("button.eye").first.click(); await pg.wait_for_timeout(300)
            if name == "search":
                await pg.fill("input[type=search]", "passport"); await pg.press("input[type=search]", "Enter"); await pg.wait_for_timeout(1500)
            if name != "home":
                await pg.screenshot(path=str(OUT / f"{name}.png")); print("saved", name)
        await pg.click(".nl:has-text('Home')"); await pg.wait_for_timeout(300)
        await pg.screenshot(path=str(OUT / "home-screenshot.png"))
        await b.close()
    srv.shutdown()
asyncio.run(main())
