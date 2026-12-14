// Unit tests for the offline page's validation and export decisions.
// The stand-in canvas does not check the visual quality of a rendered image.
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import vm from "node:vm";

const html=readFileSync(new URL("../skills/product-marketing-studio/assets/poster.html",import.meta.url),"utf8");
const code=html.match(/<script>([\s\S]+?)<\/script>/)[1];
assert.ok(html.includes("connect-src 'none'"));
assert.doesNotMatch(code,/\b(fetch|WebSocket|sendBeacon|XMLHttpRequest)\s*\(/);
const labels=[];
const context2d={
  fillRect(){},drawImage(){},fillText(s){labels.push(s)},measureText(s){return {width:s.length*32}},
  createLinearGradient(){return {addColorStop(){}}},
  getImageData(x,y,w,h){
    const data=new Uint8ClampedArray(w*h*4);
    data.fill(255,0,data.length/2);
    return {data};
  }
};
const fields={};
let clicked=0;
function element(id){
  return {id,value:"",checked:false,disabled:false,click(){clicked++},remove(){},
    getContext(){return context2d},addEventListener(event,f){this[event]=f},
    toBlob(fn,type){assert.equal(type,"image/png");fn({})}};
}
for (const m of html.matchAll(/ id="([^"]+)"/g)) fields[m[1]]=element(m[1]);
const document={body:{append(){}},getElementById(id){return fields[id]},querySelectorAll(){return Object.values(fields)},
  createElement:element};
const sandbox={document,URL:{createObjectURL(){return "blob:test"},revokeObjectURL(){}},setTimeout(){}};
vm.createContext(sandbox);
vm.runInContext(code,sandbox);
function render(source=""){
  labels.length=0;
  vm.runInContext(source+";render()",sandbox);
  return !fields.save.disabled;
}
assert.equal(render(),false);
fields.mode.value="teaser";
fields.name.value="翻盖随行杯";
fields.headline.value="进站前，\n先喝一口";
fields.disclosure.value="广告";
fields.spec.value="360 mL";
assert.equal(render("pictures.photo={naturalWidth:1080,naturalHeight:1440}"),true);
fields.save.onclick();
assert.equal(clicked,1);
for (const bad of ["仅剩 3 件","已上架","有货","供货价", "109元","售价 109","第一行\n第二行\n第三行"]) {
  fields.headline.value=bad;
  assert.equal(render(),false,bad);
}
fields.headline.value="进站前，先喝一口";
fields.mode.value="price";
fields.price.value="129.90";
assert.equal(render(),false);
fields.verified.checked=true;
assert.equal(render(),true);
assert(labels.includes("¥129.90"));
fields.mode.value="sale";
assert.equal(render(),false);
assert.equal(render("pictures.code={naturalWidth:198,naturalHeight:200}"),false);
assert.equal(render("pictures.code={naturalWidth:198,naturalHeight:198}"),true);
fields.mode.value="teaser";
fields.mode.input();
assert(!fields.verified.checked);
assert.equal(fields.price.value,"");
assert.equal(render(),true);
assert(!labels.some(s=>s.startsWith("¥")||s==="长按查看"));
fields.clear.onclick();
assert.equal(render(),false);
console.log("PASS · draft, sales, code layout, reset, local export decisions");
