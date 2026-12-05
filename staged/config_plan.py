"""Offline byte-preserving XML candidate generation. No device changes."""
import hashlib
import re
import xml.etree.ElementTree as ET
NS="{http://schemas.android.com/audio/audio_effects_conf/v2_0}"
PIN="ea3a9a77edf3601a02fe5ee1643f27924ed856f565ae95468ce3695a6d02e783"
UUID="90380da3-8536-4744-a6a3-5731970e640f"
INSERTIONS=(
 (b'    </libraries>',b'        <library name="v4a_aidl" path="libv4a_aidl.so" />\n'),
 (b'    </effects>',b'        <effect name="v4a_standard_aidl" library="v4a_aidl" uuid="90380da3-8536-4744-a6a3-5731970e640f" type="7261676f-6d75-7369-6364-28e2fd3ac39e" />\n'),
 (b'</audio_effects_conf>',b'    <deviceEffects>\n        <devicePort type="AUDIO_DEVICE_OUT_REMOTE_SUBMIX" address=""><apply effect="v4a_standard_aidl" /></devicePort>\n        <devicePort type="AUDIO_DEVICE_OUT_USB_DEVICE" address=""><apply effect="v4a_standard_aidl" /></devicePort>\n    </deviceEffects>\n'),
)
def digest(data):
    return hashlib.sha256(data).hexdigest()
def parse(data):
    if re.search(rb'<!\s*(DOCTYPE|ENTITY)',data,re.I):
        raise ValueError("unsupported declaration")
    r=ET.fromstring(data)
    if r.tag!=NS+"audio_effects_conf" or r.get("version")!="2.0":
        raise ValueError("expected AIDL v2.0")
    if any(len(r.findall(NS+s))!=1 for s in ("libraries","effects")):
        raise ValueError("missing or duplicate section")
    return r
def remove_additions(data):
    for anchor,addition in INSERTIONS:
        if data.count(addition+anchor)!=1: raise ValueError("cannot prove inverse")
        data=data.replace(addition+anchor,anchor,1)
    return data
def plan(data,expected_sha=PIN):
    if digest(data)!=expected_sha: raise ValueError("unknown base")
    r=parse(data)
    if r.find(NS+"deviceEffects") is not None: raise ValueError("existing deviceEffects")
    if any(n.get("name") in ("v4a_aidl","v4a_standard_aidl") or n.get("path")=="libv4a_aidl.so" or n.get("uuid","").lower()==UUID for n in r.iter()):
        raise ValueError("ViPER collision")
    if not any(n.get("name")=="dap" and n.get("library")=="dolby_dap_lab" for n in r.iter(NS+"effect")):
        raise ValueError("missing Dolby effect")
    out=data
    for anchor,addition in INSERTIONS:
        if out.count(anchor)!=1: raise ValueError("ambiguous anchor")
        out=out.replace(anchor,addition+anchor,1)
    new=parse(out)
    if remove_additions(out)!=data: raise ValueError("original changed")
    before=[len(r.find(NS+s)) for s in ("libraries","effects")]
    after=[len(new.find(NS+s)) for s in ("libraries","effects")]
    if after!=[x+1 for x in before]: raise ValueError("unexpected count")
    return out,{"base_sha256":digest(data),"candidate_sha256":digest(out),"base_bytes":len(data),"candidate_bytes":len(out),"original_bytes_preserved":True,"before":before,"after":after,"device_ports_added":2}
