# -*- coding: UTF-8 -*-
"""
Name: edit_queue.py
Purpose: edit a selected item queue
Compatibility: Python >= 3.11, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2027 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.31.2026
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
   along with Videomass.  If not, see <http://www.gnu.org/licenses/>.
"""

import wx

from videomass.vdms_utils.widget_utils import set_widget_font


class Edit_Queue_Item(wx.Dialog):
    """
    This dialog is useful to edit command arguments on the fly
    before running the process.
    """

    def __init__(self, parent, kwargs: dict):
        """
        `kwargs` is a queue item dictionary.
        """
        get = wx.GetApp()
        self.appdata = get.appset
        self.kwargs = kwargs
        self.pass_2_cmd = None
        self.pass_2_pre = None

        super().__init__(
            parent,
            wx.ID_ANY,
            title=_("Videomass - Edit the selected item in the queue"),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )

        size_base = wx.BoxSizer(wx.VERTICAL)
        size_base.Add((0, 10))

        # --- One-Pass section ---
        self.pass_1_cmd, self.pass_1_pre = self._add_pass_fields(
            size_base,
            cmd_label=_("One-Pass, Do not start with `ffmpeg -i filename`; do not end with `output-filename`"),
            pre_label=_("Pre-input arguments for One-Pass (optional)"),
            cmd_tip=_("FFmpeg arguments for one-pass encoding"),
            pre_tip=_(
                "Any optional arguments to add before input file on the "
                "one-pass encoding, e.g required names of some hardware "
                "accelerations like -hwaccel to use with CUDA."
            ),
            cmd_val=self.kwargs["args"][0],
            pre_val=self.kwargs["pre-input-1"],
        )

        # --- Two-Pass section (optional) ---
        has_two_pass = bool(self.kwargs["args"][1].strip())
        if has_two_pass:
            self.pass_2_cmd, self.pass_2_pre = self._add_pass_fields(
                size_base,
                cmd_label=_(
                    "Two-Pass (optional), Do not start with `ffmpeg -i filename`; do not end with `output-filename`"
                ),
                pre_label=_("Pre-input arguments for Two-Pass (optional)"),
                cmd_tip=_("FFmpeg arguments for two-pass encoding"),
                pre_tip=_(
                    "Any optional arguments to add before input file on the "
                    "two-pass encoding, e.g required names of some hardware "
                    "accelerations like -hwaccel to use with CUDA."
                ),
                cmd_val=self.kwargs["args"][1],
                pre_val=self.kwargs["pre-input-2"],
            )
            minsize = (800, 550)
        else:
            minsize = (800, 280)

        # --- Standard OS dialog buttons ---
        btn_sizer = self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL)
        size_base.Add(btn_sizer, 0, wx.ALL | wx.EXPAND, 10)

        # --- Layout ---
        self.SetSizerAndFit(size_base)
        self.SetMinSize(minsize)
        self.SetSize(minsize)

        # --- Event Binding ---
        self.Bind(wx.EVT_BUTTON, self.on_ok, id=wx.ID_OK)

    def _add_pass_fields(
        self,
        parent_sizer: wx.BoxSizer,
        cmd_label: str,
        pre_label: str,
        cmd_tip: str,
        pre_tip: str,
        cmd_val: str,
        pre_val: str,
    ) -> tuple[wx.TextCtrl, wx.TextCtrl]:
        """
        Helper to build command and pre-input fields for a single
        encoding pass.
        """
        lbl_cmd = wx.StaticText(self, wx.ID_ANY, cmd_label)
        parent_sizer.Add(lbl_cmd, 0, wx.LEFT | wx.RIGHT | wx.TOP | wx.EXPAND, 8)

        txt_cmd = wx.TextCtrl(self, wx.ID_ANY, value=cmd_val, style=wx.TE_MULTILINE)
        txt_cmd.SetToolTip(cmd_tip)
        parent_sizer.Add(txt_cmd, 1, wx.ALL | wx.EXPAND, 8)

        lbl_pre = wx.StaticText(self, wx.ID_ANY, pre_label)
        parent_sizer.Add(lbl_pre, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)

        txt_pre = wx.TextCtrl(self, wx.ID_ANY, value=pre_val)
        txt_pre.SetToolTip(pre_tip)
        parent_sizer.Add(txt_pre, 0, wx.ALL | wx.EXPAND, 8)

        for ctrl in (txt_cmd, txt_pre):
            set_widget_font(ctrl, monospace=True, size_mono=(12, 10))

        return txt_cmd, txt_pre

    # ---------------------Callbacks (event handler)----------------------#

    def on_ok(self, event):
        """
        Accept and close this dialog.
        Don't use self.Destroy() here.
        """
        self.kwargs["args"][0] = self.pass_1_cmd.GetValue()
        self.kwargs["pre-input-1"] = self.pass_1_pre.GetValue()

        if self.pass_2_cmd is not None and self.pass_2_pre is not None:
            self.kwargs["pre-input-2"] = self.pass_2_pre.GetValue()
            self.kwargs["args"][1] = self.pass_2_cmd.GetValue()

        event.Skip()
