# SPDX-License-Identifier: GPL-2.0-only
"""Synthetic FDT/gzip fixtures only; no CAT calibration or executable code."""
import gzip
from pathlib import Path
import struct
import sys
import tempfile
import unittest
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import prepare_cats22_battery as battery

pack = lambda *values: struct.pack('>' + 'I'*len(values), *values)


def tree():
    base = '/qcom,batterydata/qcom,synthetic-test'
    result = {'/': {'qcom,msm-id': pack(386, 0), 'model': b'Synthetic test\0'},
              '/qcom,batterydata': {}, base: {
                  'qcom,battery-type': b'Q2805\0', 'qcom,fcc-mah': pack(2000),
                  'qcom,batt-id-kohm': pack(100), 'qcom,max-voltage-uv': pack(4350000),
                  'qcom,v-cutoff-uv': pack(3400000)}}
    for name, rows, cols in [('fcc-temp-lut',0,5),('ibat-acc-lut',6,3),
                             ('pc-temp-ocv-lut',31,5),('rbatt-sf-lut',30,5)]:
        props={'qcom,lut-col-legend': bytes(cols*4), 'qcom,lut-data': bytes((rows or 1)*cols*4)}
        if rows:
            props['qcom,lut-row-legend']=bytes(rows*4)
        result[base+'/qcom,'+name]=props
    return result


def fdt(nodes):
    strings = bytearray()
    def aligned(data):
        return data + bytes((-len(data)) % 4)
    def node(path):
        data=pack(1)+aligned((path.rsplit('/',1)[-1] if path!='/' else '').encode()+b'\0')
        for key,value in nodes[path].items():
            offset=len(strings)
            strings.extend(key.encode()+b'\0')
            data+=pack(3,len(value),offset)+aligned(value)
        for child in nodes:
            if child!='/' and (child.rsplit('/',1)[0] or '/') == path:
                data+=node(child)
        return data+pack(2)
    structure=node('/')+pack(9)
    return pack(0xd00dfeed,56+len(structure)+len(strings),56,56+len(structure),40,
                17,16,0,len(strings),len(structure))+bytes(16)+structure+strings


class KernelDtbTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.dtb=fdt(tree())
        self.kernel=gzip.compress(bytes(56)+b'ARMd'+bytes(4),mtime=0)
        (self.root/'base.dtb').write_bytes(self.dtb)

    def sync(self, kernel, dtb=None):
        (self.root/'kernel').write_bytes(kernel)
        if dtb is not None:
            (self.root/'base.dtb').write_bytes(dtb)
        battery.synchronize_kernel(self.root/'kernel',self.root/'base.dtb',self.root/'output')
        return (self.root/'output').read_bytes()

    def test_pure_gzip_gets_calibrated_dtb(self):
        self.assertEqual(self.sync(self.kernel),self.kernel+self.dtb)

    def test_old_profile_replaced_and_repeat_is_identical(self):
        old=tree()
        old['/qcom,batterydata/qcom,synthetic-test']['qcom,fcc-mah']=pack(4200)
        result=self.sync(self.kernel+fdt(old))
        self.assertEqual(result,self.kernel+self.dtb)
        self.assertEqual(self.sync(result),result)

    def test_damaged_gzip_rejected(self):
        with self.assertRaises((ValueError,zlib.error)):
            self.sync(self.kernel[:-3])

    def test_extra_or_truncated_suffix_rejected(self):
        for suffix in [self.dtb[:-1],self.dtb+self.dtb,b'not a DTB']:
            with self.assertRaises(ValueError):
                self.sync(self.kernel+suffix)

    def test_unrelated_tree_change_rejected(self):
        other=tree();other['/']['model']=b'Other board\0'
        with self.assertRaises(ValueError):
            self.sync(self.kernel+fdt(other))

    def test_wrong_capacity_and_board_rejected(self):
        nodes=tree()
        nodes['/qcom,batterydata/qcom,synthetic-test']['qcom,fcc-mah']=pack(4200)
        with self.assertRaises(ValueError):
            self.sync(self.kernel,fdt(nodes))
        nodes=tree();nodes['/']['qcom,msm-id']=pack(999,0)
        with self.assertRaises(ValueError):
            self.sync(self.kernel,fdt(nodes))

    def test_non_arm64_gzip_rejected(self):
        with self.assertRaises(ValueError):
            self.sync(gzip.compress(b'not an ARM64 Image'))

    def test_dtb_cannot_be_overwritten(self):
        (self.root/'kernel').write_bytes(self.kernel)
        with self.assertRaises(ValueError):
            battery.synchronize_kernel(self.root/'kernel',self.root/'base.dtb',self.root/'base.dtb')
        self.assertEqual((self.root/'base.dtb').read_bytes(),self.dtb)


if __name__ == '__main__':
    unittest.main()
