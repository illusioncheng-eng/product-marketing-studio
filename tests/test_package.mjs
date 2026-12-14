// Compare the browser's six downloads with the Python packager, entry by entry.
import assert from "node:assert/strict";
import {readFileSync, mkdtempSync, rmSync, writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {fileURLToPath} from "node:url";
import {execFileSync} from "node:child_process";
import vm from "node:vm";

const root=fileURLToPath(new URL("../",import.meta.url));
const html=readFileSync(join(root,"package.html"),"utf8");
const code=html.match(/<script>([\s\S]+?)<\/script>/)[1];
assert.match(html,/connect-src 'none'/);
assert.doesNotMatch(code,/\b(fetch|XMLHttpRequest|WebSocket|sendBeacon)\s*\(/);
const mock={webkitdirectory:true};
const env={TextEncoder,TextDecoder,Blob,document:{getElementById(){return mock}}};
vm.createContext(env);
vm.runInContext(code,env);
const selected=["LICENSE",...["SKILL.md","references/commands.md","references/playbook.md",
  "scripts/launch.py","assets/poster.html"].map(k=>"skills/product-marketing-studio/"+k)].map(key=>{
    const body=readFileSync(join(root,key));
    return {webkitRelativePath:"export/"+key,size:body.length,arrayBuffer:async()=>Uint8Array.from(body).buffer};
  });
let accidentalRead=false;
const unrelated={webkitRelativePath:"export/notes.txt",size:10,arrayBuffer(){accidentalRead=true}};
const results=await env.build([unrelated,...selected]);
assert.equal(accidentalRead,false);
assert.equal(results.length,6);
await assert.rejects(env.build(selected.slice(1)),/完整项目/);
await assert.rejects(env.build([...selected,selected[0]]),/重复/);
await assert.rejects(env.build([{...selected[0],size:1900001},...selected.slice(1)]),/过大/);
await assert.rejects(env.build([{...selected[0],webkitRelativePath:"other/LICENSE"},...selected.slice(1)]),/来源/);
await assert.rejects(env.build([{...selected[0],arrayBuffer:()=>new Uint8Array([65])},...selected.slice(1)]),/许可证/);
const temp=mkdtempSync(join(tmpdir(),"studio-test-"));
try{
  for(const item of results){
    assert.match(item.file,/^[a-z.-]+$/);
    writeFileSync(join(temp,item.file),new Uint8Array(await item.blob.arrayBuffer()));
  }
  execFileSync(process.env.PYTHON||"python3",["-B","-c",String.raw`
import io, sys, zipfile
from pathlib import Path
sys.path.insert(0, "tools")
import package
base=Path(sys.argv[1])
refs=package.build(base/"python")
assert {x.name for x in base.iterdir() if x.is_file()}==set(refs)-{"SHA256SUMS.txt"}
def members(data):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.testzip() is None
        assert len(set(archive.namelist()))==len(archive.namelist())
        return {entry:archive.read(entry) for entry in archive.namelist()}
for file, expected in refs.items():
    if file=="SHA256SUMS.txt": continue
    got=(base/file).read_bytes()
    if file.endswith(".zip"):
        assert members(got)==members(expected),file
    else:
        assert got==expected,file
`,temp],{cwd:root,stdio:"inherit"});
}finally{rmSync(temp,{recursive:true,force:true})}
console.log("PASS · six local downloads, archive contents, input exclusions and error handling");
