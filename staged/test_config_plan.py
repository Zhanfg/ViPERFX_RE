import unittest
from config_plan import plan,digest,remove_additions,parse,NS
BASE=b'''<audio_effects_conf xmlns="http://schemas.android.com/audio/audio_effects_conf/v2_0" version="2.0">
    <!-- preserve comment -->
    <libraries>
        <library name="dolby_dap_lab" path="libswdapaidl.so" />
    </libraries>
    <effects>
        <effect name="dap" library="dolby_dap_lab" uuid="9d4921da-8225-4f29-aefa-39537a04bcaa" />
    </effects>
</audio_effects_conf>
'''
class TestConfig(unittest.TestCase):
    def test_inverse(self):
        out,report=plan(BASE,digest(BASE))
        self.assertEqual(remove_additions(out),BASE)
        self.assertTrue(report["original_bytes_preserved"])
    def test_counts(self):
        out,report=plan(BASE,digest(BASE))
        self.assertEqual(report["after"],[2,2])
        self.assertEqual(len(parse(out).find(NS+"deviceEffects")),2)
    def test_hash(self):
        with self.assertRaises(ValueError): plan(BASE)
    def test_collision(self):
        b=BASE.replace(b"libswdapaidl.so",b"libv4a_aidl.so")
        with self.assertRaises(ValueError): plan(b,digest(b))
    def test_missing_dolby(self):
        b=BASE.replace(b'name="dap"',b'name="other"')
        with self.assertRaises(ValueError): plan(b,digest(b))
    def test_existing_ports(self):
        b=BASE.replace(b"</audio_effects_conf>",b"<deviceEffects /></audio_effects_conf>")
        with self.assertRaises(ValueError): plan(b,digest(b))
    def test_ambiguous(self):
        b=BASE.replace(b"</libraries>",b"</libraries><!--    </libraries> -->")
        with self.assertRaises(ValueError): plan(b,digest(b))
    def test_modified(self):
        out,_=plan(BASE,digest(BASE))
        with self.assertRaises(ValueError): remove_additions(out.replace(b"libv4a_aidl.so",b"wrong.so"))
