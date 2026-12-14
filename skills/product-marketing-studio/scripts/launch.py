#!/usr/bin/env python3
"""Offline product marketing records and unit economics. Requires Python 3.9+."""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import secrets
import sys
import tempfile
import unicodedata
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP
from pathlib import Path
from statistics import median

VERSION = "1.0.0"
TZ = dt.timezone(dt.timedelta(hours=8))
STAGES = {"plan":"选品筹备","teaser":"上架预热","live":"正式售卖","repeat":"持续推广","paused":"暂停推广"}
NEXT = {"plan":"确认同款外观、规格和目标人群，区分建议价与实售价。",
        "teaser":"准备无价无购买码的预热稿，保留无字底图和原始文案。",
        "live":"核对当天在售渠道、规格、售价和可售数，有同款原码时复扫。",
        "repeat":"复核当期信息，换场景或人群，删去上次的活动和时效承诺。",
        "paused":"保留资料及历史版本，暂停使用购买引导。"}
ID = re.compile(r"pm-[a-f0-9]{12}")
PRIVATE = re.compile(r"密码|凭证|密钥|身份证|银行卡|手机号码|客户名单|成本|底价|采购价|供货价|毛利|access.token|api.key|bearer\s+|cookie[=:]|://|[?&](?:token|key)=|[\n\r\t]", re.I)
PROMISE = re.compile(r"现货|有货|库存充足|仅剩|可售[量数]?[为约:]*\d|库存[为约:]*\d|还剩\d|售卖中|开售啦|已上架|立即[下购]|现在[下买]|下单|扫码[买购]|长按[购选]|抢购|随拍随发|购买链接|限时[优惠折]|今日发货|点击购买|instock|ordernow|buynow", re.I)
PRICE = re.compile(r"[¥￥$€£]\s*\d+(?:\.\d+)?|(?:售价|到手价|标价|活动价|仅售|现价|只卖|价格|预售价)\s*[:为约]?\s*\d+(?:\.\d+)?|\d+(?:\.\d+)?\s*(?:元|块钱|块(?=$|[，。！？\s])|rmb|cny|usd)",re.I)
CENT = Decimal(".01")

def today():
    return dt.datetime.now(TZ).date().isoformat()

def need(ok, message):
    if not ok:
        raise ValueError(message)

def norm(s):
    return re.sub(r"[\s\-_./]+", "", unicodedata.normalize("NFKC", str(s)).casefold())

def plain(s, optional=False, maximum=100):
    need(isinstance(s,str), "字段必须是文字。")
    s = s.strip()
    need((s or optional) and len(s)<=maximum and not PRIVATE.search(s), "请使用简短、无敏感信息的商品资料，不保存网址、报价或账号。")
    return s

def number(v, label, allow_zero=True, maximum="100000000"):
    s = str(v)
    need(re.fullmatch(r"(?:0|[1-9][0-9]{0,8})(?:\.[0-9]{1,4})?",s),label+"请输入非负数字，最多四位小数。")
    x = Decimal(s)
    need((allow_zero or x > 0) and x<=Decimal(maximum),label+"超出范围。")
    return x

def money(x):
    return format(x.quantize(CENT,rounding=ROUND_HALF_UP),"f")

def price(data):
    """No file access. cost & fixed are per unit, fee_pct & target_pct are percentages of selling price."""
    need(isinstance(data,dict) and set(data)<=set("cost fixed fee_pct target_pct candidates peers".split()),"测算只接受约定字段。")
    cost = number(data.get("cost"),"单位进货价")
    fixed = number(data.get("fixed",0),"每件其他费用")
    total = cost + fixed
    need(total>0, "需要正的单位总支出。")
    fee = number(data.get("fee_pct",0),"费率",maximum="100")/100
    target = number(data.get("target_pct"),"目标贡献率",maximum="100")/100
    need(fee+target<1,"费率与目标贡献率之和必须小于 100%。")
    def floor(rate):
        return format((total/(1-fee-rate)).quantize(CENT,rounding=ROUND_CEILING),"f")
    def values(k):
        rows=data.get(k,[])
        need(isinstance(rows,list) and len(rows)<=100,"价格组应是最多一百项的数组。")
        vals=[number(v,k,False) for v in rows]
        need(all(v==v.quantize(CENT) for v in vals),"候选售价和竞品价格最多保留两位小数。")
        return vals
    peers=values("peers")
    candidates=[]
    for p in values("candidates"):
        contribution=p*(1-fee)-total
        candidates.append({"price":money(p),"contribution":money(contribution),
                           "contribution_pct":money(100*contribution/p),"meets_target":contribution>=p*target})
    return {"use":"内部试算，未保存。非平台售价，未提供的费用不计。","unit_outlay":money(total),
            "break_even":floor(0),"target_floor":floor(target),"candidates":candidates,
            "peer_count":len(peers),"peer_median":money(median(peers)) if peers else None,
            "omitted":[k for k in ("fixed","fee_pct") if k not in data]}

def read_record(path):
    need(not path.is_symlink() and path.is_file() and path.stat().st_size<65536, "请检查商品档案原件。")
    row=json.loads(path.read_text(encoding="utf8"))
    need(isinstance(row,dict) and row["id"]==path.parent.name and row["stage"] in STAGES,"档案编号或阶段不匹配。")
    return row

def folder(root, cid):
    need(ID.fullmatch(cid) and not root.is_symlink() and not (root/cid).is_symlink(),"本地编号或档案目录无效。")
    return root/cid

def read(root,cid):
    d=folder(root,cid)
    revisions=sorted(d.glob("[0-9][0-9][0-9][0-9][0-9][0-9].json"))
    need(revisions,"本地未找到此商品档案。")
    row=read_record(revisions[-1])
    need(int(revisions[-1].stem)==row["revision"],"档案版本不一致。")
    return row

def record(root,row):
    d=folder(root,row["id"])
    d.mkdir(parents=True,exist_ok=True,mode=0o700)
    row=dict(row,revision=row.get("revision",0)+1,updated_at=dt.datetime.now(TZ).isoformat(timespec="seconds"))
    need(row["revision"]<=999999,"档案版本号超出范围。")
    final=d/("%06d.json" % row["revision"])
    fd,tmp=tempfile.mkstemp(prefix=".saving-",dir=d)
    try:
        with os.fdopen(fd,"w",encoding="utf8") as f:
            json.dump(row,f,indent=2,ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(tmp,final)
        except FileExistsError:
            raise ValueError("有新版本写入，请重新读取后操作。")
    finally:
        Path(tmp).unlink(missing_ok=True)
    return summary(row)

def is_current(row):
    return row["stage"] in ("live","repeat") and row.get("listing",{}).get("checked_on")==today()

def summary(row):
    public={key:row.get(key,"") for key in ("id","name","model","key","variant","channel","stage","revision","updated_at")}
    public.update(stage_label=STAGES[row["stage"]],next_step=NEXT[row["stage"]],current=is_current(row))
    if row.get("binding"):
        public.update(row["binding"])
    return public

def search(root,query="",limit=20):
    if not root.is_dir() or root.is_symlink():return []
    q=norm(query)
    hits=[]
    for d in root.iterdir():
        if not ID.fullmatch(d.name) or d.is_symlink() or not d.is_dir():continue
        try:
            s=summary(read(root,d.name))
            words=[norm(s.get(k,"")) for k in ("id","key","name","model","variant","product_id","sku","stage_label")]
            if not q or q in words or (not q.isdigit() and any(q in word for word in words)):
                hits.append((q in words,s["updated_at"],s))
        except (OSError,ValueError,KeyError,TypeError,AttributeError):
            continue
    return [t[-1] for t in sorted(hits,key=lambda x:x[:2],reverse=True)[:limit]]

def create(root, data):
    fields={"name","model","key","variant","channel","stage","separate"}
    need(isinstance(data,dict) and set(data)<=fields, "新建档案只存品名、型号、规格、渠道、阶段和可选本地商品键。")
    row={k:plain(data.get(k,""),optional=(k!="name")) for k in ("name","model","variant","key")}
    row.update(channel=data.get("channel","消费者"),stage=data.get("stage","plan"))
    need(row["stage"] in ("plan","teaser") and row["channel"] in ("消费者","员工"), "请核对初始阶段和渠道。")
    need(norm(row["name"]), "商品名称为空。")
    for other in search(root,row["name"],10000):
        if all(norm(row[k])==norm(other[k]) for k in ("name","model","variant","channel","key")) and data.get("separate") is not True:
            return dict(other,reused=True)
    row["id"]="pm-"+secrets.token_hex(6)
    return record(root,row)

def evidence(data,channel):
    fields={"checked_on","product_id","sku","channel","source","status","price","stock","code_product_id","code_sha256"}
    need(isinstance(data,dict) and set(data)<=fields,"请仅填写本次同款上架核对字段。")
    need(data.get("checked_on")==today(),"需按北京时间重新核对当日渠道资料。")
    need(data.get("channel")==channel and data.get("status")=="在售","渠道不一致或未证实在售，请使用无价无码预热稿。")
    out={k:plain(data.get(k,""),optional=(k=="sku"),maximum=160) for k in ("product_id","sku","source")}
    need(not any(re.search(r"待确认|未知|未核|待核|缺货|售罄|下架|未上架|建议价|未入库|^无$|^unknown$",v,re.I) for v in out.values()),"本次在售资料不完整。")
    if channel=="消费者":
        need(not re.search(r"员工|内购|内销|内部价",out["source"]),"内购记录不能用于消费者。")
    stock=data.get("stock")
    need(stock is None or (type(stock) is int and stock>0),"已知库存必须是正整数，可售数为零时应暂停推广。")
    out.update(stock=stock,checked_on=today(),status="在售",channel=channel)
    if data.get("price") is not None:
        p=number(data["price"],"确认售价",False)
        need(p==p.quantize(CENT),"确认售价最多两位小数。")
        out["price"]=money(p)
    if "code_product_id" in data or "code_sha256" in data:
        need(data.get("code_product_id")==out["product_id"] and re.fullmatch("[a-f0-9]{64}",data.get("code_sha256","")),"原码归属或文件摘要不匹配。")
        out["code_sha256"]=data["code_sha256"]
    return out

def advance(root,cid,stage,data):
    row=read(root,cid)
    need(stage in STAGES and isinstance(data,dict),"未知阶段或数据格式。")
    if stage in ("live","repeat"):
        if stage=="repeat":need(row["stage"] in ("live","repeat"),"首次上架请先确认在售。")
        checked=evidence(data,row["channel"])
        old=row.get("binding",{})
        for k in ("product_id","sku"):
            need(not old.get(k) or old[k]==checked[k],"商品编号或规格已改变，请单独建档。")
        row["binding"]={k:checked[k] for k in ("product_id","sku")}
        row["listing"]=checked
    else:
        need(not data,"非在售阶段不接收销售数据。")
        row.pop("listing",None)
    row["stage"]=stage
    return record(root,row)

def assess(row,text,prices=None,with_code=False,code_hash="",channel=None):
    """Checks for common contradictions, not authenticity or actual stock."""
    need(not channel or channel==row["channel"],"档案渠道和成稿渠道不一致。")
    s=unicodedata.normalize("NFKC",text)
    need(not re.search(r"采购价|供货价|毛利|进货价|成本价|员工编号|内部报价|登录账号|密码|身份证|密钥|access.token|cookie[=:]",s,re.I),"请移除内部资料。")
    if row["channel"]=="消费者":
        need(not re.search(r"仅供员工|员工专|内购|员工价|内部价|仅限员工",s),"员工内容不可用于消费者稿。")
    need((prices is None or isinstance(prices,list)) and type(with_code) is bool, "价格请使用数组，带码开关请用布尔值。")
    amounts=[number(n,"图中售价",False) for n in (prices or [])]
    compact=re.sub(r"\s+","",s)
    for mention in PRICE.finditer(s):
        amounts.append(number(re.search(r"\d+(?:\.\d+)?",mention.group()).group(),"文案金额",False))
    if with_code or amounts or PROMISE.search(compact) or PRICE.search(compact):
        need(is_current(row),"未核实当日在售状态，先完成无价、无码、无购买承诺的稿件。")
        listing=row["listing"]
        if PRICE.search(compact):need(amounts,"请核实金额和数字格式。")
        if amounts:
            need(listing.get("price") and all(a==Decimal(listing["price"]) for a in amounts),"金额与本次核定规格售价不一致。")
        if re.search("有货|现货|仅剩|库存充足|(?:库存|还剩|可售[量数]?)[约为:]*[0-9]|随拍随发|instock",compact,re.I):
            need(listing.get("stock"),"未取得可售数量。")
        for n in re.findall(r"(?:仅剩|还剩|库存|可售[量数]?)[约为:]*([0-9]+)",compact):
            need(int(n)==listing.get("stock"),"文案余量与核实的可售数量不符。")
        if with_code:
            need(code_hash and code_hash==listing.get("code_sha256"),"使用原码前需核对归属、文件及当日渠道。")
    return {"checked":True,"stage":STAGES[row["stage"]],"notice":"只做一致性检查，未发布，不能代替实物和商品页核实。"}

def file_sha(path):
    need(path.is_file() and not path.is_symlink(),"请提供本机可读的原始文件。")
    h=hashlib.sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda:src.read(262144),b""):
            h.update(chunk)
    return h.hexdigest()

def stdin_json():
    raw=sys.stdin.read(65537)
    need(len(raw)<=65536,"输入请控制在 64 KiB 以内。")
    data=json.loads(raw,parse_float=Decimal)
    need(isinstance(data,dict),"请传入 JSON 对象。")
    return data

def cli(argv=None,default_library=None,guard=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library",type=Path,default=default_library,help="私有商品档案目录")
    sub=parser.add_subparsers(dest="action",required=True)
    for op in ("price","start","show","advance","check","find","hash"):
        p=sub.add_parser(op)
        if op in ("show","advance","check"):p.add_argument("id")
        if op=="advance":p.add_argument("stage",choices=STAGES)
        if op=="find":p.add_argument("query",nargs="?",default="")
        if op=="hash":p.add_argument("file",type=Path)
    args=parser.parse_args(argv)
    if args.action=="price":return price(stdin_json())
    if args.action=="hash":return {"sha256":file_sha(args.file)}
    root=(args.library or Path.home()/".product-marketing-studio"/"records").expanduser().absolute()
    location=root.resolve()
    in_repo=any((p/".git").exists() for p in [location,*location.parents])
    need(not location.is_relative_to(Path(__file__).resolve().parents[1]) and (not in_repo or (default_library and location == Path(default_library).resolve())),"请将档案保存在技能包和公开代码仓库之外。")
    if args.action=="start":
        data=stdin_json()
        if guard:guard(None,data)
        return create(root,data)
    if args.action=="find":return search(root,args.query)
    row=read(root,args.id)
    if args.action=="show":
        return {"record":row,"summary":summary(row),"location":str(folder(root,args.id)),
                "notice":"历史记录不证明今日售价、库存、购买码或在售状态。"}
    if args.action=="check":
        data=stdin_json()
        need(set(data)<={"text","prices","with_code","code_hash","channel"} and isinstance(data.get("text"),str) and data["text"].strip(),"需要正文。")
        return assess(row,**data)
    data=stdin_json() if args.stage in ("live","repeat") else {}
    if guard:guard(row,data)
    return advance(root,args.id,args.stage,data)

if __name__=="__main__":
    try:
        print(json.dumps(cli(),ensure_ascii=False,indent=2))
    except (ValueError,TypeError,KeyError,OSError,ArithmeticError) as exc:
        print("提示 "+str(exc),file=sys.stderr)
        sys.exit(2)
