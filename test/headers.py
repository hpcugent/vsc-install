#
# Copyright 2016-2026 Ghent University
#
# This file is part of vsc-install,
# originally created by the HPC team of Ghent University (http://ugent.be/hpc/en),
# with support of Ghent University (http://ugent.be/hpc),
# the Flemish Supercomputer Centre (VSC) (https://www.vscentrum.be),
# the Flemish Research Foundation (FWO) (http://www.fwo.be/en)
# and the Department of Economy, Science and Innovation (EWI) (http://www.ewi-vlaanderen.be/en).
#
# https://github.com/hpcugent/vsc-install
#
# vsc-install is free software: you can redistribute it and/or modify
# it under the terms of the GNU Library General Public License as
# published by the Free Software Foundation, either version 2 of
# the License, or (at your option) any later version.
#
# vsc-install is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU Library General Public License for more details.
#
# You should have received a copy of the GNU Library General Public License
# along with vsc-install. If not, see <http://www.gnu.org/licenses/>.
#
"""Test headers"""
import glob
import os

from pathlib import Path

import vsc.install.headers
import vsc.install.shared_setup
from vsc.install.headers import get_header, gen_license_header, begin_end_from_header, check_header, check_header_problems
from vsc.install.shared_setup import KNOWN_LICENSES, log, vsc_setup

from vsc.install.testing import TestCase

orig_this_year = vsc.install.headers._this_year
orig_write = vsc.install.headers._write
orig_get_license = vsc_setup.get_license


class TestHeaders(TestCase):
    """Test vsc.install.headers"""

    def setUp(self):
        """Restore some possibly mocked functions"""
        vsc.install.headers._this_year = orig_this_year
        vsc.install.headers._write = orig_write
        vsc.install.shared_setup.get_license = orig_get_license
        self.setup = vsc_setup()
        super().setUp()

    def _get_header(self, filename, name, script, expected):
        """Convenience method to help test get_header"""

        header, shebang = get_header(filename, script=script)

        if shebang is None:
            shebang_len = -1
        else:
            shebang_len = len(shebang)

        self.assertEqual(len(header), expected[name][0],
                         msg=f"header for {name} (filename {filename}, len {len(header)}): {header}\nENDOFMSG")
        self.assertEqual(shebang_len, expected[name][1],
                         msg=f"shebang for {name} (filename {filename}, len {shebang_len}): {shebang}\nENDOFMSG")

    def test_get_header(self):
        """Test get_header function from .get_header files"""

        self.assertTrue(vsc.install.headers.HEADER_REGEXP.pattern.startswith(r'\A'),
                        msg='header regexp patterns starts with start of string: %s' %
                        vsc.install.headers.HEADER_REGEXP.pattern)

        # tuple, number of characters in header and shebang (-1 is None)
        # prefix _script_ to run with script=True
        expected = {
            'f1': (20, -1),  # split with special comment
            '_script_f1': (20, -1),  # because it's not a script
            'f2': (41, -1),  # split with docstring
            '_script_f2': (25, 15),  # fake shebang
            'f3': (0, -1),  # no header
        }

        for filename in glob.glob(os.path.join(self.setup.REPO_TEST_DIR, 'headers', "*.get_header")):
            log.info(f'test_get_header filename {filename}')

            found = False
            name = os.path.basename(filename[:-len('.get_header')])
            if name in expected:
                found = True
                self._get_header(filename, name, False, expected)

            name = f'_script_{name}'
            if name in expected:
                found = True
                self._get_header(filename, name, True, expected)

            self.assertTrue(found, msg='filename %s is expected')

    def test_gen_license_header(self):
        """Test the generation of headers for all supported/known licenses"""

        data = {
            'name': 'projectname',
            'beginyear': 1234,
            'endyear': 5678,
            'url': 'https://github.com/hpcugent/projectname',
        }
        data_brussel = {
            'name': 'projectname',
            'beginyear': 1234,
            'endyear': 5678,
            'url': 'https://github.com/vub-hpc/projectname',
        }
        for lic in KNOWN_LICENSES:
            res_fn = os.path.join(self.setup.REPO_TEST_DIR, 'headers', lic)
            result = Path(res_fn).read_text(encoding='utf8')
            gen_txt = gen_license_header(lic, **data)
            self.assertEqual(gen_txt, result, msg=f'generated header for license {lic} as expected')
            log.info(f'generated license header {lic}')

            gen_txt_bru = gen_license_header(lic, **data_brussel)
            self.assertNotRegex(gen_txt_bru, 'Ghent University',
                                        msg='No reference to Ghent University in header')
            self.assertNotRegex(gen_txt_bru, r'ugent\.be',
                                        msg='No reference to ugent.be University in header')
            self.assertRegex(gen_txt_bru, r'the HPC team of Vrije Universiteit Brussel \(https://hpc.vub.be\)',
                                     msg=f'generted header for Brussel is correct for {lic}')
            self.assertRegex(gen_txt_bru, r'support of Vrije Universiteit Brussel \(https://www.vub.be\)',
                                     msg=f'generted header for Brussel is correct for {lic}')

    def test_begin_end_from_header(self):
        """Test begin_end_from_header method"""

        THIS_YEAR = 2345

        def this_year():
            return THIS_YEAR

        vsc.install.headers._this_year = this_year

        self.assertEqual(list(begin_end_from_header("#\n# Copyright 1234-5678 something\n#\n")),
                         [1234, THIS_YEAR], msg='extracted beginyear from copyright, set thisyear as endyear')

        self.assertEqual(list(begin_end_from_header("#\n# Copyright 1234 something\n#\n")),
                         [1234, THIS_YEAR],
                         msg='extracted beginyear from copyright no endyear, set thisyear as endyear')

        self.assertEqual(list(begin_end_from_header("#\n# no Copyright something\n#\n")),
                         [THIS_YEAR, THIS_YEAR], msg='no beginyear found, set thisyear as begin and endyear')

    def test_check_header(self):
        """Test begin_end_from_header method
        Compares files with .check against ones with .fixed
        """

        THIS_YEAR = 2345

        def this_year():
            return THIS_YEAR

        vsc.install.headers._this_year = this_year

        # fake this repo as lgpv2+
        def lgpl():
            log.info('mocked get_license returns LGPLv2+')
            return 'LGPLv2+', ''
        vsc.install.shared_setup.get_license = lgpl

        # don't actually write, just compare with a .fixed file
        compares = []

        def compare(filename, content):
            log.info(f'mocked write does compare for {filename} ')
            name = filename.replace('.check', '')
            compares.append(name)
            new_filename = filename.replace('.check', '.fixed')
            new_content = Path(new_filename).read_text(encoding='utf8')
            self.assertEqual(content, new_content,
                                 msg=f'new content is as expected for {filename}')

        vsc.install.headers._write = compare

        # filename without .check or .fixed, tuple with script or not and , changed or not
        expected = {
            't1': (False, True),
            't2': (True, True),
            't3': (True, False),
            't4-external': (False, False),  # external license
            't5': (True, True),  # encoding
            't6': (True, True),  # python + header
            't7': (True, True),  # python only
            't8.py': (True, True),  # python script with missing shebang
            't9.sh': (True, True),  # shell script with missing shebang/license header
        }

        for filename in glob.glob(os.path.join(self.setup.REPO_TEST_DIR, 'headers', "*.check*")):
            name = os.path.basename(filename).replace('.check', '')
            self.assertEqual(check_header(filename, script=expected[name][0], write=True),
                             expected[name][1], msg=f'checked headers for filename {filename}')

        not_changed = [k for k, v in expected.items() if not v[1]]
        self.assertEqual(len(compares), len(expected) - len(not_changed),
                         msg='number of mocked writes/compares as expected')
        for ext in not_changed:
            self.assertFalse(ext in compares, msg=f'not changed {ext} not compared')

    def test_check_header_problems(self):
        """Test check_header_problems method
        It must tell what exactly is wrong with a header (#78)
        """

        THIS_YEAR = 2345

        def this_year():
            return THIS_YEAR

        vsc.install.headers._this_year = this_year

        # fake this repo as lgpv2+
        def lgpl():
            log.info('mocked get_license returns LGPLv2+')
            return 'LGPLv2+', ''
        vsc.install.shared_setup.get_license = lgpl

        def problems(name, script=False):
            filename = os.path.join(self.setup.REPO_TEST_DIR, 'headers', name)
            return check_header_problems(filename, script=script)

        # a header that is as it should be has no problems
        # (script: as the file is used, see test_check_header above)
        fixed = {
            't1.fixed': False,
            't2.fixed': True,
            't3.fixed': True,
            't4-external.fixed': False,
            't5.fixed': True,
            't6.fixed': True,
            't7.fixed': True,
            't8.fixed.py': True,
        }

        for name, script in fixed.items():
            self.assertEqual(problems(name, script=script), [], msg=f'no problems with the header of {name}')

        # the shebang of a python script is reported (#78)
        found = problems('t7.check', script=True)
        self.assertEqual(len(found), 1, msg=f'one problem with t7.check: {found}')
        self.assertIn("shebang is '#!/some/python'", found[0], msg=f'problem names the shebang found: {found[0]}')
        self.assertIn("should be '#!/usr/bin/env python'", found[0],
                      msg=f'problem names the shebang expected: {found[0]}')

        # a script without a shebang is reported
        found = problems('t8.check.py', script=True)
        self.assertEqual(len(found), 1, msg=f'one problem with t8.check.py: {found}')
        self.assertIn('no shebang', found[0], msg=f'problem names the missing shebang: {found[0]}')
        self.assertIn("should be '#!/usr/bin/env python'", found[0],
                      msg=f'problem names the shebang expected: {found[0]}')

        # a header that is not the header it should be is reported, with the difference
        found = problems('t1.check')
        self.assertEqual(len(found), 1, msg=f'one problem with t1.check: {found}')
        self.assertIn('header is not the header it should be', found[0],
                      msg=f'problem names the wrong header: {found[0]}')
        self.assertIn('#wrong header', found[0], msg=f'problem shows the difference: {found[0]}')

        # an external compatible license is not controlled by check_header: the shebang is
        # reported, but the header is left as-is
        external = os.path.join(self.tmpdir, 'external.py')
        with open(external, 'w', encoding='utf8') as fh:
            fh.write('#!/usr/bin/python\n### External compatible license\n# something\n"""\nDocstring\n"""\n')

        found = check_header_problems(external, script=True)
        self.assertEqual(len(found), 1, msg=f'one problem with the external license script: {found}')
        self.assertIn("shebang is '#!/usr/bin/python'", found[0],
                      msg=f'problem names the shebang found: {found[0]}')

        # an external compatible license is not written
        written = []

        def mock_write(filename, content):
            written.append(filename)

        vsc.install.headers._write = mock_write
        check_header(external, script=True, write=True)
        self.assertEqual(written, [], msg='external compatible license header is not written')
