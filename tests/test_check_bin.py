# -*- coding: UTF-8 -*-

# Purpose: Contains test cases for the check_bin object.
# Rev: Oct.04.2020 *PEP8 compatible*

import os.path
import platform
import sys
import unittest


PATH = os.path.realpath(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(PATH)))

try:
    from videomass.vdms_threads.check_bin import ff_conf
except ImportError as error:
    sys.exit(error)


class CheckFFmpegTestCase(unittest.TestCase):
    """Test case for FFmpeg"""

    def setUp(self):
        """Method called to prepare the test fixture"""
        self.ostype = platform.system()
        if self.ostype == "Windows":
            ffmpeg_url = "ffmpeg.exe"
        else:
            ffmpeg_url = "ffmpeg"

        self.data, self.err = ff_conf(ffmpeg_url, platform.system())

    def test_invalid_executable(self):
        """
        Test error handling with an invalid or non-existent ffmpeg executable.

        """
        data, err = ff_conf("non_existent_ffmpeg_binary_xyz", self.ostype)
        self.assertIsNone(data)
        self.assertIsNotNone(err)

    def test_available_executable(self):
        """
        Test with a valid ffmpeg executable installed on the system PATH
        """
        if self.err is not None:
            self.skipTest(f"FFmpeg executable not available: {self.err}")

        self.assertIsNone(self.err)
        self.assertIsInstance(self.data, tuple)
        self.assertEqual(len(self.data), 4)
        info, others, enable, disable = self.data
        self.assertIsInstance(info, list)
        self.assertIsInstance(others, list)
        self.assertIsInstance(enable, list)
        self.assertIsInstance(disable, list)


def main():
    unittest.main()


if __name__ == "__main__":
    main()
