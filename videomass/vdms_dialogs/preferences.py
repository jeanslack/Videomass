# -*- coding: UTF-8 -*-
"""
Name: preferences.py
Purpose: videomass setup dialog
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

import os
import webbrowser
from typing import ClassVar

import wx

from videomass.vdms_io import io_tools
from videomass.vdms_sys.app_const import supLang
from videomass.vdms_sys.settings_manager import ConfigManager
from videomass.vdms_utils.utils import detect_binaries
from videomass.vdms_utils.widget_utils import set_widget_font


class SetUp(wx.Dialog):
    """
    Represents settings and configuration
    storing of the program.
    """

    FFPLAY_LOGLEV: ClassVar[list[str]] = [
        "quiet (Show nothing at all)",
        "fatal (Only show fatal errors)",
        "error (Show all errors)",
        "warning (Show all warnings and errors)",
        "info (Show informative messages during processing)",
    ]
    FFMPEG_LOGLEV: ClassVar[list[str]] = [
        "error (Show all errors)",
        "warning (Show all warnings and errors)",
        "info (Show informative messages during processing)",
        "verbose (Same as `info`, except more verbose)",
        "debug (Show everything, including debugging info)",
    ]

    def __init__(self, parent):
        """
        self.appdata: (dict) default settings already loaded.
        self.confmanager: instance to ConfigManager class
        self.settings: (dict) current user settings from file conf.
        """
        get = wx.GetApp()
        self.appdata = get.appset
        self.confmanager = ConfigManager(self.appdata["fileconfpath"])
        self.settings = self.confmanager.read_options()
        self.retcode = None

        ext = ".exe" if self.appdata["ostype"] == "Windows" else ""
        self.ffmpeg = f"ffmpeg{ext}"
        self.ffprobe = f"ffprobe{ext}"
        self.ffplay = f"ffplay{ext}"

        super().__init__(
            parent,
            wx.ID_ANY,
            title=_("Preferences"),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )

        sizer_base = wx.BoxSizer(wx.VERTICAL)
        notebook = wx.Notebook(self, wx.ID_ANY)
        sizer_base.Add(notebook, 1, wx.ALL | wx.EXPAND, 5)

        # ========================== TAB 1: File Preferences ==========================
        tab_files = wx.Panel(notebook, wx.ID_ANY)
        sizer_files = wx.BoxSizer(wx.VERTICAL)

        labfile = wx.StaticText(tab_files, wx.ID_ANY, _("Where do you prefer to save your transcodes?"))
        sizer_files.Add(labfile, 0, wx.TOP | wx.LEFT | wx.RIGHT | wx.EXPAND, 10)

        row_dest = wx.BoxSizer(wx.HORIZONTAL)
        self.txtctrl_FFpath = wx.TextCtrl(tab_files, wx.ID_ANY, self.appdata["outputdir"], style=wx.TE_READONLY)
        self.btn_fsave = wx.Button(tab_files, wx.ID_ANY, _("Change"))
        row_dest.Add(self.txtctrl_FFpath, 1, wx.RIGHT | wx.ALIGN_CENTER_VERTICAL, 5)
        row_dest.Add(self.btn_fsave, 0, wx.ALIGN_CENTER_VERTICAL)
        sizer_files.Add(row_dest, 0, wx.ALL | wx.EXPAND, 10)

        self.ckbx_same_dest = wx.CheckBox(tab_files, wx.ID_ANY, _("Same destination paths as source files"))
        sizer_files.Add(self.ckbx_same_dest, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        row_suffix = wx.BoxSizer(wx.HORIZONTAL)
        self.lab_suffix = wx.StaticText(tab_files, wx.ID_ANY, _("Assign optional suffix to destination file names:"))
        self.text_suffix = wx.TextCtrl(tab_files, wx.ID_ANY, "", size=(120, -1))
        row_suffix.Add(self.lab_suffix, 0, wx.RIGHT | wx.ALIGN_CENTER_VERTICAL, 8)
        row_suffix.Add(self.text_suffix, 1, wx.ALIGN_CENTER_VERTICAL)
        sizer_files.Add(row_suffix, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 10)

        self.ckbx_always_suffix = wx.CheckBox(
            tab_files, wx.ID_ANY, _("Always apply the optional suffix to all output files")
        )
        sizer_files.Add(self.ckbx_always_suffix, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        sizer_files.Add((0, 15))
        labrem = wx.StaticText(tab_files, wx.ID_ANY, _("File removal preferences"))
        sizer_files.Add(labrem, 0, wx.ALL | wx.EXPAND, 10)

        self.ckbx_trash = wx.CheckBox(tab_files, wx.ID_ANY, _("Trash the source files after successful encoding"))
        sizer_files.Add(self.ckbx_trash, 0, wx.LEFT | wx.RIGHT, 10)

        row_trash = wx.BoxSizer(wx.HORIZONTAL)
        self.txtctrl_trash = wx.TextCtrl(tab_files, wx.ID_ANY, self.appdata["trashdir_loc"], style=wx.TE_READONLY)
        self.btn_trash = wx.Button(tab_files, wx.ID_ANY, _("Change"))
        row_trash.Add(self.txtctrl_trash, 1, wx.RIGHT | wx.ALIGN_CENTER_VERTICAL, 5)
        row_trash.Add(self.btn_trash, 0, wx.ALIGN_CENTER_VERTICAL)
        sizer_files.Add(row_trash, 0, wx.ALL | wx.EXPAND, 10)

        tab_files.SetSizer(sizer_files)
        notebook.AddPage(tab_files, _("File Preferences"))

        # ========================== TAB 2: FFmpeg ==========================
        tab_ffmpeg = wx.Panel(notebook, wx.ID_ANY)
        sizer_ffmpeg = wx.BoxSizer(wx.VERTICAL)

        labFFexec = wx.StaticText(tab_ffmpeg, wx.ID_ANY, _("Location of executables"))
        sizer_ffmpeg.Add(labFFexec, 0, wx.TOP | wx.LEFT | wx.RIGHT | wx.EXPAND, 10)

        msg = _(
            "FFmpeg can be built by enabling/disabling its options and this depends "
            "on your needs. For some use cases it is possible to provide a custom "
            "build of FFmpeg where you can specify it in this preferences tab."
        )
        labffdescr = wx.StaticText(tab_ffmpeg, wx.ID_ANY, msg)
        labffdescr.Wrap(680)
        sizer_ffmpeg.Add(labffdescr, 0, wx.ALL | wx.EXPAND, 10)

        self.ckbx_exeFFmpeg, self.txtctrl_ffmpeg, self.btn_ffmpeg = self._add_exec_selector(
            tab_ffmpeg, sizer_ffmpeg, _("Enable a custom location to run FFmpeg")
        )
        self.ckbx_exeFFprobe, self.txtctrl_ffprobe, self.btn_ffprobe = self._add_exec_selector(
            tab_ffmpeg, sizer_ffmpeg, _("Enable a custom location to run FFprobe")
        )
        self.ckbx_exeFFplay, self.txtctrl_ffplay, self.btn_ffplay = self._add_exec_selector(
            tab_ffmpeg, sizer_ffmpeg, _("Enable a custom location to run FFplay")
        )

        tab_ffmpeg.SetSizer(sizer_ffmpeg)
        notebook.AddPage(tab_ffmpeg, _("FFmpeg"))

        # ========================== TAB 3: Look and Language ==========================
        tab_look = wx.Panel(notebook, wx.ID_ANY)
        sizer_look = wx.BoxSizer(wx.VERTICAL)

        labappe = wx.StaticText(tab_look, wx.ID_ANY, _("Look and Feel (requires application restart)"))
        sizer_look.Add(labappe, 0, wx.ALL | wx.EXPAND, 10)

        row_icon = wx.BoxSizer(wx.HORIZONTAL)
        labTheme = wx.StaticText(tab_look, wx.ID_ANY, _("Icon themes"))
        self.cmbx_icons = wx.ComboBox(
            tab_look,
            wx.ID_ANY,
            choices=[
                "Default",
                "Black and White",
                "Ubuntu Aubergine",
                "Windows dark theme",
            ],
            size=(200, -1),
            style=wx.CB_DROPDOWN | wx.CB_READONLY,
        )
        row_icon.Add(labTheme, 0, wx.RIGHT | wx.ALIGN_CENTER_VERTICAL, 8)
        row_icon.Add(self.cmbx_icons, 0, wx.ALIGN_CENTER_VERTICAL)
        sizer_look.Add(row_icon, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        tbchoice = [
            _("At the top of window (default)"),
            _("At the bottom of window"),
            _("At the right of window"),
            _("At the left of window"),
        ]
        self.rdbTBpref = wx.RadioBox(
            tab_look,
            wx.ID_ANY,
            _("Place the toolbar"),
            choices=tbchoice,
            majorDimension=1,
            style=wx.RA_SPECIFY_COLS,
        )
        sizer_look.Add(self.rdbTBpref, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 10)

        row_tbsize = wx.BoxSizer(wx.HORIZONTAL)
        lab1_appearance = wx.StaticText(tab_look, wx.ID_ANY, _("Toolbar's icons size:"))
        self.cmbx_iconsSize = wx.ComboBox(
            tab_look,
            wx.ID_ANY,
            choices=["16", "24", "32", "64"],
            size=(120, -1),
            style=wx.CB_DROPDOWN | wx.CB_READONLY,
        )
        row_tbsize.Add(lab1_appearance, 0, wx.RIGHT | wx.ALIGN_CENTER_VERTICAL, 8)
        row_tbsize.Add(self.cmbx_iconsSize, 0, wx.ALIGN_CENTER_VERTICAL)
        sizer_look.Add(row_tbsize, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        sizer_look.Add((0, 10))
        lablang = wx.StaticText(tab_look, wx.ID_ANY, _("Application Language (requires application restart)"))
        sizer_look.Add(lablang, 0, wx.ALL | wx.EXPAND, 10)

        langs = [lang[1] for lang in supLang.values()]
        self.cmbx_lang = wx.ComboBox(
            tab_look,
            wx.ID_ANY,
            choices=langs,
            style=wx.CB_DROPDOWN | wx.CB_READONLY,
        )
        sizer_look.Add(self.cmbx_lang, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        tab_look.SetSizer(sizer_look)
        notebook.AddPage(tab_look, _("Look and Language"))

        # ========================== TAB 4: Exit and Shutdown ==========================
        tab_exit = wx.Panel(notebook, wx.ID_ANY)
        sizer_exit = wx.BoxSizer(wx.VERTICAL)

        labexitopt = wx.StaticText(tab_exit, wx.ID_ANY, _("Upon exiting the application"))
        sizer_exit.Add(labexitopt, 0, wx.ALL | wx.EXPAND, 10)

        self.ckbx_exitconfirm = wx.CheckBox(tab_exit, wx.ID_ANY, _("Always ask me to confirm"))
        self.ckbx_logclr = wx.CheckBox(tab_exit, wx.ID_ANY, _("Clean the log files"))
        self.ckbx_cacheclr = wx.CheckBox(tab_exit, wx.ID_ANY, _("Remove cached files"))

        for cb in (self.ckbx_exitconfirm, self.ckbx_logclr, self.ckbx_cacheclr):
            sizer_exit.Add(cb, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        sizer_exit.Add((0, 15))
        labendop = wx.StaticText(tab_exit, wx.ID_ANY, _("On operations completion"))
        sizer_exit.Add(labendop, 0, wx.TOP | wx.LEFT | wx.RIGHT | wx.EXPAND, 10)

        msg = _(
            "These settings will remain active until the application is closed. "
            "If necessary, remember to reactivate them."
        )
        labendopdescr = wx.StaticText(tab_exit, wx.ID_ANY, msg)
        labendopdescr.Wrap(680)
        sizer_exit.Add(labendopdescr, 0, wx.ALL | wx.EXPAND, 10)

        self.ckbx_exitapp = wx.CheckBox(tab_exit, wx.ID_ANY, _("Exit the application"))
        self.ckbx_turnoff = wx.CheckBox(tab_exit, wx.ID_ANY, _("Shutdown the system"))
        sizer_exit.Add(self.ckbx_exitapp, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        sizer_exit.Add(self.ckbx_turnoff, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)

        row_sudo = wx.BoxSizer(wx.HORIZONTAL)
        self.labsudo = wx.StaticText(tab_exit, wx.ID_ANY, _("SUDO password:"))
        self.labsudo.Disable()
        self.txtctrl_sudo = wx.TextCtrl(tab_exit, wx.ID_ANY, "", style=wx.TE_PASSWORD, size=(300, -1))
        self.txtctrl_sudo.Disable()
        row_sudo.Add(self.labsudo, 0, wx.RIGHT | wx.ALIGN_CENTER_VERTICAL, 8)
        row_sudo.Add(self.txtctrl_sudo, 0, wx.ALIGN_CENTER_VERTICAL)

        sizer_exit.Add(row_sudo, 0, wx.LEFT | wx.RIGHT | wx.TOP, 10)
        tab_exit.SetSizer(sizer_exit)
        notebook.AddPage(tab_exit, _("Exit and Shutdown"))

        # ========================== TAB 5: Advanced ==========================
        tab_adv = wx.Panel(notebook, wx.ID_ANY)
        sizer_adv = wx.BoxSizer(wx.VERTICAL)
        labenctitle = wx.StaticText(tab_adv, wx.ID_ANY, _("Specify the character encoding format"))
        sizer_adv.Add(labenctitle, 0, wx.TOP | wx.LEFT | wx.RIGHT | wx.EXPAND, 10)

        msg = _(
            "Although UTF-8 is the default and most widely used standard "
            "encoding format, it is not the only encoding format "
            "available. Some file metadata may still contain non-UTF-8 "
            "character encodings resulting in the error \"'utf-8' codec "
            "can't decode bytes...\". If you know the encoding format "
            "the file was written in, you can try specifying it here, "
            "e.g. ISO 8859-1, ISO 8859-16, etc."
        )
        labencgen = wx.StaticText(tab_adv, wx.ID_ANY, msg)
        labencgen.Wrap(680)
        sizer_adv.Add(labencgen, 0, wx.ALL | wx.EXPAND, 10)

        row_enc = wx.BoxSizer(wx.HORIZONTAL)
        labenc = wx.StaticText(tab_adv, wx.ID_ANY, _("Character encoding:"))
        self.txtctrl_charenc = wx.TextCtrl(
            tab_adv,
            wx.ID_ANY,
            self.appdata["encoding"].strip(),
            size=(150, -1),
        )
        row_enc.Add(labenc, 0, wx.RIGHT | wx.ALIGN_CENTER_VERTICAL, 8)
        row_enc.Add(self.txtctrl_charenc, 0, wx.ALIGN_CENTER_VERTICAL)
        sizer_adv.Add(row_enc, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        sizer_adv.Add((0, 10))
        labdirtitle = wx.StaticText(tab_adv, wx.ID_ANY, _("Default application directories"))
        sizer_adv.Add(labdirtitle, 0, wx.ALL | wx.EXPAND, 10)

        grid_dirs = wx.FlexGridSizer(3, 3, 8, 8)
        grid_dirs.AddGrowableCol(1, 1)
        self.txtctrl_conf, self.btn_conf = self._add_dir_row(
            tab_adv,
            grid_dirs,
            _("Configuration directory"),
            self.appdata["confdir"],
            "config dir",
        )
        self.txtctrl_cache, self.btn_cache = self._add_dir_row(
            tab_adv,
            grid_dirs,
            _("Cache directory"),
            self.appdata["cachedir"],
            "cache dir",
        )
        self.txtctrl_log, self.btn_log = self._add_dir_row(
            tab_adv,
            grid_dirs,
            _("Log directory"),
            self.appdata["logdir"],
            "log dir",
        )
        sizer_adv.Add(grid_dirs, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 10)
        tab_adv.SetSizer(sizer_adv)
        notebook.AddPage(tab_adv, _("Advanced"))

        # ========================== TAB 6: FFmpeg logging levels ==========================
        tab_log = wx.Panel(notebook, wx.ID_ANY)
        sizer_log = wx.BoxSizer(wx.VERTICAL)
        msglog = _(
            "The following settings affect output messages and the log messages "
            "during transcoding processes. Be careful, by changing these settings "
            "some functions of the application may not work correctly, change only "
            "if you know what you are doing."
        )
        labLog = wx.StaticText(tab_log, wx.ID_ANY, msglog)
        labLog.Wrap(680)
        sizer_log.Add(labLog, 0, wx.ALL | wx.EXPAND, 10)

        self.rdbFFmpeg = wx.RadioBox(
            tab_log,
            wx.ID_ANY,
            _("Set logging level flags used by FFmpeg"),
            choices=SetUp.FFMPEG_LOGLEV,
            majorDimension=1,
            style=wx.RA_SPECIFY_COLS,
        )
        sizer_log.Add(self.rdbFFmpeg, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 10)

        self.rdbFFplay = wx.RadioBox(
            tab_log,
            wx.ID_ANY,
            _("Set logging level flags used by FFplay"),
            choices=SetUp.FFPLAY_LOGLEV,
            majorDimension=1,
            style=wx.RA_SPECIFY_COLS,
        )
        sizer_log.Add(self.rdbFFplay, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 10)
        tab_log.SetSizer(sizer_log)
        notebook.AddPage(tab_log, _("FFmpeg logging levels"))

        # ========================== Bottom Action Buttons ==========================
        btn_sizer = wx.BoxSizer(wx.HORIZONTAL)
        btn_help = wx.Button(self, wx.ID_HELP)
        btn_cancel = wx.Button(self, wx.ID_CANCEL)
        btn_ok = wx.Button(self, wx.ID_OK)
        btn_sizer.Add(btn_help, 0, wx.ALIGN_CENTER_VERTICAL)
        btn_sizer.AddStretchSpacer(1)
        btn_sizer.Add(btn_cancel, 0, wx.RIGHT | wx.ALIGN_CENTER_VERTICAL, 5)
        btn_sizer.Add(btn_ok, 0, wx.ALIGN_CENTER_VERTICAL)
        sizer_base.Add(btn_sizer, 0, wx.ALL | wx.EXPAND, 10)

        # ========================== Fonts & ToolTips ==========================
        section_titles = (
            lablang,
            labdirtitle,
            labexitopt,
            labendop,
            labfile,
            labFFexec,
            labappe,
            labrem,
            labenctitle,
        )
        for title_ctrl in section_titles:
            set_widget_font(title_ctrl, bold=True, size_prop=(14, 12))

        descriptions = (labendopdescr, labffdescr, labLog, labencgen)
        for desc_ctrl in descriptions:
            set_widget_font(desc_ctrl, size_prop=(10, 8))

        self.text_suffix.SetToolTip(
            _(
                "Supported dynamic tokens:\n"
                "  {datetime} - YYYYMMDD_HHMMSS\n"
                "  {date} - YYYY-MM-DD\n"
                "  {time} - HHMMSS\n"
                "  {uuid} - 8-char unique ID\n"
                "  {username} - current system user"
            )
        )
        self.txtctrl_sudo.SetToolTip(
            _("Type sudo password here, only for Unix-like operating systems, not for MS Windows")
        )

        # ========================== Layout & Sizing ==========================
        self.SetSizerAndFit(sizer_base)
        self.SetMinSize((750, 560))
        self.SetSize((750, 560))

        # ----------------------Binding (EVT)----------------------#
        self.Bind(wx.EVT_COMBOBOX, self.on_set_lang, self.cmbx_lang)
        self.Bind(wx.EVT_BUTTON, self.opendir, self.btn_conf)
        self.Bind(wx.EVT_BUTTON, self.opendir, self.btn_log)
        self.Bind(wx.EVT_BUTTON, self.opendir, self.btn_cache)
        self.Bind(wx.EVT_RADIOBOX, self.logging_ffplay, self.rdbFFplay)
        self.Bind(wx.EVT_RADIOBOX, self.logging_ffmpeg, self.rdbFFmpeg)
        self.Bind(wx.EVT_BUTTON, self.on_outputdir, self.btn_fsave)
        self.Bind(wx.EVT_CHECKBOX, self.same_dir_dest, self.ckbx_same_dest)
        self.Bind(wx.EVT_TEXT, self.on_set_suffix, self.text_suffix)
        self.Bind(wx.EVT_CHECKBOX, self.on_always_suffix, self.ckbx_always_suffix)
        self.Bind(wx.EVT_CHECKBOX, self.on_file_to_trash, self.ckbx_trash)
        self.Bind(wx.EVT_BUTTON, self.on_browse_trash, self.btn_trash)
        self.Bind(wx.EVT_CHECKBOX, self.exeFFmpeg, self.ckbx_exeFFmpeg)
        self.Bind(wx.EVT_BUTTON, self.open_path_ffmpeg, self.btn_ffmpeg)
        self.Bind(wx.EVT_CHECKBOX, self.exeFFprobe, self.ckbx_exeFFprobe)
        self.Bind(wx.EVT_BUTTON, self.open_path_ffprobe, self.btn_ffprobe)
        self.Bind(wx.EVT_CHECKBOX, self.exeFFplay, self.ckbx_exeFFplay)
        self.Bind(wx.EVT_BUTTON, self.open_path_ffplay, self.btn_ffplay)
        self.Bind(wx.EVT_COMBOBOX, self.on_Iconthemes, self.cmbx_icons)
        self.Bind(wx.EVT_RADIOBOX, self.on_toolbarPos, self.rdbTBpref)
        self.Bind(wx.EVT_COMBOBOX, self.on_toolbarSize, self.cmbx_iconsSize)
        self.Bind(wx.EVT_CHECKBOX, self.on_exit_after, self.ckbx_exitapp)
        self.Bind(wx.EVT_CHECKBOX, self.on_shutdown_after, self.ckbx_turnoff)
        self.Bind(wx.EVT_CHECKBOX, self.exit_warn, self.ckbx_exitconfirm)
        self.Bind(wx.EVT_CHECKBOX, self.clear_Cache, self.ckbx_cacheclr)
        self.Bind(wx.EVT_CHECKBOX, self.clear_logs, self.ckbx_logclr)
        self.Bind(wx.EVT_TEXT, self.on_char_encoding, self.txtctrl_charenc)
        self.Bind(wx.EVT_BUTTON, self.on_help, btn_help)
        self.Bind(wx.EVT_BUTTON, self.on_cancel, btn_cancel)
        self.Bind(wx.EVT_BUTTON, self.on_ok, btn_ok)

        self.general_current_settings()
        self.ffmpeg_current_settings()

    # ----------------------UI Builder Helpers----------------------#

    def _add_exec_selector(self, parent, parent_sizer, label: str):
        """Helper to create checkbox + TextCtrl + Change button on FFmpeg tab."""
        chk = wx.CheckBox(parent, wx.ID_ANY, label)
        txt = wx.TextCtrl(parent, wx.ID_ANY, "", style=wx.TE_READONLY)
        btn = wx.Button(parent, wx.ID_ANY, _("Change"))

        parent_sizer.Add(chk, 0, wx.TOP | wx.LEFT | wx.RIGHT, 10)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(txt, 1, wx.RIGHT | wx.ALIGN_CENTER_VERTICAL, 5)
        row.Add(btn, 0, wx.ALIGN_CENTER_VERTICAL)
        parent_sizer.Add(row, 0, wx.ALL | wx.EXPAND, 10)
        return chk, txt, btn

    def _add_dir_row(self, parent, grid_sizer, label: str, path_val: str, btn_name: str):
        """Helper to add a directory row on Advanced tab."""
        lbl = wx.StaticText(parent, wx.ID_ANY, label)
        txt = wx.TextCtrl(parent, wx.ID_ANY, path_val, style=wx.TE_READONLY)
        btn = wx.Button(parent, wx.ID_ANY, "...", size=(35, -1), name=btn_name)

        grid_sizer.Add(lbl, 0, wx.ALIGN_CENTER_VERTICAL)
        grid_sizer.Add(txt, 1, wx.EXPAND | wx.ALIGN_CENTER_VERTICAL)
        grid_sizer.Add(btn, 0, wx.ALIGN_CENTER_VERTICAL)
        return txt, btn

    # ----------------------Settings Initialization----------------------#

    def general_current_settings(self):
        """
        Performs the current settings for preferences dialog.
        """
        locale_key = self.appdata["locale_name"]
        lang = supLang[locale_key][1] if locale_key in supLang else supLang["en_US"][1]
        self.cmbx_lang.SetValue(lang)

        self.cmbx_icons.SetValue(self.appdata["icon_color_theme"])
        self.cmbx_iconsSize.SetValue(str(self.appdata["toolbarsize"]))
        self.rdbTBpref.SetSelection(self.appdata["toolbarpos"])
        self.ckbx_cacheclr.SetValue(self.appdata["clearcache"])
        self.ckbx_exitconfirm.SetValue(self.appdata["warnexiting"])
        self.ckbx_logclr.SetValue(self.appdata["clearlogfiles"])
        self.ckbx_trash.SetValue(self.settings["move_file_to_trash"])

        self.ckbx_exitapp.SetValue(self.appdata["auto_exit"])
        self.ckbx_turnoff.SetValue(self.appdata["shutdown"])
        self.txtctrl_sudo.SetValue(self.appdata.get("sudo_password", ""))
        if self.ckbx_turnoff.GetValue() and self.appdata["ostype"] != "Windows":
            self.labsudo.Enable()
            self.txtctrl_sudo.Enable()

        if not self.settings["move_file_to_trash"]:
            self.txtctrl_trash.Disable()
            self.btn_trash.Disable()

        if self.appdata["outputdir_asinput"]:
            self.ckbx_same_dest.SetValue(True)
            self.btn_fsave.Disable()
            self.txtctrl_FFpath.Disable()
        else:
            self.ckbx_same_dest.SetValue(False)

        self.ckbx_always_suffix.SetValue(self.appdata["always_apply_suffix"])
        if self.appdata["filesuffix"]:
            self.text_suffix.ChangeValue(self.appdata["filesuffix"])
        else:
            self.ckbx_always_suffix.SetValue(False)
            self.ckbx_always_suffix.Disable()

    def ffmpeg_current_settings(self):
        """
        Performs the current settings for the FFmpeg tab in
        the preferences dialog.
        """
        ffplay_lvl = self.appdata["ffplay_loglevel"].split()[1]
        for idx in range(self.rdbFFplay.GetCount()):
            if ffplay_lvl in self.rdbFFplay.GetString(idx).split()[0]:
                self.rdbFFplay.SetSelection(idx)
                break

        ffmpeg_lvl = self.appdata["ffmpeg_loglev"].split()[1]
        for idx in range(self.rdbFFmpeg.GetCount()):
            if ffmpeg_lvl in self.rdbFFmpeg.GetString(idx).split()[0]:
                self.rdbFFmpeg.SetSelection(idx)
                break

        exec_configs = (
            ("ffmpeg_islocal", "ffmpeg_cmd", self.ckbx_exeFFmpeg, self.txtctrl_ffmpeg, self.btn_ffmpeg),
            ("ffprobe_islocal", "ffprobe_cmd", self.ckbx_exeFFprobe, self.txtctrl_ffprobe, self.btn_ffprobe),
            ("ffplay_islocal", "ffplay_cmd", self.ckbx_exeFFplay, self.txtctrl_ffplay, self.btn_ffplay),
        )
        for islocal_key, cmd_key, chk, txt, btn in exec_configs:
            is_local = bool(self.appdata[islocal_key])
            chk.SetValue(is_local)
            txt.SetValue(self.appdata[cmd_key])
            txt.Enable(is_local)
            btn.Enable(is_local)

    # ----------------------Event Handlers----------------------#

    def opendir(self, event):
        """
        Open the configuration folder with file manager.
        """
        dir_map = {
            "config dir": self.appdata["confdir"],
            "log dir": self.appdata["logdir"],
            "cache dir": self.appdata["cachedir"],
        }
        target_dir = dir_map.get(event.GetEventObject().GetName())
        if target_dir:
            io_tools.openpath(target_dir)

    def on_set_lang(self, event):
        """
        Set up the application language.
        """
        selected = self.cmbx_lang.GetValue()
        lang = next((key for key, val in supLang.items() if val[1] == selected), "Default")
        self.settings["locale_name"] = lang

    def on_outputdir(self, event):
        """
        Set up a custom directory path for exporting files.
        """
        with wx.DirDialog(
            self,
            _("Choose Destination"),
            self.appdata["outputdir"],
            wx.DD_DEFAULT_STYLE,
        ) as dlg:
            if dlg.ShowModal() == wx.ID_OK:
                getpath = self.appdata["getpath"](dlg.GetPath())
                self.txtctrl_FFpath.SetValue(getpath)
                self.settings["outputdir"] = getpath

    def same_dir_dest(self, event):
        """
        Save the output files in the same source folder.
        """
        same_dest = self.ckbx_same_dest.IsChecked()
        self.btn_fsave.Enable(not same_dest)
        self.txtctrl_FFpath.Enable(not same_dest)
        self.settings["outputdir_asinput"] = same_dest

    def on_always_suffix(self, event):
        """
        Set whether the suffix should always be applied.
        """
        self.settings["always_apply_suffix"] = self.ckbx_always_suffix.GetValue()

    def on_set_suffix(self, event):
        """
        Reset warning background color on typing and enable/disable
        the 'always apply suffix' checkbox based on text presence.
        """
        if self.text_suffix.GetBackgroundColour() == wx.Colour("#988313"):
            self.text_suffix.SetBackgroundColour(wx.NullColour)

        has_suffix = bool(self.text_suffix.GetValue().strip())
        self.ckbx_always_suffix.Enable(has_suffix)

        if not has_suffix:
            self.ckbx_always_suffix.SetValue(False)
            self.settings["always_apply_suffix"] = False

    def validate_suffix_tokens(self):
        """
        Validate characters and dynamic tokens in the output suffix,
        then store the result in self.settings["filesuffix"].
        Return True if validation is OK, False otherwise.
        """
        suffix = "".join(self.text_suffix.GetValue().split())
        if not suffix:
            self.text_suffix.ChangeValue("")
            self.settings["filesuffix"] = ""
            return True

        allowed_tokens = {
            "{datetime}",
            "{date}",
            "{time}",
            "{uuid}",
            "{username}",
        }
        temp_suffix = suffix
        for token in allowed_tokens:
            temp_suffix = temp_suffix.replace(token, "")

        if not all(c.isalnum() or c in ("_", "-") for c in temp_suffix):
            self.text_suffix.SetBackgroundColour("#988313")
            self.text_suffix.SetFocus()
            caption = _("Incorrect assignment suffix")
            msg = _(
                "Enter only alphanumeric characters, hyphens ('-'), "
                "underscores ('_'), or valid tokens: "
                "{datetime}, {date}, {time}, {uuid}, {username}.\n\n"
                "For example: '_codec_H264-{datetime}-{uuid}_'\n\n"
                "Note that any spaces and tabs will silently ignored."
            )
            wx.MessageBox(msg, f"Videomass - {caption}", wx.ICON_WARNING)
            return False

        self.text_suffix.ChangeValue(suffix)
        self.text_suffix.SetBackgroundColour(wx.NullColour)
        self.settings["filesuffix"] = suffix
        return True

    def on_file_to_trash(self, event):
        """
        Enable/disable "Move file to trash" after successful encoding.
        """
        to_trash = self.ckbx_trash.IsChecked()
        self.settings["move_file_to_trash"] = to_trash
        self.settings["trashdir_loc"] = self.appdata["trashdir_default"]
        self.txtctrl_trash.Enable(to_trash)
        self.btn_trash.Enable(to_trash)

        if to_trash:
            os.makedirs(self.appdata["trashdir_default"], mode=0o777, exist_ok=True)
        else:
            self.txtctrl_trash.SetValue(self.appdata["trashdir_default"])

    def on_browse_trash(self, event):
        """
        Browse to set a trash folder.
        """
        with wx.DirDialog(
            self,
            _("Choose Destination"),
            self.appdata["trashdir_loc"],
            wx.DD_DEFAULT_STYLE,
        ) as dlg:
            if dlg.ShowModal() == wx.ID_OK:
                newtrash = self.appdata["getpath"](dlg.GetPath())
                self.txtctrl_trash.SetValue(newtrash)
                self.settings["trashdir_loc"] = newtrash
                os.makedirs(newtrash, mode=0o777, exist_ok=True)

    def logging_ffplay(self, event):
        """
        Specifies loglevel type for ffplay.
        """
        strn = self.rdbFFplay.GetStringSelection().split()[0]
        self.settings["ffplay_loglevel"] = f"-loglevel {strn}"

    def logging_ffmpeg(self, event):
        """
        Specifies loglevel type for ffmpeg.
        """
        strn = self.rdbFFmpeg.GetStringSelection().split()[0]
        self.settings["ffmpeg_loglev"] = f"-loglevel {strn}"

    # ----------------------FFmpeg Binaries Handlers----------------------#

    def _toggle_custom_exec(self, chk, btn, txt, binary_name: str, islocal_key: str, cmd_key: str):
        """Shared logic to enable/disable custom FFmpeg/FFprobe/FFplay binary."""
        is_checked = chk.IsChecked()
        btn.Enable(is_checked)
        txt.Enable(is_checked)
        self.settings[islocal_key] = is_checked

        if not is_checked:
            status = detect_binaries(binary_name, self.appdata["FFMPEG_DIR"])
            if status[0] == "not installed":
                txt.SetValue("Not found")
                self.settings[cmd_key] = ""
            else:
                getpath = self.appdata["getpath"](status[1])
                txt.SetValue(getpath)
                self.settings[cmd_key] = getpath

    def _browse_exec_path(self, txt, binary_name: str, cmd_key: str):
        """Shared file dialog to pick a custom FFmpeg/FFprobe/FFplay binary."""
        wildcard = f"{binary_name} binary (*{binary_name})|*{binary_name}|All files (*.*)|*.*"
        with wx.FileDialog(
            self,
            _("{} location").format(binary_name),
            "",
            "",
            wildcard,
            wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as fdlg:
            if fdlg.ShowModal() == wx.ID_OK and os.path.basename(fdlg.GetPath()) == binary_name:
                getpath = self.appdata["getpath"](fdlg.GetPath())
                txt.SetValue(getpath)
                self.settings[cmd_key] = getpath

    def exeFFmpeg(self, event):
        """Enable or disable ffmpeg local binary."""
        self._toggle_custom_exec(
            self.ckbx_exeFFmpeg,
            self.btn_ffmpeg,
            self.txtctrl_ffmpeg,
            self.ffmpeg,
            "ffmpeg_islocal",
            "ffmpeg_cmd",
        )

    def open_path_ffmpeg(self, event):
        """Indicates a new ffmpeg path-name."""
        self._browse_exec_path(self.txtctrl_ffmpeg, self.ffmpeg, "ffmpeg_cmd")

    def exeFFprobe(self, event):
        """Enable or disable ffprobe local binary."""
        self._toggle_custom_exec(
            self.ckbx_exeFFprobe,
            self.btn_ffprobe,
            self.txtctrl_ffprobe,
            self.ffprobe,
            "ffprobe_islocal",
            "ffprobe_cmd",
        )

    def open_path_ffprobe(self, event):
        """Indicates a new ffprobe path-name."""
        self._browse_exec_path(self.txtctrl_ffprobe, self.ffprobe, "ffprobe_cmd")

    def exeFFplay(self, event):
        """Enable or disable ffplay local binary."""
        self._toggle_custom_exec(
            self.ckbx_exeFFplay,
            self.btn_ffplay,
            self.txtctrl_ffplay,
            self.ffplay,
            "ffplay_islocal",
            "ffplay_cmd",
        )

    def open_path_ffplay(self, event):
        """Indicates a new ffplay path-name."""
        self._browse_exec_path(self.txtctrl_ffplay, self.ffplay, "ffplay_cmd")

    # ----------------------Appearance & Exit Handlers----------------------#

    def on_Iconthemes(self, event):
        """
        Set themes of icons.
        """
        self.settings["icon_color_theme"] = self.cmbx_icons.GetStringSelection()

    def on_toolbarSize(self, event):
        """
        Set the size of the toolbar buttons and the size of its icons.
        """
        self.settings["toolbarsize"] = int(self.cmbx_iconsSize.GetStringSelection())

    def on_toolbarPos(self, event):
        """
        Set toolbar position on main frame.
        """
        self.settings["toolbarpos"] = self.rdbTBpref.GetSelection()

    def on_exit_after(self, event):
        """
        Exit the app at the end of the operations.
        """
        if self.ckbx_exitapp.GetValue() and self.ckbx_turnoff.IsChecked():
            self.ckbx_turnoff.SetValue(False)
            self.on_shutdown_after(None)

    def on_shutdown_after(self, event):
        """
        At the end of the processes operations.
        """
        if self.ckbx_turnoff.GetValue():
            if self.ckbx_exitapp.IsChecked():
                self.ckbx_exitapp.SetValue(False)
            if self.appdata["ostype"] != "Windows":
                self.txtctrl_sudo.Enable()
                self.labsudo.Enable()
        else:
            self.txtctrl_sudo.SetValue("")
            self.txtctrl_sudo.Disable()
            self.labsudo.Disable()

    def exit_warn(self, event):
        """
        Enable or disable the warning message before exiting the program.
        """
        self.settings["warnexiting"] = self.ckbx_exitconfirm.GetValue()

    def clear_Cache(self, event):
        """
        If checked, set to clear cached data on exit.
        """
        self.settings["clearcache"] = self.ckbx_cacheclr.GetValue()

    def clear_logs(self, event):
        """
        If checked, set to clear all log files on exit.
        """
        self.settings["clearlogfiles"] = self.ckbx_logclr.GetValue()

    def on_char_encoding(self, event):
        """
        TextCtrl event to set character encoding.
        """
        self.settings["encoding"] = self.txtctrl_charenc.GetValue().strip()

    def on_help(self, event):
        """
        Open default web browser via Python Web-browser controller.
        """
        page = "https://jeanslack.github.io/Videomass/User-guide/Startup_and_Setup_en.pdf"
        webbrowser.open(page)

    def on_cancel(self, event):
        """
        Close event.
        """
        event.Skip()

    def on_ok(self, event):
        """
        Writes the new changes to configuration file
        aka `settings.json` and updates `appdata` dict.
        """
        if not self.validate_suffix_tokens():
            return

        if not self.settings["trashdir_loc"].strip():
            self.settings["trashdir_loc"] = self.appdata["trashdir_default"]

        self.retcode = (
            self.settings["locale_name"] == self.appdata["locale_name"],
            self.settings["icon_color_theme"] == self.appdata["icon_color_theme"],
            str(self.settings["toolbarsize"]) == str(self.appdata["toolbarsize"]),
            self.settings["toolbarpos"] == self.appdata["toolbarpos"],
        )
        self.confmanager.write_options(**self.settings)
        self.appdata.update(self.settings)
        # do not store this data in the configuration file
        self.appdata["auto_exit"] = self.ckbx_exitapp.GetValue()
        self.appdata["shutdown"] = self.ckbx_turnoff.GetValue()
        self.appdata["sudo_password"] = self.txtctrl_sudo.GetValue()
        event.Skip()

    def getvalue(self):
        """
        This method returns values via the getvalue() interface
        from the caller.
        """
        return self.retcode
