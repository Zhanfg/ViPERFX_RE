#!/usr/bin/env python3
"""Build an experimental single-owner Dolby+ViPER module; no device writes."""
import argparse
import hashlib
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

V4A_SHA = "2f3393663894b58b8f9e6d8895922eb9c2607745541588546ce0354317020a35"
XML = "system/odm/etc/audio_effects_config.xml"
NS = "{http://schemas.android.com/audio/audio_effects_conf/v2_0}"
LABEL = "u:object_r:vendor_file:s0"
LIB = {"name":"v4a_aidl","path":"libv4a_aidl.so"}
EFFECT = {"name":"v4a_standard_aidl","library":"v4a_aidl","uuid":"90380da3-8536-4744-a6a3-5731970e640f","type":"7261676f-6d75-7369-6364-28e2fd3ac39e"}
def need(ok, msg):
    if not ok:
        raise ValueError(msg)
def merge(data):
    need(not re.search(rb"<!\s*(DOCTYPE|ENTITY)",data,re.I),"unsafe XML declaration")
    root=ET.fromstring(data, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))
    need(root.tag==NS+"audio_effects_conf" and root.get("version")=="2.0","not AIDL XML v2")
    for section,tag,attrs in [("libraries","library",LIB),("effects","effect",EFFECT)]:
        parents=root.findall(NS+section)
        need(len(parents)==1,"missing/duplicate "+section)
        matches=[n for n in root.iter() if n.get("name")==attrs["name"] or ("uuid" in attrs and n.get("uuid","").lower()==attrs["uuid"]) or ("path" in attrs and n.get("path")==attrs["path"])]
        if matches:
            need(len(matches)==1 and matches[0] in list(parents[0]) and matches[0].tag==NS+tag and matches[0].attrib==attrs,"ViPER entry conflict")
        else:
            ET.SubElement(parents[0],NS+tag,attrs)
    ds=root.findall(NS+"deviceEffects")
    need(len(ds)<=1,"duplicate deviceEffects")
    parent=ds[0] if ds else ET.SubElement(root,NS+"deviceEffects")
    for typ in ("AUDIO_DEVICE_OUT_REMOTE_SUBMIX","AUDIO_DEVICE_OUT_USB_DEVICE"):
        ports=[n for n in parent.findall(NS+"devicePort") if n.get("type")==typ and n.get("address","")==""]
        need(len(ports)<=1,"duplicate device port")
        port=ports[0] if ports else ET.SubElement(parent,NS+"devicePort",{"type":typ,"address":""})
        if not any(n.get("effect")==EFFECT["name"] for n in port.findall(NS+"apply")):
            ET.SubElement(port,NS+"apply",{"effect":EFFECT["name"]})
    ET.register_namespace("",NS[1:-1])
    ET.indent(root,space="    ")
    return ET.tostring(root,encoding="utf-8",xml_declaration=True)+b"\n"
def update_rows(data, new_size, libs):
    rows=[line.split("\t") for line in data.decode().splitlines()]
    need(all(len(r)==4 for r in rows),"unexpected files.tsv")
    matches=[r for r in rows if r[0]==XML and r[1]=="/odm/etc/audio_effects_config.xml"]
    need(len(matches)==1,"missing/duplicate Dolby XML record")
    matches[0][2]=str(new_size)
    for src,blob in libs.items():
        target=src.removeprefix("system")
        need(not any(r[0]==src or r[1]==target for r in rows),"existing ViPER manifest entry")
        rows.append([src,target,str(len(blob)),LABEL])
    return ("\n".join("\t".join(r) for r in rows)+"\n").encode()
def build(dolby,viper,out):
    need(hashlib.sha256(viper.read_bytes()).hexdigest()==V4A_SHA,"ViPER release checksum mismatch")
    need(out.resolve() not in (dolby.resolve(),viper.resolve()),"output must be separate")
    with ZipFile(dolby) as dz, ZipFile(viper) as vz:
        need(dz.testzip() is None and vz.testzip() is None,"corrupt ZIP")
        names=dz.namelist()
        need(len(names)==len(set(names)),"duplicate ZIP entries")
        prop=dz.read("module.prop").decode()
        need("id=dolby_pjz110_fix\n" in prop and "version=1.1.0\n" in prop,"unsupported Dolby base")
        libs={}
        for abi,arch in [("arm64-v8a","lib64"),("armeabi-v7a","lib")]:
            blob=vz.read("common/files/libv4a_aidl_"+abi+".so")
            need(blob[:4]==b"\x7fELF" and blob[4]==(2 if arch=="lib64" else 1),"invalid ELF")
            src="system/vendor/"+arch+"/soundfx/libv4a_aidl.so"
            need(src not in names,"driver already present")
            libs[src]=blob
        merged=merge(dz.read(XML))
        manifest=update_rows(dz.read("files.tsv"),len(merged),libs)
        labels=dz.read("labels.tsv").rstrip(b"\n")+b"\n"
        for src in libs:
            need(src.encode() not in labels,"existing driver label")
            labels+=(src+"\t0644\t"+LABEL+"\n").encode()
        stock=dz.read("stock.conf")
        stock,n=re.subn(rb"(?m)^EFFECTS_OURS=[0-9a-f]{64}$",b"EFFECTS_OURS="+hashlib.sha256(merged).hexdigest().encode(),stock)
        need(n==1,"unexpected stock.conf")
        policy=dz.read("sepolicy.rule").rstrip(b"\n")+b"\n"
        extra=vz.read("sepolicy.rule").splitlines()
        for line in extra:
            if line.strip() and line not in policy.splitlines():
                policy+=line+b"\n"
        install=dz.read("customize.sh")
        anchor=b'. "$MODPATH/common.sh"\n'
        need(install.count(anchor)==1,"unexpected customize.sh")
        guard=b'''
# The combined module is the only owner of the audio files.
for legacy in /data/adb/modules/ViPER4Android-RE-AIDL /data/adb/modules/ViPER4Android-RE /data/adb/modules_update/ViPER4Android-RE-AIDL /data/adb/modules_update/ViPER4Android-RE; do
    [ ! -d "$legacy" ] || [ -e "$legacy/disable" ] || [ -e "$legacy/remove" ] || abort 'Disable the standalone ViPER module and reboot before installing this combined test build'
done
'''
        install=install.replace(anchor,anchor+guard)
        prop=prop.replace("version=1.1.0\n","version=1.1.0-viper-compat-alpha01\n").replace("versionCode=122\n","versionCode=123\n")
        repl={XML:merged,"files.tsv":manifest,"labels.tsv":labels,"stock.conf":stock,"sepolicy.rule":policy,"customize.sh":install,"module.prop":prop.encode()}
        out.parent.mkdir(parents=True,exist_ok=True)
        with ZipFile(out,"w",ZIP_DEFLATED) as oz:
            for info in dz.infolist():
                oz.writestr(info,repl.get(info.filename,dz.read(info.filename)))
            for src,blob in libs.items():
                oz.writestr(src,blob)
    with ZipFile(out) as z:
        need(z.testzip() is None,"output ZIP corrupt")
        for row in z.read("files.tsv").decode().splitlines():
            src,target,size,label=row.split("\t")
            need(len(z.read(src))==int(size),"size mismatch "+src)
    print("Built experimental combined package:",out)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("dolby",type=Path); p.add_argument("viper",type=Path); p.add_argument("out",type=Path)
    a=p.parse_args(); build(a.dolby,a.viper,a.out)
