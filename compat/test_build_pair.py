import unittest
import xml.etree.ElementTree as ET
from build_pair import merge, update_rows, NS, XML
BASE=b'<audio_effects_conf xmlns="http://schemas.android.com/audio/audio_effects_conf/v2_0" version="2.0"><libraries><library name="dolby" path="libdolby.so"/></libraries><effects><effect name="dap" library="dolby" uuid="123"/></effects></audio_effects_conf>'
class Test(unittest.TestCase):
    def test_merge(self):
        r=ET.fromstring(merge(BASE))
        self.assertEqual(len(r.find(NS+"libraries")),2)
        self.assertEqual(len(r.find(NS+"effects")),2)
        self.assertEqual(len(r.find(NS+"deviceEffects")),2)
        self.assertEqual(r.find(NS+"effects")[0].get("name"),"dap")
    def test_idempotence(self):
        self.assertEqual(merge(BASE),merge(merge(BASE)))
    def test_conflict(self):
        with self.assertRaises(ValueError): merge(BASE.replace(b'name="dolby"',b'name="v4a_aidl"'))
    def test_invalid_schema(self):
        with self.assertRaises(ValueError): merge(BASE.replace(b'version="2.0"',b'version="1.0"'))
    def test_manifest(self):
        base=(XML+"\t/odm/etc/audio_effects_config.xml\t1\tlabel\n").encode()
        r=update_rows(base,123,{"system/vendor/lib64/soundfx/libv4a_aidl.so":b"123"})
        self.assertIn(b"\t123\tlabel",r)
        self.assertIn(b"/vendor/lib64/soundfx/libv4a_aidl.so\t3\t",r)
    def test_missing_manifest(self):
        with self.assertRaises(ValueError): update_rows(b"",123,{})
if __name__=="__main__": unittest.main()
