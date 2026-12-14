#!/usr/bin/env python3
"""Reproducible allow-listed exports. No network requests, no installation."""
import hashlib
import io
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "product-marketing-studio"
SOURCE = ROOT / "skills" / NAME
FILES = ("SKILL.md","references/commands.md","references/playbook.md",
         "scripts/launch.py","assets/poster.html")
LABEL = "商品营销创作中心"
SUMMARY = "选品、试算、预热、上架和后续推广。按商品与渠道分别核对营销内容。"

def content():
    blobs = {}
    for key in FILES:
        file = SOURCE/key
        if file.is_symlink() or not file.resolve().is_relative_to(SOURCE.resolve()) or not file.is_file():
            raise ValueError("Unexpected source " + key)
        data = file.read_bytes()
        if not data or len(data) > 1_900_000:
            raise ValueError("Invalid or oversized source " + key)
        data.decode("utf8")
        blobs[key] = data
    if not blobs["SKILL.md"].startswith(("---\nname: "+NAME+"\n").encode()):
        raise ValueError("Unexpected skill name")
    return blobs

def encode(data):
    return (json.dumps(data,ensure_ascii=False,indent=2)+"\n").encode()

def archive(files):
    target=io.BytesIO()
    with zipfile.ZipFile(target,"w") as z:
        for path,data in sorted(files.items()):
            info=zipfile.ZipInfo(path,(2026,1,1,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,data,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    result=target.getvalue()
    with zipfile.ZipFile(io.BytesIO(result)) as z:
        if z.testzip() or set(z.namelist())!=set(files):
            raise ValueError("Archive verification failed")
    return result

def build(dest):
    dest.mkdir(parents=True,exist_ok=True)
    bodies=content()
    license_body=(ROOT/"LICENSE").read_bytes()
    skill={**bodies,"LICENSE.txt":license_body}
    outputs={
        NAME+".zip":archive({NAME+"/"+k:v for k,v in skill.items()}),
        NAME+"-flat.zip":archive(skill),
        "poster.html":bodies["assets/poster.html"],
    }
    plugin={
        "$schema":"https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
        "name":NAME,"description":SUMMARY,
        "extensions":{"com.doubao":{"displayName":{"zh":LABEL},"displayDescription":{"zh":SUMMARY}}}
    }
    for scope in ("personal","enterprise"):
        fields={"plugin.json":encode(plugin),
                "project.json":encode({"publicationType":scope.upper(),"resourceType":"plugin"})}
        fields.update({"skills/"+NAME+"/"+k:v for k,v in skill.items()})
        outputs[NAME+"-doubao-"+scope+".zip"]=archive(fields)
    instructions=bodies["SKILL.md"].decode().split("---\n",2)[-1].strip()
    instructions=instructions.split("## 按任务取用")[0]
    instructions+="\n## 用法\n本次仅使用当前对话提供的资料和已授权的工具。没有联网、出图或持久化能力时，说明限制，不假装已访问商品后台或保存档案。只交付本次所需内容。不要公开、上传、代发或更改销售状态。\n\n"
    outputs[NAME+"-prompt.txt"]=(instructions+bodies["references/playbook.md"].decode()+"\n\n"+license_body.decode()).encode()
    outputs["SHA256SUMS.txt"]="".join(hashlib.sha256(b).hexdigest()+"  "+n+"\n" for n,b in sorted(outputs.items())).encode()
    for name,data in outputs.items():
        file=dest/name
        if file.is_symlink():raise ValueError("Unexpected link in output")
        file.write_bytes(data)
    return outputs

if __name__=="__main__":
    files=build(ROOT/"dist")
    for name,body in files.items():print(name,len(body))
