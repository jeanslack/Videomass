# -*- coding: UTF-8 -*-
"""
Name: tool_bar.py
Purpose:
    Toolbar construction and state helpers for MainFrame.
    Replaces magic numbers (3, 4, 5, 6, 7, 8, 36, 37) with a readable
    IntEnum (ToolID) and encapsulates both the creation and the updating
    of the state/queue counter.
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

from enum import IntEnum

import wx

from videomass.vdms_utils.get_bmpfromsvg import get_bmp


class ToolID(IntEnum):
    """Unique identifiers for MainFrame toolbar tools."""

    BACK = 3
    FORWARD = 4
    HOME = 5
    PROPERTIES = 6
    RUN = 7
    STOP = 8
    ADD_QUEUE = 36
    PROC_QUEUE = 37


def _get_toolbar_style(pos: int) -> int | None:
    """Return wx.ToolBar style flags based on user preference."""
    styles = {
        0: wx.TB_TEXT,
        1: wx.TB_TEXT | wx.TB_BOTTOM,
        2: wx.TB_TEXT | wx.TB_RIGHT,
        3: wx.TB_TEXT | wx.TB_LEFT,
    }
    return styles.get(pos)


class MainToolBar(wx.ToolBar):
    """Main application toolbar."""

    def __init__(self, parent: wx.Frame):
        style = _get_toolbar_style(parent.appdata["toolbarpos"])
        super().__init__(parent, style=style)
        self.parent = parent

        size_val = int(parent.appdata["toolbarsize"])
        bmp_size = (size_val, size_val)
        self.SetToolBitmapSize(bmp_size)
        self.SetFont(wx.Font(9, wx.DEFAULT, wx.NORMAL, wx.NORMAL, 0, ""))

        icons = parent.icons
        tools_spec = [
            (
                ToolID.BACK,
                _("Back"),
                "previous",
                _("Previous panel"),
                parent.on_Back,
            ),
            (
                ToolID.FORWARD,
                _("Next"),
                "next",
                _("Next panel"),
                parent.on_Forward,
            ),
            (
                ToolID.HOME,
                _("Home"),
                "home",
                _("Home panel"),
                parent.startPanel,
            ),
            (
                ToolID.PROPERTIES,
                _("Properties"),
                "fileproperties",
                _("Get informative data about imported media streams"),
                parent.media_streams,
            ),
            (
                ToolID.RUN,
                _("Run"),
                "startconv",
                _("Start batch processing"),
                parent.click_start,
            ),
            (
                ToolID.STOP,
                _("Stop"),
                "stop",
                _("Stops current process"),
                parent.click_stop,
            ),
            (
                ToolID.ADD_QUEUE,
                _("Add to Queue"),
                "add-queue",
                _("Add an item to Queue"),
                parent.on_add_to_queue,
            ),
            (
                ToolID.PROC_QUEUE,
                _("Queue"),
                "proc-queue",
                _("Show queue"),
                parent.on_process_queue,
            ),
        ]

        self.tools = {}
        for tool_id, label, icon_key, tip, handler in tools_spec:
            bmp = get_bmp(icons[icon_key], bmp_size)
            tool = self.AddTool(tool_id, label, bmp, tip, wx.ITEM_NORMAL)
            self.tools[tool_id] = tool
            parent.Bind(wx.EVT_TOOL, handler, tool)

        self.Realize()

    def set_enabled_tools(
        self, enabled: tuple[int, ...], disabled: tuple[int, ...]
    ) -> None:
        """Batch enable/disable toolbar buttons by ToolID."""
        for tid in enabled:
            self.EnableTool(tid, True)
        for tid in disabled:
            self.EnableTool(tid, False)

    def update_queue_counter(self, queuelist: list | None) -> None:
        """Update the Queue button label and enabled state."""
        queue_tool = self.tools[ToolID.PROC_QUEUE]
        if queuelist:
            queue_tool.SetLabel(_("Queue ({0})").format(len(queuelist)))
            self.Realize()
            self.EnableTool(ToolID.PROC_QUEUE, True)
        else:
            queue_tool.SetLabel(_("Queue"))
            self.Realize()
