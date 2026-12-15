# SPDX-License-Identifier: GPL-2.0-only
"""Exercise real script entrypoints using mocked make/python, never build/pack."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SOURCE=Path(__file__).resolve().parents[1]


class BuildPathTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='cats22-path-test-')
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.src=self.root/'kernel'
        self.src.mkdir()
        for name in ['cats22_build_paths.sh','build_cats22.sh','mkboot_cats22.sh']:
            shutil.copyfile(SOURCE/name,self.src/name)
        self.bin=self.root/'bin';self.bin.mkdir()
        mocks={
            'git': "#!/bin/sh\nprintf '%s\\n' main\n",
            'make': "#!/bin/sh\nprintf '%s\\n' \"$@\" > \"$CAT_TEST_TRACE\"\nexit 77\n",
            'python3': "#!/bin/sh\ncase \"$1\" in\n */unpack_bootimg.py) exit 0 ;;\n */prepare_cats22_battery.py) printf '%s\\n' \"$@\" > \"$CAT_TEST_TRACE\"; exit 77 ;;\n *) exit 98 ;;\nesac\n",
        }
        for name,text in mocks.items():
            p=self.bin/name;p.write_text(text);p.chmod(0o755)
        (self.root/'stock.img').write_bytes(b'synthetic input only')
        self.env={k:v for k,v in os.environ.items() if k not in ['OUT','CAT_S22_KERNEL_VARIANT']}
        self.env.update(PATH=str(self.bin)+':'+os.environ['PATH'],CLANG_DIR=str(self.root/'clang'),
            CAT_S22_STOCK_BOOT=str(self.root/'stock.img'),CAT_TEST_TRACE=str(self.root/'trace'))

    def invoke(self,script,variant=None,output=None):
        env=self.env.copy()
        if variant is not None:
            env['CAT_S22_KERNEL_VARIANT']=variant
        if output is not None:
            env['OUT']=str(output)
        trace=self.root/'trace'
        if trace.exists():
            trace.unlink()
        command=['bash',str(self.src/script)]
        if script=='mkboot_cats22.sh':
            command += [str(self.root/'stock.img'),str(self.root/'packed')]
        result=subprocess.run(command,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        return result,trace.read_text().splitlines() if trace.exists() else []

    def config(self,output,text=None):
        output.mkdir(parents=True,exist_ok=True)
        (output/'.config').write_text(text or '# CONFIG_DEBUG_FS is not set\n# CONFIG_FHANDLE is not set\n')

    def assert_paths(self,variant,output,explicit=False):
        self.config(output)
        result,trace=self.invoke('build_cats22.sh',variant,output if explicit else None)
        self.assertEqual(result.returncode,77,result.stdout)
        selected=next(v[2:] for v in trace if v.startswith('O='))
        self.assertEqual(Path(selected).resolve(),output.resolve())
        result,trace=self.invoke('mkboot_cats22.sh',variant,output if explicit else None)
        self.assertEqual(result.returncode,77,result.stdout)
        selected=trace[trace.index('--base-dtb')+1]
        self.assertEqual(Path(selected).resolve(),(output/'arch/arm64/boot/dts/vendor-legacy/qcom/qm215-cats22-base.dtb').resolve())
        self.assertFalse((self.root/'packed/boot.img').exists())

    def test_user_scripts_select_same_user_output(self):
        self.assert_paths('user',self.root/'out-main-user')

    def test_default_and_userdebug_select_same_output(self):
        for variant in [None,'userdebug']:
            self.assert_paths(variant,self.root/'out-main')

    def test_explicit_output_with_spaces_is_preserved(self):
        self.assert_paths('user',self.root/'custom output',explicit=True)

    def test_unknown_variant_stops_both_entrypoints(self):
        for script in ['build_cats22.sh','mkboot_cats22.sh']:
            result,trace=self.invoke(script,'unknown')
            self.assertEqual(result.returncode,2,result.stdout)
            self.assertEqual(trace,[])

    def test_missing_user_config_stops_before_packaging(self):
        result,trace=self.invoke('mkboot_cats22.sh','user')
        self.assertNotEqual(result.returncode,0)
        self.assertEqual(trace,[])
        self.assertFalse((self.root/'packed').exists())

    def test_unsafe_user_config_stops_before_tools(self):
        for config in ['CONFIG_DEBUG_FS=y\n# CONFIG_FHANDLE is not set\n',
                       '# CONFIG_DEBUG_FS is not set\nCONFIG_FHANDLE=y\n',
                       '# CONFIG_DEBUG_FS is not set\n# CONFIG_FHANDLE is not set\nCONFIG_DEBUG_FS=y\n']:
            self.config(self.root/'out-main-user',config)
            result,trace=self.invoke('mkboot_cats22.sh','user')
            self.assertNotEqual(result.returncode,0)
            self.assertEqual(trace,[])
            self.assertFalse((self.root/'packed').exists())


if __name__=='__main__':
    unittest.main()
