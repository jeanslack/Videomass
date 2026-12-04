# -*- coding: UTF-8 -*-
"""
Name: ffmpeg_query.py
Purpose: Run FFmpeg capability queries in a worker thread
Compatibility: Python >= 3.11, wxPython4 Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.03.2026
Code checker: flake8, pylint, ruff

This file is part of Videomass.

   Videomass is free software: you can redistribute it and/or modify
   it under the terms of the GNU General Public License as published by
   the Free Software Foundation, either version 3 of the License, or
   (at your option) any later version.

   Videomass is distributed in the hope that it will be useful,
   but WITHOUT ANY WARRANTY; without even the implied warranty of
   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
   GNU General Public License for more details.

   You should have received a copy of the GNU General Public License
   along with Videomass.  If not, see <http://gnu.org>.
"""

import threading

import wx


class FFmpegQueryThread(threading.Thread):
    """
    Worker thread to execute FFmpeg capability query functions
    asynchronously without blocking the main GUI thread.
    """

    def __init__(self, func, callback, *args, **kwargs):
        super().__init__(daemon=True)
        self.func = func
        self.callback = callback
        self.args = args
        self.kwargs = kwargs

    def run(self):
        result = self.func(*self.args, **self.kwargs)
        if self.callback:
            wx.CallAfter(self.callback, result)
