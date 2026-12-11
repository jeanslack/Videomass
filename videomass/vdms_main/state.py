# -*- coding: UTF-8 -*-
"""
Name: state.py
Purpose: Session and UI state management for Videomass.
Compatibility: Python >= 3.11, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.09.2026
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
   along with Videomass.  If not, see <http://www.gnu.org/licenses/>.
"""

from dataclasses import dataclass, field
from typing import Any

import wx


@dataclass
class AppState:
    """Centralized state for the main application window."""

    # Media files & timeline state (shared references with FileDnD)
    data_files: list[Any] = field(default_factory=list)
    outputnames: list[str] = field(default_factory=list)
    file_src: list[str] = field(default_factory=list)
    duration: list[Any] = field(default_factory=list)
    filedropselected: str | None = None
    time_seq: str = ""

    # Active panel & playback flags
    topicname: str | None = None
    checktimestamp: bool = True
    autoexit: bool = True
    timestampfilter: str = ""

    # File & queue behavior
    movetotrash: bool = False
    emptylist: bool = False
    queuelist: list[Any] | None = None
    removequeue: bool = True

    # Active modeless child windows mapped by identifier
    modeless_windows: dict[str, wx.Window] = field(default_factory=dict)

    @classmethod
    def from_appdata(cls, appdata: dict[str, Any]) -> "AppState":
        """Initialize state defaults from global configuration dictionary."""
        move_trash = appdata.get("move_file_to_trash", False)
        return cls(
            movetotrash=move_trash,
            emptylist=move_trash,
            timestampfilter=appdata.get("ffplaytstamp", ""),
        )
