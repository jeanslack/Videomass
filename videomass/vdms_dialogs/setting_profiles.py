# -*- coding: UTF-8 -*-
"""
Name: setting_profiles.py
Purpose: profiles storing and profiles editing dialog
Compatibility: Python >= 3.11, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2027 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Nov.01.2026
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

import webbrowser

import wx

from videomass.vdms_utils.presets_manager_utils import (
    edit_existing_profile,
    write_new_profile,
)
from videomass.vdms_utils.widget_utils import set_widget_font


class SettingProfile(wx.Dialog):
    """
    Show dialog to store and edit profiles of a selected preset.
    """

    def __init__(self, parent, arg: str, filename: str, array: list, title: str):
        """
        arg: evaluate if this dialog is used for adding a new profile or
             editing an existing profile from three message strings:
        arg = 'newprofile'  from preset manager
        arg = 'edit' from preset manager
        arg = 'addprofile' from video and audio conversions
        """
        get = wx.GetApp()
        self.appdata = get.appset
        self.filename = filename
        self.arg = arg
        self.array = array

        super().__init__(
            parent,
            wx.ID_ANY,
            title=title,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )

        size_base = wx.BoxSizer(wx.VERTICAL)

        # --- Profile Name & Description ---
        labname = wx.StaticText(self, wx.ID_ANY, _("Profile Name"))
        size_base.Add(labname, 0, wx.LEFT | wx.RIGHT | wx.TOP | wx.EXPAND, 8)
        self.txt_name = wx.TextCtrl(self, wx.ID_ANY, "")
        self.txt_name.SetToolTip(_("A short profile name"))
        size_base.Add(self.txt_name, 0, wx.ALL | wx.EXPAND, 8)

        labdescr = wx.StaticText(self, wx.ID_ANY, _("Description"))
        size_base.Add(labdescr, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)
        self.txt_descript = wx.TextCtrl(self, wx.ID_ANY, "", size=(-1, 75), style=wx.TE_MULTILINE)
        self.txt_descript.SetToolTip(_("A long description of the profile"))
        size_base.Add(self.txt_descript, 0, wx.ALL | wx.EXPAND, 8)

        # --- One-Pass & Two-Pass Commands ---
        labpass1 = wx.StaticText(
            self,
            wx.ID_ANY,
            _("One-Pass, Do not start with `ffmpeg -i filename`; do not end with `output-filename`"),
        )
        size_base.Add(labpass1, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)
        self.pass_1_cmd = wx.TextCtrl(self, wx.ID_ANY, "", style=wx.TE_MULTILINE)
        self.pass_1_cmd.SetToolTip(_("FFmpeg arguments for one-pass encoding"))
        size_base.Add(self.pass_1_cmd, 1, wx.ALL | wx.EXPAND, 8)

        labpass2 = wx.StaticText(
            self,
            wx.ID_ANY,
            _("Two-Pass (optional), Do not start with `ffmpeg -i filename`; do not end with `output-filename`"),
        )
        size_base.Add(labpass2, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 8)
        self.pass_2_cmd = wx.TextCtrl(self, wx.ID_ANY, "", style=wx.TE_MULTILINE)
        self.pass_2_cmd.SetToolTip(_("FFmpeg arguments for two-pass encoding"))
        size_base.Add(self.pass_2_cmd, 1, wx.ALL | wx.EXPAND, 8)

        # --- Pre-input Arguments Row (One-Pass & Two-Pass side-by-side) ---
        box_pre = wx.BoxSizer(wx.HORIZONTAL)

        box_pre1 = wx.BoxSizer(wx.VERTICAL)
        labpre1 = wx.StaticText(self, wx.ID_ANY, _("Pre-input arguments for One-Pass (optional)"))
        self.pass_1_pre = wx.TextCtrl(self, wx.ID_ANY, "")
        self.pass_1_pre.SetToolTip(
            _(
                "Any optional arguments to add before input file on the "
                "one-pass encoding, e.g required names of some hardware "
                "accelerations like -hwaccel to use with CUDA."
            )
        )
        box_pre1.Add(labpre1, 0, wx.BOTTOM | wx.EXPAND, 4)
        box_pre1.Add(self.pass_1_pre, 0, wx.EXPAND)

        box_pre2 = wx.BoxSizer(wx.VERTICAL)
        labpre2 = wx.StaticText(self, wx.ID_ANY, _("Pre-input arguments for Two-Pass (optional)"))
        self.pass_2_pre = wx.TextCtrl(self, wx.ID_ANY, "")
        self.pass_2_pre.SetToolTip(
            _(
                "Any optional arguments to add before input file on the "
                "two-pass encoding, e.g required names of some hardware "
                "accelerations like -hwaccel to use with CUDA."
            )
        )
        box_pre2.Add(labpre2, 0, wx.BOTTOM | wx.EXPAND, 4)
        box_pre2.Add(self.pass_2_pre, 0, wx.EXPAND)

        box_pre.Add(box_pre1, 1, wx.RIGHT | wx.EXPAND, 8)
        box_pre.Add(box_pre2, 1, wx.LEFT | wx.EXPAND, 8)
        size_base.Add(box_pre, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 8)

        # --- Supported Formats & Output Extension Row ---
        box_bot = wx.BoxSizer(wx.HORIZONTAL)

        box_supp = wx.BoxSizer(wx.VERTICAL)
        labsupp = wx.StaticText(self, wx.ID_ANY, _("Supported Formats list (optional). Do not include the `.`"))
        self.txt_supp = wx.TextCtrl(self, wx.ID_ANY, "")
        self.txt_supp.SetToolTip(_("One or more comma-separated format names compatible with this profile"))
        box_supp.Add(labsupp, 0, wx.BOTTOM | wx.EXPAND, 4)
        box_supp.Add(self.txt_supp, 0, wx.EXPAND)

        box_ext = wx.BoxSizer(wx.VERTICAL)
        labext = wx.StaticText(
            self,
            wx.ID_ANY,
            _("Output Format. Empty to copy format and codec. Do not include the `.`"),
        )
        self.txt_ext = wx.TextCtrl(self, wx.ID_ANY, "", size=(180, -1))
        self.txt_ext.SetToolTip(_("Output format extension. Leave empty to copy codec and format"))
        box_ext.Add(labext, 0, wx.BOTTOM | wx.EXPAND, 4)
        box_ext.Add(self.txt_ext, 0)

        box_bot.Add(box_supp, 1, wx.RIGHT | wx.EXPAND, 8)
        box_bot.Add(box_ext, 1, wx.LEFT | wx.EXPAND, 8)
        size_base.Add(box_bot, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 8)

        # --- Bottom Action Buttons ---
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        btn_help = wx.Button(self, wx.ID_HELP)
        btn_canc = wx.Button(self, wx.ID_CANCEL)
        btn_save = wx.Button(self, wx.ID_OK)

        btn_sizer.Add(btn_help, 0, wx.ALIGN_CENTER_VERTICAL)
        btn_sizer.AddStretchSpacer(1)
        btn_sizer.Add(btn_canc, 0, wx.RIGHT | wx.ALIGN_CENTER_VERTICAL, 5)
        btn_sizer.Add(btn_save, 0, wx.ALIGN_CENTER_VERTICAL)
        size_base.Add(btn_sizer, 0, wx.ALL | wx.EXPAND, 10)

        # --- Monospace Fonts ---
        for ctrl in (self.pass_1_cmd, self.pass_2_cmd, self.pass_1_pre, self.pass_2_pre):
            set_widget_font(ctrl, monospace=True, size_mono=(12, 10))

        # --- Layout & Sizing ---
        self.SetSizerAndFit(size_base)
        self.SetMinSize((850, 620))
        self.SetSize((850, 620))

        # --- Event Binding ---
        self.Bind(wx.EVT_TEXT, self.on_Name, self.txt_name)
        self.Bind(wx.EVT_TEXT, self.on_Descript, self.txt_descript)
        self.Bind(wx.EVT_BUTTON, self.on_close, btn_canc)
        self.Bind(wx.EVT_BUTTON, self.on_help, btn_help)
        self.Bind(wx.EVT_BUTTON, self.on_apply, btn_save)

        # --- Initial Data Population ---
        if arg == "edit":
            self.array[5] = "" if array[5] == "copy" else array[5]
            self.change()
        elif arg == "addprofile":
            self.pass_1_cmd.ChangeValue(self.array[0])
            self.pass_2_cmd.ChangeValue(self.array[1])
            self.txt_ext.ChangeValue(self.array[2])

    def change(self):
        """
        In edit mode only, populate the text boxes with existing profile items.
        """
        fields = (
            self.txt_name,
            self.txt_descript,
            self.pass_1_cmd,
            self.pass_2_cmd,
            self.txt_supp,
            self.txt_ext,
            self.pass_1_pre,
            self.pass_2_pre,
        )
        for widget, value in zip(fields, self.array, strict=True):
            widget.ChangeValue(value)

    # ---------------------Callbacks (event handler)----------------------#

    def _reset_warning_bg(self, widget: wx.TextCtrl):
        """Reset warning background color to system default when typing."""
        if widget.GetBackgroundColour() == wx.Colour("#988313"):
            widget.SetBackgroundColour(wx.NullColour)

    def on_Name(self, event):
        """Set default background."""
        self._reset_warning_bg(self.txt_name)

    def on_Descript(self, event):
        """Set default background."""
        self._reset_warning_bg(self.txt_descript)

    def on_Pass1(self, event):
        """Set default background."""
        self._reset_warning_bg(self.pass_1_cmd)

    def on_help(self, event):
        """
        Open default web browser via Python Web-browser controller.
        """
        page = "https://jeanslack.github.io/Videomass/User-guide/Presets_Manager_en.pdf"
        webbrowser.open(page)

    def on_close(self, event):
        """
        Close this dialog without saving anything.
        """
        event.Skip()

    def on_apply(self, event):
        """
        Validate fields and save or update the profile.
        """
        name = self.txt_name.GetValue()
        descript = self.txt_descript.GetValue()
        pass_1 = self.pass_1_cmd.GetValue()
        pass_2 = self.pass_2_cmd.GetValue()
        file_support = self.txt_supp.GetValue().strip()
        extens = self.txt_ext.GetValue().strip() or "copy"
        preinput1 = self.pass_1_pre.GetValue()
        preinput2 = self.pass_2_pre.GetValue()

        # 1. Check mandatory fields (Name, Description, One-Pass command)
        mandatory = (
            (self.txt_name, name),
            (self.txt_descript, descript),
            (self.pass_1_cmd, pass_1),
        )
        missing = False
        for widget, val in mandatory:
            if not val.strip():
                widget.SetBackgroundColour("#988313")
                missing = True

        if missing:
            wx.MessageBox(
                _("Incomplete profile assignments"),
                "Videomass",
                wx.ICON_INFORMATION,
                self,
            )
            return

        # 2. Validate comma-separated formats list (e.g. "mp4, mkv" ok; "mp4 mkv" invalid)
        if file_support:
            tokens = [item.strip() for item in file_support.split(",")]
            if any(not tok or " " in tok for tok in tokens):
                wx.MessageBox(
                    _("Formats must be comma-separated"),
                    "Videomass",
                    wx.ICON_INFORMATION,
                    self,
                )
                return

        # 3. Store or update profile
        profile_kwargs = {
            "Name": name.strip(),
            "Description": descript,
            "First_pass": pass_1,
            "Second_pass": pass_2,
            "Supported_list": file_support,
            "Output_extension": extens,
            "Preinput_1": preinput1,
            "Preinput_2": preinput2,
        }

        if self.arg in ("newprofile", "addprofile"):
            res = write_new_profile(self.filename, **profile_kwargs)
            success_msg = _("Profile stored successfully!")
        elif self.arg == "edit":
            res = edit_existing_profile(self.filename, self.array[0], **profile_kwargs)
            success_msg = _("Profile change successful!")
        else:
            return

        if res == "invalid JSON file":
            msg = _("ERROR: Keys mismatched for requested data.\nInvalid file: «{0}»").format(self.filename)
            wx.MessageBox(msg, "Videomass", wx.STAY_ON_TOP | wx.ICON_ERROR | wx.OK, self)
            return

        if res == "already exist":
            wx.MessageBox(
                _("Profile already stored with same name"),
                "Videomass",
                wx.ICON_INFORMATION,
                self,
            )
            return

        if res is not None:
            wx.MessageBox(res, "Videomass", wx.ICON_ERROR, self)
            return

        wx.MessageBox(success_msg, "Videomass", wx.ICON_INFORMATION, self)
        event.Skip()
