# -*- coding: UTF-8 -*-

"""
Name: presets_manager.py
Purpose: ffmpeg's presets manager panel
Compatibility: Python >= 3.11, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.11.2026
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

import os
import time

import wx
from pubsub import pub

from videomass.vdms_dialogs import setting_profiles
from videomass.vdms_dialogs.epilogue import Formula
from videomass.vdms_io.checkup import check_files
from videomass.vdms_main import theme
from videomass.vdms_main.state import AppState
from videomass.vdms_utils.get_bmpfromsvg import get_bmp
from videomass.vdms_utils.presets_manager_utils import (
    delete_profiles,
    json_data,
    supported_formats,
    update_oudated_profiles,
    write_new_profile,
)
from videomass.vdms_utils.utils import (
    copy_missing_data,
    copy_on,
    copy_restore,
    copydir_recursively,
    update_timeseq_duration,
)


class PrstPan(wx.Panel):
    """Interface for using and managing presets in the FFmpeg syntax."""

    def __init__(self, parent: wx.Window, state: AppState):
        """
        Each presets is a JSON file (Javascript object notation) which is
        a list object with a variable number of items (called profiles)
        of type <class 'dict'>, each of which collect 5 keys object in
        the following form:

        {'Name': "",
        "Descritpion": "",
        "First_pass": "",
        "Second_pass": "",
        "Supported_list": "",
        "Output_extension": "",
        }
        """
        super().__init__(parent, -1)
        get = wx.GetApp()
        self.appdata = get.appset
        self.state = state
        icons = get.iconset
        self.src_prst = os.path.join(self.appdata["srcdata"], "presets")
        self.user_prst = os.path.join(self.appdata["confdir"], "presets")
        self.array = []  # Parameters of the selected profile
        self.txtcmdedited = True  # show warning if cmdline is edited
        self.check_presets_version = False  # see `update_preset_state`

        bmpnewprf = get_bmp(icons["profile_add"], (16, 16))
        bmpeditprf = get_bmp(icons["profile_edit"], (16, 16))
        bmpdelprf = get_bmp(icons["profile_del"], (16, 16))
        bmpcopyprf = get_bmp(icons["profile_copy"], (16, 16))
        bmpdelprst = get_bmp(icons["delpreset"], (16, 16))
        bmpexpall = get_bmp(icons["exportall"], (16, 16))
        bmpexpsel = get_bmp(icons["exportselected"], (16, 16))
        bmpimpdir = get_bmp(icons["importfolder"], (16, 16))
        bmpimpprst = get_bmp(icons["importpreset"], (16, 16))
        bmpnewprst = get_bmp(icons["newpreset"], (16, 16))
        bmpreload = get_bmp(icons["reload"], (16, 16))
        bmprestall = get_bmp(icons["restoreall"], (16, 16))
        bmprestsel = get_bmp(icons["restoreselected"], (16, 16))

        prst = sorted([os.path.splitext(x)[0] for x in os.listdir(self.user_prst) if os.path.splitext(x)[1] == ".json"])

        sizer_base = wx.BoxSizer(wx.VERTICAL)

        # Presets Box
        boxprst = wx.StaticBox(self, wx.ID_ANY, _("Presets"))
        boxpresets = wx.StaticBoxSizer(boxprst, wx.VERTICAL)
        fgs1 = wx.BoxSizer(wx.HORIZONTAL)

        self.cmbx_prst = wx.ComboBox(
            boxprst,
            wx.ID_ANY,
            choices=prst,
            size=(150, -1),
            style=wx.CB_DROPDOWN | wx.CB_READONLY,
        )
        fgs1.Add(self.cmbx_prst, 0, wx.ALL | wx.CENTRE, 5)
        fgs1.Add(10, 0)

        preset_buttons = [
            ("btn_newpreset", bmpnewprst, _("Create new preset"), self.preset_new),
            ("btn_delpreset", bmpdelprst, _("Remove selected preset"), self.preset_del),
            ("btn_savecopy", bmpexpsel, _("Backup selected preset"), self.preset_export),
            ("btn_saveall", bmpexpall, _("Backup the presets folder"), self.preset_export_all),
            ("btn_restore", bmpimpprst, _("Restore a preset"), self.preset_import),
            ("btn_restoreall", bmpimpdir, _("Restore a presets folder"), self.preset_import_all),
            ("btn_restoredef", bmprestsel, _("Resets the selected preset to default values"), self.preset_default),
            ("btn_restorealldefault", bmprestall, _("Reset all presets to default values"), self.preset_default_all),
            ("btn_refresh", bmpreload, _("Refresh the presets list"), self.presets_refresh),
        ]
        for attr_name, bmp, tip, handler in preset_buttons:
            btn = wx.Button(boxprst, wx.ID_ANY, "", size=(40, -1))
            btn.SetBitmap(bmp, wx.LEFT)
            btn.SetToolTip(tip)
            fgs1.Add(btn, 0, wx.ALL | wx.CENTRE, 5)
            setattr(self, attr_name, btn)
            self.Bind(wx.EVT_BUTTON, handler, btn)

        boxpresets.Add(fgs1, 0, wx.ALL, 5)
        sizer_base.Add(boxpresets, 0, wx.ALL | wx.EXPAND, 5)

        # Profiles Box & ListCtrl
        boxprof_obj = wx.StaticBox(self, wx.ID_ANY, _("Profiles"))
        boxprofiles = wx.StaticBoxSizer(boxprof_obj, wx.VERTICAL)
        self.lctrl = wx.ListCtrl(
            boxprof_obj,
            wx.ID_ANY,
            style=wx.LC_REPORT | wx.SUNKEN_BORDER | wx.LC_SINGLE_SEL,
        )
        grid_profiles = wx.FlexGridSizer(0, 4, 0, 5)

        self.btn_newprofile = wx.Button(boxprof_obj, wx.ID_ANY, _("Write"))
        self.btn_newprofile.SetBitmap(bmpnewprf, wx.LEFT)
        grid_profiles.Add(self.btn_newprofile, 0, wx.ALL, 0)

        self.btn_delprofile = wx.Button(boxprof_obj, wx.ID_ANY, _("Delete"))
        self.btn_delprofile.SetBitmap(bmpdelprf, wx.LEFT)
        self.btn_delprofile.Disable()
        grid_profiles.Add(self.btn_delprofile, 0, wx.ALL, 0)

        self.btn_editprofile = wx.Button(boxprof_obj, wx.ID_ANY, _("Edit"))
        self.btn_editprofile.SetBitmap(bmpeditprf, wx.LEFT)
        self.btn_editprofile.Disable()
        grid_profiles.Add(self.btn_editprofile, 0, wx.ALL, 0)

        self.btn_copyprofile = wx.Button(boxprof_obj, wx.ID_ANY, _("Duplicate"))
        self.btn_copyprofile.SetBitmap(bmpcopyprf, wx.LEFT)
        self.btn_copyprofile.Disable()
        grid_profiles.Add(self.btn_copyprofile, 0, wx.ALL, 0)

        boxprofiles.Add(self.lctrl, 1, wx.ALL | wx.EXPAND, 5)
        boxprofiles.Add(grid_profiles, 0, wx.ALL, 5)
        sizer_base.Add(boxprofiles, 1, wx.ALL | wx.EXPAND, 5)

        # Command Line Boxes
        grd_cmd = wx.BoxSizer(wx.HORIZONTAL)
        sizer_base.Add(grd_cmd, 0, wx.EXPAND)

        sbox1 = wx.StaticBox(self, wx.ID_ANY, _("One-Pass Encoding"))
        box_cmd1 = wx.StaticBoxSizer(sbox1, wx.VERTICAL)
        grd_cmd.Add(box_cmd1, 1, wx.ALL | wx.EXPAND, 5)
        self.txt_1cmd = wx.TextCtrl(sbox1, wx.ID_ANY, "", size=(-1, 120), style=wx.TE_MULTILINE | wx.TE_PROCESS_ENTER)
        box_cmd1.Add(self.txt_1cmd, 1, wx.ALL | wx.EXPAND, 5)
        self.pass_1_pre = wx.TextCtrl(sbox1, wx.ID_ANY, "", style=wx.TE_PROCESS_ENTER)
        box_cmd1.Add(self.pass_1_pre, 0, wx.ALL | wx.EXPAND, 5)

        sbox2 = wx.StaticBox(self, wx.ID_ANY, _("Two-Pass Encoding"))
        box_cmd2 = wx.StaticBoxSizer(sbox2, wx.VERTICAL)
        grd_cmd.Add(box_cmd2, 1, wx.ALL | wx.EXPAND, 5)
        self.txt_2cmd = wx.TextCtrl(sbox2, wx.ID_ANY, "", size=(-1, 120), style=wx.TE_MULTILINE | wx.TE_PROCESS_ENTER)
        box_cmd2.Add(self.txt_2cmd, 1, wx.ALL | wx.EXPAND, 5)
        self.pass_2_pre = wx.TextCtrl(sbox2, wx.ID_ANY, "", style=wx.TE_PROCESS_ENTER)
        box_cmd2.Add(self.pass_2_pre, 0, wx.ALL | wx.EXPAND, 5)
        # Tooltips
        self.cmbx_prst.SetToolTip(_("Choose a preset and view its profiles"))
        self.btn_newprofile.SetToolTip(_("Write a new profile and save it in the selected preset"))
        self.btn_delprofile.SetToolTip(_("Delete the selected profile"))
        self.btn_editprofile.SetToolTip(_("Edit the selected profile"))
        self.btn_copyprofile.SetToolTip(_("Duplicate the selected profile"))
        self.btn_newpreset.SetToolTip(_("Create new preset"))
        self.btn_delpreset.SetToolTip(_("Remove selected preset"))
        self.btn_savecopy.SetToolTip(_("Backup selected preset"))
        self.btn_saveall.SetToolTip(_("Backup the presets folder"))
        self.btn_restore.SetToolTip(_("Restore a preset"))
        self.btn_restoreall.SetToolTip(_("Restore a presets folder"))
        self.btn_restoredef.SetToolTip(_("Resets the selected preset to default values"))
        self.btn_restorealldefault.SetToolTip(_("Reset all presets to default values"))
        self.btn_refresh.SetToolTip(_("Refresh the presets list"))
        self.txt_1cmd.SetToolTip(_("FFmpeg arguments for one-pass encoding"))
        self.txt_2cmd.SetToolTip(_("FFmpeg arguments for two-pass encoding"))
        self.pass_1_pre.SetToolTip(
            _(
                "Any optional arguments to add before input file on the "
                "one-pass encoding, e.g required names of some hardware "
                "accelerations like -hwaccel to use with CUDA."
            )
        )
        self.pass_2_pre.SetToolTip(
            _(
                "Any optional arguments to add before input file on the "
                "two-pass encoding, e.g required names of some hardware "
                "accelerations like -hwaccel to use with CUDA."
            )
        )

        self.SetSizer(sizer_base)
        self.Layout()

        mono_size = 10 if self.appdata["ostype"] == "Darwin" else 8
        mono_font = wx.Font(mono_size, wx.FONTFAMILY_TELETYPE, wx.NORMAL, wx.NORMAL)
        for ctrl in (
            self.pass_1_pre,
            self.pass_2_pre,
            self.txt_1cmd,
            self.txt_2cmd,
        ):
            ctrl.SetFont(mono_font)

        # Bindings
        self.Bind(wx.EVT_COMBOBOX, self.on_preset_selection, self.cmbx_prst)
        self.Bind(wx.EVT_BUTTON, self.profile_add, self.btn_newprofile)
        self.Bind(wx.EVT_BUTTON, self.profile_del, self.btn_delprofile)
        self.Bind(wx.EVT_BUTTON, self.profile_edit, self.btn_editprofile)
        self.Bind(wx.EVT_BUTTON, self.profile_copy, self.btn_copyprofile)
        self.Bind(wx.EVT_LIST_ITEM_SELECTED, self.on_select, self.lctrl)
        self.Bind(wx.EVT_LIST_ITEM_DESELECTED, self.on_deselect, self.lctrl)

        # Defaults & pubsub
        self.cmbx_prst.SetSelection(0)
        self.set_listctrl(self.appdata["prstmng_column_width"])
        pub.subscribe(self._on_refresh_pubsub, "REFRESH_PRESETS")

    def _on_refresh_pubsub(self) -> None:
        """pub/sub protocol subscribe "REFRESH_PRESETS" """
        self.presets_refresh(None)

    def _notify_status(self, msg: str, bcolor=None, fcolor=None) -> None:
        """Updates status bar messages"""
        pub.sendMessage("UPDATE_STATUSBAR", msg=msg, bcolor=bcolor, fcolor=fcolor)

    def update_preset_state(self):
        """
        Check the version of the installed presets (inside conf dir).
        If the preset database is updatable, it asks the user for
        his confirmation.
        """
        if self.check_presets_version:
            return

        srctext = os.path.join(self.src_prst, "version", "version.txt")
        conftext = os.path.join(self.user_prst, "version", "version.txt")
        if not os.path.isfile(conftext) or not os.path.isfile(srctext):
            return

        with open(conftext, "r", encoding="utf-8") as vers:
            confversion = vers.read().strip()
        with open(srctext, "r", encoding="utf-8") as vers:
            srcversion = vers.read().strip()

        old = sum(int(x) for x in confversion.split("."))
        updated = sum(int(x) for x in srcversion.split("."))
        self.check_presets_version = True

        if updated > old:
            msg = _(
                "Outdated presets version found: v{1}\n"
                "A new version is available: v{0}\n\n"
                "This update provides new presets included on the "
                "latest versions of Videomass.\n\n"
                "To avoid data loss and allow for possible recovery, "
                "the outdated presets folder will be backed up in the "
                "program configuration directory:\n«{2}»\n\n"
                "Do you want to perform this "
                "update now?"
            ).format(srcversion, confversion, self.appdata["confdir"])
            if (
                wx.MessageBox(
                    msg,
                    _("Please confirm"),
                    wx.ICON_QUESTION | wx.CANCEL | wx.YES_NO,
                    self,
                )
                != wx.YES
            ):
                return
            if self.preset_import_all(event=None):
                return

            with open(conftext, "w", encoding="utf-8") as updatevers:
                updatevers.write(f"{srcversion}\n")

            copy_missing_data(self.src_prst, self.user_prst)

    def reset_list(self, reset_cmbx=False):
        """
        Clear all data and re-load new one. Used by selecting
        new preset and add/edit/delete profiles events.
        Note, If you have methods to call related to `self.lctrl`,
        do so before calling `ClearAll()` method which deletes
        the pre-set references making the data no longer available.
        """
        if reset_cmbx:
            prst = sorted(
                [os.path.splitext(x)[0] for x in os.listdir(self.user_prst) if os.path.splitext(x)[1] == ".json"]
            )
            self.cmbx_prst.Clear()
            self.cmbx_prst.AppendItems(prst)
            self.cmbx_prst.SetSelection(0)

        colw = [self.lctrl.GetColumnWidth(i) for i in range(4)]
        self.lctrl.ClearAll()
        self.txt_1cmd.SetValue("")
        self.txt_2cmd.SetValue("")
        self.pass_1_pre.SetValue("")
        self.pass_2_pre.SetValue("")
        self.array.clear()

        self.set_listctrl(colw)

    def set_listctrl(self, colw):
        """
        Populates Presets list with JSON data files.
        See `presets_manager_utils.py`
        """
        self.lctrl.InsertColumn(0, _("Name"), width=colw[0])
        self.lctrl.InsertColumn(1, _("Description"), width=colw[1])
        self.lctrl.InsertColumn(2, _("Output Format"), width=colw[2])
        self.lctrl.InsertColumn(3, _("Supported Format List"), width=colw[3])

        tofile = os.path.join(self.user_prst, self.cmbx_prst.GetValue() + ".json")
        collections = json_data(tofile)
        if collections == "error":
            return
        try:
            for index, name in enumerate(collections, start=1):
                rows = self.lctrl.InsertItem(index, name["Name"])
                self.lctrl.SetItem(rows, 0, name["Name"])
                self.lctrl.SetItem(rows, 1, name["Description"])
                self.lctrl.SetItem(rows, 2, name["Output_extension"])
                self.lctrl.SetItem(rows, 3, name["Supported_list"])
        except (TypeError, KeyError) as err:
            wx.MessageBox(
                f"ERROR: {err}.\nInvalid file: «{tofile}»",
                "Videomass",
                wx.ICON_ERROR,
                self,
            )

    def on_preset_selection(self, event):
        """
        Event when user select a preset
        in the presets combobox list.
        """
        self.reset_list()
        self.on_deselect(self, cleardata=False)
        self._notify_status(f"{self.cmbx_prst.GetValue()}", None)

    def on_deselect(self, event, cleardata=True):
        """
        Event when deselecting a line by clicking
        in an empty space in the control list
        """
        if cleardata:
            self.txt_1cmd.SetValue("")
            self.txt_2cmd.SetValue("")
            self.pass_1_pre.SetValue("")
            self.pass_2_pre.SetValue("")
            self.array.clear()
        self.btn_copyprofile.Disable()
        self.btn_delprofile.Disable()
        self.btn_editprofile.Disable()
        self._notify_status("", None)

    def on_select(self, event):
        """
        Event when selecting a profile in the lctrl,
        this update the request data of the objects.
        """
        tofile = os.path.join(self.user_prst, self.cmbx_prst.GetValue() + ".json")
        collections = json_data(tofile)
        selected = event.GetText()
        self.txt_1cmd.SetValue("")
        self.txt_2cmd.SetValue("")
        self.pass_1_pre.SetValue("")
        self.pass_2_pre.SetValue("")
        self.btn_copyprofile.Enable()
        self.btn_delprofile.Enable()
        self.btn_editprofile.Enable()
        self.array.clear()

        try:
            for name in collections:
                if selected == name["Name"]:
                    self.array.extend(
                        [
                            name["Name"],
                            name["Description"],
                            name["First_pass"],
                            name["Second_pass"],
                            name["Supported_list"],
                            name["Output_extension"],
                            name["Preinput_1"],
                            name["Preinput_2"],
                        ]
                    )
        except KeyError as err:
            wx.MessageBox(
                f"key error {err}\nInvalid file: «{tofile}»",
                "Videomass",
                wx.ICON_ERROR,
                self,
            )
            return

        self.txt_1cmd.AppendText(f"{self.array[2]}")
        self.pass_1_pre.AppendText(f"{self.array[6]}")
        if self.array[3]:
            self.txt_2cmd.Enable()
            self.pass_2_pre.Enable()
            self.txt_2cmd.AppendText(f"{self.array[3]}")
            self.pass_2_pre.AppendText(f"{self.array[7]}")
        else:
            self.txt_2cmd.Disable()
            self.pass_2_pre.Disable()

        self._notify_status(f"{self.cmbx_prst.GetValue()} - {self.array[0]}", None)

    def preset_new(self, event):
        """
        Create new `*.json` empty preset
        """
        filename = None
        with wx.FileDialog(
            self,
            _("Enter name for new preset"),
            defaultDir=self.user_prst,
            wildcard="Videomass preset (*.json;)|*.json;",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as fileDialog:
            fileDialog.SetFilename("New preset.json")
            if fileDialog.ShowModal() == wx.ID_CANCEL:
                return

            filename = fileDialog.GetPath()
            if os.path.splitext(filename)[1].strip() != ".json":
                wx.LogError(_("Invalid file name, make sure to provide a valid name including the «.json» extension"))
                return
            try:
                with open(filename, "w", encoding="utf-8") as file:
                    file.write("[]")
            except OSError:
                wx.LogError(_("Cannot save current data in file '{}'.").format(filename))
                return

        if filename:
            wx.MessageBox(
                _("You just successfully created a new preset!"),
                "Videomass",
                wx.ICON_INFORMATION,
                self,
            )
            self.reset_list(True)
            self.on_deselect(self, cleardata=False)

    def preset_del(self, event):
        """
        Removes selected preset (move to the `Removals` directory)
        """
        prstname = self.cmbx_prst.GetValue()
        if (
            wx.MessageBox(
                _(
                    'Are you sure you want to remove "{}" preset?\n\n '
                    'It will be moved to the "Removals" subfolder '
                    "inside the presets folder."
                ).format(prstname),
                _("Please confirm"),
                wx.ICON_QUESTION | wx.CANCEL | wx.YES_NO,
                self,
            )
            != wx.YES
        ):
            return

        removals_dir = os.path.join(self.user_prst, "Removals")
        try:
            os.makedirs(removals_dir, exist_ok=True)
            os.replace(
                os.path.join(self.user_prst, f"{prstname}.json"),
                os.path.join(removals_dir, f"{prstname}.json"),
            )
        except OSError as err:
            wx.MessageBox(
                _("{}\n\nSorry, removal failed, cannot continue..").format(err),
                "Videomass",
                wx.ICON_ERROR,
                self,
            )
            return

        wx.MessageBox(
            _('The preset "{0}" was successfully removed').format(prstname),
            "Videomass",
            wx.OK,
            self,
        )
        self.reset_list(True)
        self.on_deselect(self, cleardata=False)

    def preset_export(self, event):
        """
        save a single preset on hard-drive
        """
        combvalue = self.cmbx_prst.GetValue()
        tofile = os.path.join(self.user_prst, f"{combvalue}.json")

        with wx.DirDialog(self, _("Open a destination folder"), "", style=wx.DD_DEFAULT_STYLE) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            path = dlg.GetPath()

        dest_file = os.path.join(path, f"{combvalue}.json")
        if (
            os.path.exists(dest_file)
            and wx.MessageBox(
                _("A file with this name already exists, do you want to overwrite it?"),
                _("Please confirm"),
                wx.ICON_QUESTION | wx.CANCEL | wx.YES_NO,
                self,
            )
            != wx.YES
        ):
            return

        status = copy_restore(tofile, dest_file)
        if status:
            wx.MessageBox(f"{status}", "Videomass", wx.ICON_ERROR, self)
            return
        wx.MessageBox(_("Backup completed successfully"), "Videomass", wx.OK, self)

    def preset_export_all(self, event):
        """
        Save the entire presets directory to hard-drive
        """
        with wx.DirDialog(self, _("Open a destination folder"), "", style=wx.DD_DEFAULT_STYLE) as dialsave:
            if dialsave.ShowModal() != wx.ID_OK:
                return
            dest = dialsave.GetPath()

        status = copydir_recursively(self.user_prst, dest, "Videomass-presets-backup")
        if status:
            wx.MessageBox(f"{status}", "Videomass", wx.ICON_ERROR, self)
        else:
            wx.MessageBox(_("Backup completed successfully"), "Videomass", wx.OK, self)

    def preset_import(self, event):
        """
        Import a new preset. If the preset already exists you will
        be asked to overwrite it or not.
        """
        with wx.FileDialog(
            self,
            _("Open the preset you want to restore"),
            defaultDir=os.path.expanduser("~"),
            wildcard="Videomass preset (*.json;)|*.json;",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as filedlg:
            if filedlg.ShowModal() == wx.ID_CANCEL:
                return
            newincoming = filedlg.GetPath()

        new = os.path.basename(newincoming)
        dest_file = os.path.join(self.user_prst, new)
        if os.path.exists(dest_file):
            if (
                wx.MessageBox(
                    _(
                        "This preset already exists and is about to be "
                        "updated. Don't worry, it will keep all your "
                        "saved profiles.\n\n"
                        "Do you want to continue?"
                    ),
                    _("Please confirm"),
                    wx.ICON_QUESTION | wx.CANCEL | wx.YES_NO,
                    self,
                )
                != wx.YES
            ):
                return
            update_oudated_profiles(newincoming, dest_file)

        status = copy_restore(newincoming, dest_file)
        if status:
            wx.MessageBox(f"{status}", "Videomass", wx.ICON_ERROR, self)
            return

        self.reset_list(True)
        self.on_deselect(self, cleardata=False)
        wx.MessageBox(_("Restore successful"), "Videomass", wx.OK, self)

    def preset_import_all(self, event):
        """
        This method depends on the event given as argument: If it is
        `None` it will restore the user's preset directory to the
        directory given by the `source` attribute. Otherwise the
        event will be triggered by clicking on the `Import group`
        button which will have a slightly different behavior. In any
        case it will not overwrite existing presets but will update
        them with missing profiles on the destination files.
        In addition it will copy all other presets that do not yet
        exist on the destination.
        """
        source = self.src_prst
        if event:
            if (
                wx.MessageBox(
                    _(
                        "This will update the presets database. "
                        "Don't worry, it will keep all your saved "
                        "profiles.\n\nDo you want to continue?"
                    ),
                    _("Please confirm"),
                    wx.ICON_QUESTION | wx.CANCEL | wx.YES_NO,
                    self,
                )
                != wx.YES
            ):
                return None

            with wx.DirDialog(
                self,
                _("Open the presets folder to restore"),
                "",
                style=wx.DD_DEFAULT_STYLE,
            ) as dialsave:
                if dialsave.ShowModal() == wx.ID_CANCEL:
                    return None
                source = dialsave.GetPath()

        datenow = time.strftime("%H%M%S-%a_%d_%B_%Y")
        err = copydir_recursively(
            self.user_prst,
            self.appdata["confdir"],
            f"presets-{datenow}-Backup",
        )
        if err:
            wx.MessageBox(f"{err}", "Videomass", wx.ICON_ERROR, self)
            return err

        incom = [n for n in os.listdir(source) if n.endswith(".json")]
        outcom = [n for n in os.listdir(self.user_prst) if n.endswith(".json")]

        for fname in set(incom).intersection(outcom):
            err = update_oudated_profiles(
                os.path.join(source, fname),
                os.path.join(self.user_prst, fname),
            )
            if err:
                wx.MessageBox(f"{err}", "Videomass", wx.ICON_ERROR, self)
                return err

        if event:
            err = copy_on("json", source, self.user_prst, overw=False)
            if err:
                wx.MessageBox(f"{err}", "Videomass", wx.ICON_ERROR, self)
                return err

        wx.MessageBox(
            _("The presets database has been successfully updated"),
            "Videomass",
            wx.OK,
            self,
        )
        self.reset_list(True)
        self.on_deselect(self, cleardata=False)
        return None

    def preset_default(self, event):
        """
        Replace the selected preset at default values.
        """
        combvalue = self.cmbx_prst.GetValue()
        sourceprst = os.path.join(self.src_prst, f"{combvalue}.json")
        userprst = os.path.join(self.user_prst, f"{combvalue}.json")
        if not os.path.isfile(sourceprst):
            wx.MessageBox(
                _("The selected preset is not part of Videomass's default presets."),
                "Videomass",
                wx.ICON_INFORMATION,
                self,
            )
            return

        msg = _(
            "Be careful! The selected preset will be "
            "overwritten with the default one. Your profiles "
            "may be deleted!\n\nDo you want to continue?"
        )
        if (
            wx.MessageBox(
                msg,
                _("Please confirm"),
                wx.ICON_WARNING | wx.YES_NO | wx.CANCEL,
                self,
            )
            == wx.YES
        ):
            status = copy_restore(sourceprst, userprst)
            if status:
                wx.MessageBox(status, "Videomass", wx.ICON_ERROR, self)
                return

            wx.MessageBox(_("Successful recovery"), "Videomass", wx.OK, self)
            self.reset_list()
            self.on_deselect(self, cleardata=False)

    def preset_default_all(self, event):
        """
        restore all preset files directory
        """
        if (
            wx.MessageBox(
                _(
                    "Be careful! This action will restore all presets "
                    "to default ones. Your profiles may be deleted!\n\n"
                    "In any case, to avoid data loss, the presets "
                    "folder will be backed up in the program's "
                    "configuration directory."
                    "\n\nDo you want to continue?"
                ),
                _("Please confirm"),
                wx.ICON_WARNING | wx.YES_NO | wx.CANCEL,
                self,
            )
            == wx.YES
        ):
            if os.path.exists(self.user_prst):
                datenow = time.strftime("%H%M%S-%a_%d_%B_%Y")
                try:
                    os.rename(self.user_prst, f"{self.user_prst}-{datenow}-Backup")
                except OSError as err:
                    wx.MessageBox(f"{err}", "Videomass", wx.ICON_ERROR, self)
                    return

            err = copydir_recursively(self.src_prst, self.appdata["confdir"])
            if err:
                wx.MessageBox(f"{err}", "Videomass", wx.ICON_ERROR, self)
            else:
                wx.MessageBox(_("Successful recovery"), "Videomass", wx.OK, self)
                self.reset_list(True)
                self.on_deselect(self, cleardata=False)

    def presets_refresh(self, event):
        """
        Force to to re-charging
        """
        self.reset_list(True)
        self.on_deselect(self, cleardata=False)

    def profile_add(self, event):
        """
        Store new profiles in the selected preset
        """
        selprst = self.cmbx_prst.GetValue()
        tofile = os.path.join(self.user_prst, f"{selprst}.json")
        title = _("Write profile on «{0}»").format(selprst)
        with setting_profiles.SettingProfile(self, "newprofile", tofile, None, title) as prstdialog:
            if prstdialog.ShowModal() == wx.ID_OK:
                self.reset_list()
                self.on_deselect(self, cleardata=False)

    def profile_edit(self, event):
        """
        Edit an existing profile
        """
        selprst = self.cmbx_prst.GetValue()
        tofile = os.path.join(self.user_prst, f"{selprst}.json")
        title = _("Edit profile on «{0}»").format(selprst)
        with setting_profiles.SettingProfile(self, "edit", tofile, self.array, title) as prstdialog:
            if prstdialog.ShowModal() == wx.ID_OK:
                self.reset_list()
                self.on_deselect(self, cleardata=False)

    def profile_copy(self, event):
        """
        Copy (duplicate) selected profile
        """
        tofile = os.path.join(self.user_prst, f"{self.cmbx_prst.GetValue()}.json")
        newprst = write_new_profile(
            tofile,
            Name=f"{self.array[0]} (duplicated)",
            Description=self.array[1],
            First_pass=self.array[2],
            Second_pass=self.array[3],
            Supported_list=self.array[4],
            Output_extension=self.array[5],
            Preinput_1=self.array[6],
            Preinput_2=self.array[7],
        )
        if not newprst:
            self.reset_list()
            self.on_deselect(self, cleardata=False)

    def profile_del(self, event):
        """
        Delete a selected profile
        """
        if (
            wx.MessageBox(
                _("Are you sure you want to delete the selected profile? It will no longer be possible to recover it."),
                _("Please confirm"),
                wx.ICON_WARNING | wx.YES_NO | wx.CANCEL,
                self,
            )
            == wx.YES
        ):
            tofile = os.path.join(self.user_prst, f"{self.cmbx_prst.GetValue()}.json")
            delete_profiles(tofile, self.array[0])
            self.reset_list()
            self.on_deselect(self, cleardata=False)

    def check_options(self, index=None):
        """
        Update entries and file check.
        """
        if not self.array:
            self._notify_status(
                _("First select a profile in the list"),
                theme.YELLOW,
                theme.BLACK,
            )
            return None

        if self.array[2].strip() != self.txt_1cmd.GetValue().strip() or (
            self.array[3].strip() != self.txt_2cmd.GetValue().strip() and self.txtcmdedited
        ):
            msg = _(
                "The selected profile command has been "
                "changed manually.\n"
                "Do you want to apply it "
                "during the conversion process?"
            )
            with wx.RichMessageDialog(
                self,
                msg,
                _("Please confirm"),
                wx.ICON_QUESTION | wx.CANCEL | wx.YES_NO,
            ) as dlg:
                dlg.ShowCheckBox(_("Don't show this dialog again"))
                res = dlg.ShowModal()
                if dlg.IsCheckBoxChecked():
                    # make sure we won't show it again the next time
                    self.txtcmdedited = False
                if res != wx.ID_YES:
                    return None

        if index is not None:
            infile = [self.state.file_src[index]]
            outfilenames = [self.state.outputnames[index]]
        else:
            infile = self.state.file_src
            outfilenames = self.state.outputnames

        outext = "" if self.array[5] == "copy" else self.array[5]
        src = supported_formats(self.array[4], infile)
        return check_files(
            src,
            self.appdata["outputdir"],
            self.appdata["outputdir_asinput"],
            self.appdata["filesuffix"],
            outext,
            outfilenames,
        )

    def get_codec_args(self):
        """
        Get data from encoder panels and set ffmpeg
        command arguments
        """
        thrtype = "Two pass" if self.array[3] else "One pass"
        preset = self.cmbx_prst.GetValue()
        return {
            "type": thrtype,
            "args": [
                " ".join(self.txt_1cmd.GetValue().split()),
                " ".join(self.txt_2cmd.GetValue().split()),
            ],
            "pre-input-1": " ".join(self.pass_1_pre.GetValue().split()),
            "pre-input-2": " ".join(self.pass_2_pre.GetValue().split()),
            "preset name": f"Presets Manager - {preset}",
        }

    def queue_mode(self):
        """
        build queue mode arguments. This method is
        called by `main_frame.on_add_to_queue`.
        Return a dictionary of data.
        """
        index = self.state.file_src.index(self.state.filedropselected)
        check = self.check_options(index)
        if not check:
            return None

        f_src, f_dest = check[0][0], check[1][0]
        kwargs = self.get_codec_args()
        dur, ss, et = update_timeseq_duration(self.state.time_seq, self.state.duration)
        kwargs["start-time"], kwargs["end-time"] = ss, et
        kwargs["logname"] = "Queue Processing.log"
        kwargs["extension"] = "" if self.array[5] == "copy" else self.array[5]
        kwargs["source"] = f_src
        kwargs["destination"] = f_dest
        kwargs["duration"] = dur[index]
        return kwargs

    def batch_mode(self):
        """
        build batch mode arguments. This method is called
        by `main_frame.click_start`
        """
        logname = "Presets Manager.log"
        check = self.check_options()
        if not check:
            return

        f_src, f_dest = check
        kwargs = self.get_codec_args()
        dur, ss, et = update_timeseq_duration(self.state.time_seq, self.state.duration)
        kwargs["start-time"], kwargs["end-time"] = ss, et
        kwargs["extension"] = "" if self.array[5] == "copy" else self.array[5]

        batchlist = []
        for idx, _ in enumerate(self.state.file_src):
            kw = kwargs.copy()
            kw["source"] = f_src[idx]
            kw["destination"] = f_dest[idx]
            kw["duration"] = dur[idx]
            batchlist.append(kw)

        keyval = self.update_dict(len(self.state.file_src), **kwargs)
        with Formula(
            self,
            (700, 200),
            self.state.movetotrash,
            self.state.emptylist,
            **keyval,
        ) as ending:
            if ending.ShowModal() == wx.ID_OK:
                self.state.movetotrash, self.state.emptylist = ending.getvalue()
                pub.sendMessage(
                    "START_PROCESSING",
                    proc_type=kwargs["type"],
                    logname=logname,
                    datalist=batchlist,
                )

    def update_dict(self, cntmax, **kwa):
        """
        Update information before send to epilogue
        """
        passes = "2" if self.array[3] else "1"
        if not self.state.time_seq:
            sst = endt = _("Same as source")
        else:
            sst = kwa["start-time"].split()[1]
            endt = kwa["end-time"].split()[1]

        dest = (
            _("Same destination paths as source files")
            if self.appdata["outputdir_asinput"]
            else self.appdata["outputdir"]
        )
        keys = _(
            "Batch processing items\nDestination\nAutomation/Preset\n"
            "Encoding passes\nProfile Used\nOutput Format\n"
            "Start of segment\nClip duration"
        )
        vals = f"{cntmax}\n{dest}\n{kwa['preset name']}\n{passes}\n{self.array[0]}\n{self.array[5]}\n{sst}\n{endt}"
        return {"key": keys, "val": vals}
