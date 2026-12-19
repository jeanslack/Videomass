# -*- coding: UTF-8 -*-
"""
Name: probe_worker.py
Purpose: Simple generic worker thread usable for ffprobe subprocess.
         Actual used for the ListCtrl component in Videomass, also it
         can be used for various generic tasks.
Compatibility: Python >= 3.11
Platform: all platforms
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.13.2026
Code checker: ruff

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
   along with FFcuesplitter.  If not, see <http://www.gnu.org/licenses/>.
"""

import threading
from collections.abc import Callable
from typing import Any

import wx


class GenericTaskWorker(threading.Thread):
    """
    Lightweight background worker that runs a single callable
    (function or method) and delivers (result, error) to the wx
    main thread via wx.CallAfter.
    """

    def __init__(
        self,
        target: Callable[..., Any],
        callback: Callable[[Any, Exception | None], None],
        *args: Any,
        **kwargs: Any,
    ) -> None:
        super().__init__(daemon=True)
        self.target = target
        self.callback = callback
        self.args = args
        self.kwargs = kwargs

    def run(self) -> None:
        result: Any = None
        error: Exception | None = None
        try:
            result = self.target(*self.args, **self.kwargs)
        except Exception as exc:
            error = exc

        wx.CallAfter(self.callback, result, error)
