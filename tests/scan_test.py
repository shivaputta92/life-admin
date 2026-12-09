"""Browser test for "Scan my folders" on the Add tab, with mocked desktop, Google and Claude.

Run: python3 tests/scan_test.py   (needs playwright + chromium)
"""
import asyncio, base64, http.server, json, pathlib, shutil, tempfile, threading
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
PDF = base64.b64encode(b"%PDF-1.4 test").decode()
MOCK = """
(()=>{
const files={};window.__calls=[];window.__sheet=[];
const perms={'full-access':'granted',notifications:'granted','menu-bar':'granted'};
const desktop={
 install:{state:async()=>'installed'},
 permissions:{state:async n=>n?perms[n]:{...perms},request:async()=>({...perms}),manage:async()=>{}},
 window:{setOptions:async()=>({applied:'now'})},
 app:{dock:{setIcon:async()=>({written:true}),setBadge:async()=>true}},
 fs:{rm:async()=>{},readFile:async(p,enc)=>{if(p.endsWith('.jpg'))return btoa('x'.repeat(900));if(p.endsWith('.pdf'))return enc==='base64'?'%s':new Uint8Array([1]);if(files[p]==null)throw new Error('ENOENT: '+p);return files[p]},
  writeFile:async(p,d)=>{files[p]=d},exists:async p=>files[p]!=null,mkdir:async()=>{},copyFile:async(a,b)=>{files[b]=files[a]},stat:async()=>({isDirectory:true}),readdir:async()=>[]},
 os:{homedir:async()=>'/Users/me',tmpdir:async()=>'/tmp'},shell:{openPath:async()=>{}},
 childProcess:{exec:async(cmd)=>{window.__find=cmd;if(/^sips/.test(cmd))return{stdout:'',stderr:'',code:0};if(/^mdls/.test(cmd))return{stdout:'Passport text',stderr:'',code:0};return{stdout:['/Volumes/SSD/SHIVA/Family/Mom_Passport.pdf','/Volumes/SSD/SHIVA/Tax/2024 tax return.pdf','/Volumes/SSD/SHIVA/Car/geico policy.pdf','/Volumes/SSD/SHIVA/Photos/IMG_1.jpg','/Volumes/SSD/SHIVA/ssn card.pdf'].join('\\n'),stderr:'',code:0}},spawn:()=>({stdout:{on(){}},stderr:{on(){}},on:(e,f)=>{if(e==='close')setTimeout(()=>f(0),10)}})},
 notification:{show:async()=>{}},tray:{set:async()=>true,remove:async()=>{}}
};
const mcp={callTool:async(server,tool,input)=>{
 window.__calls.push([server,tool,input]);
 if(tool==='get_values')return{payload:{range:input.range,values:window.__sheet.map(r=>[...r])}};
 if(tool==='update_values'){window.__sheet=input.values.map(r=>[...r]);return{payload:{}}}
 if(tool==='search_files')return{payload:{files:[{id:'fold1'}]}};
 if(tool==='create_file')return{payload:{id:'drv'+window.__calls.length,viewUrl:'https://drive.google.com/file/d/drv'+window.__calls.length+'/view'}};
 if(tool==='search_threads')return{payload:{threads:[]}};
 return{payload:{}}},listTools:async()=>({servers:[{server:'Google Sheets'},{server:'Google Drive'}]})};
const sample=async(prompt)=>({text:JSON.stringify(/File name: "[^"]*passport/i.test(prompt)?{kind:'expiry',title:'Passport: Mom (India)',category:'Passport',date:'2034-05-09',notes:'Test.'}:{kind:'',title:'Policy',date:''})});
sample.limits=async()=>({images:true});
window.claude={use:async n=>n==='desktop'?desktop:n==='mcp'?mcp:n==='sample'?sample:null};
})();
""" % PDF

async def main():
    tmp = tempfile.mkdtemp()
    shutil.copy(ROOT / "index.html", tmp)
    pathlib.Path(tmp, "config.local.json").write_text(json.dumps({"connections": [
        {"type": "googleSheets", "name": "S", "spreadsheetId": "TEST_SHEET_ID_0123456789", "tab": "Records"},
        {"type": "googleDrive", "name": "D"},
        {"type": "localFolder", "name": "SSD", "path": "/Volumes/SSD/SHIVA"}]}))
    handler = lambda *a, **k: http.server.SimpleHTTPRequestHandler(*a, directory=tmp, **k)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(); errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        await pg.add_init_script(MOCK)
        await pg.goto(f"http://127.0.0.1:{srv.server_port}/index.html"); await pg.wait_for_timeout(1000)
        await pg.click(".nl:has-text('Add')")
        await pg.click("button:text-is('Scan folders')"); await pg.wait_for_timeout(600)
        t = await pg.inner_text("#main")
        assert "Mom_Passport.pdf" in t and "geico policy.pdf" in t, t
        assert "tax return" in t and "ssn card" in t and "IMG_1" not in t, t
        await pg.click("button:has-text('Back up 4 selected')"); await pg.wait_for_timeout(1500)
        t = await pg.inner_text("#main")
        assert "Copied 4 to Drive. Added 1 records" in t and "3 filed in the Vault" in t, t
        assert [c for c in await pg.evaluate("window.__calls") if c[1] == "create_file" and c[2].get("parentId") == "fold1"]
        await pg.wait_for_timeout(3500)
        sheet = await pg.evaluate("window.__sheet")
        assert any(r[2] == "Passport: Mom (India)" and r[4] == "2034-05-09" and "drive.google.com" in r[9] for r in sheet), sheet
        await pg.click(".nl:has-text('Vault')"); vt = await pg.inner_text("#main")
        assert "ssn card" in vt.lower() or "Policy" in vt, vt
        await pg.click(".nl:has-text('Add')")
        await pg.click("button:text-is('Scan again')"); await pg.wait_for_timeout(500)
        assert "Nothing new found" in await pg.inner_text("#main")
        assert not errors, errors
        await b.close()
    srv.shutdown(); print("scan test passed")
asyncio.run(main())
