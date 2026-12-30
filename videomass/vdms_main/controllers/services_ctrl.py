# -*- coding: UTF-8 -*-
"""
Name: services_ctrl.py
Purpose: External services, system utilities, and persistence helpers for MainFrame.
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

import os
import webbrowser

import wx

from videomass.vdms_dialogs import videomass_check_version
from videomass.vdms_io import io_tools
from videomass.vdms_sys.about_app import VERSION
from videomass.vdms_sys.settings_manager import ConfigManager
from videomass.vdms_threads.shutdown import shutdown_system
from videomass.vdms_utils.utils import copydir_recursively
from videomass.vdms_utils.widget_utils import CountDownDlg


URLS = {
    "docs": "https://jeanslack.github.io/Videomass/Docs.html",
    "issues": "https://github.com/jeanslack/Videomass/issues",
    "contribute": "https://jeanslack.github.io/Videomass/Contribute.html",
    "sponsor": "https://github.com/sponsors/jeanslack",
    "donate": "https://www.paypal.me/GPernigotto",
    "Vidtuber": "https://github.com/jeanslack/Vidtuber",
    "FFcuesplitter": "https://github.com/jeanslack/FFcuesplitter",
    "Videomass-Presets": "https://github.com/jeanslack/Videomass-presets",
    "FFaudiocue": "https://github.com/jeanslack/FFaudiocue",
}


def open_web_link(key: str) -> None:
    """Open a predefined project URL in the default browser."""
    url = URLS.get(key)
    if url:
        webbrowser.open(url)


def open_dest_folder(parent: wx.Frame, appdata: dict) -> None:
    """Open the output directory or inform user if saving alongside source."""
    if appdata["outputdir_asinput"]:
        wx.MessageBox(
            _(
                "No default folder has been set for the "
                "destination of the encodings. The current "
                'setting is "Same destination paths as source '
                'files".'
            ),
            "Videomass",
            wx.ICON_INFORMATION,
            parent,
        )
        return
    io_tools.openpath(appdata["outputdir"])


def open_trash_folder(parent: wx.Frame, trashdir: str) -> None:
    """Open the Videomass trash directory if it exists."""
    if os.path.exists(trashdir):
        io_tools.openpath(trashdir)
    else:
        wx.MessageBox(
            _("'{}':\nNo such file or directory").format(trashdir),
            "Videomass",
            wx.ICON_INFORMATION,
            parent,
        )


def empty_trash_folder(parent: wx.Frame, trashdir: str) -> None:
    """Permanently delete all files inside the Videomass trash directory."""
    if not os.path.exists(trashdir):
        wx.MessageBox(
            _("'{}':\nNo such file or directory").format(trashdir),
            "Videomass",
            wx.ICON_INFORMATION,
            parent,
        )
        return

    files = os.listdir(trashdir)
    if not files:
        wx.MessageBox(
            _("'{}':\nThere are no files to delete.").format(trashdir),
            "Videomass",
            wx.ICON_INFORMATION,
            parent,
        )
        return

    confirm = wx.MessageBox(
        _("Are you sure to empty trash folder?"),
        _("Please confirm"),
        wx.ICON_QUESTION | wx.CANCEL | wx.YES_NO,
        parent,
    )
    if confirm == wx.YES:
        for fname in files:
            os.remove(os.path.join(trashdir, fname))


def open_user_memos(confdir: str) -> None:
    """Open or create the user_memos.txt file in the system editor."""
    fname = os.path.join(confdir, "user_memos.txt")
    if not os.path.isfile(fname):
        with open(fname, "w", encoding="utf-8") as text:
            text.write("")
    io_tools.openpath(fname)


def check_presets_version(parent: wx.Frame, appdata: dict) -> None:
    """Compare installed presets version against latest GitHub release."""
    url = "https://api.github.com/repos/jeanslack/Videomass-presets/releases/latest"
    presetsdir = os.path.join(appdata["confdir"], "presets", "version", "version.txt")
    presetsrecovery = os.path.join(appdata["srcdata"], "presets", "version", "version.txt")

    if not os.path.isfile(presetsdir):
        copydir_recursively(
            os.path.dirname(presetsrecovery),
            os.path.dirname(os.path.dirname(presetsdir)),
        )
    with open(presetsdir, "r", encoding="utf-8") as vers:
        fread = vers.read().strip()

    msg = _("Please wait, retrieving information...")
    capt = _("Videomass - Checking for updates")
    newversion = io_tools.get_github_releases(url, "tag_name", msg, capt, parent=parent.GetParent())
    if newversion[1]:
        caption = f"Videomass - {newversion[1].__class__.__name__}"
        wx.MessageBox(str(newversion[1]), caption, wx.ICON_ERROR, parent)
        return

    latest = sum(int(x) for x in newversion[0][1:].split("."))
    current = sum(int(x) for x in fread.split("."))
    if latest > current:
        text = _("Installed release v{0}. A new presets release is available {1}").format(fread, newversion[0])
    else:
        text = _("Installed release v{0}. No new updates found.").format(fread)

    wx.MessageBox(text, "Videomass", wx.ICON_INFORMATION, parent)


def download_latest_presets(parent: wx.Frame) -> None:
    """Prompt user for destination and download latest presets archive."""
    url = "https://api.github.com/repos/jeanslack/Videomass-presets/releases/latest"

    with wx.DirDialog(parent, _("Choose Destination"), "", wx.DD_DEFAULT_STYLE) as dialdir:
        if dialdir.ShowModal() != wx.ID_OK:
            return
        path = dialdir.GetPath()

    msg = _("Please wait, retrieving information...")
    capt = _("Videomass - Checking the latest news")
    tarball = io_tools.get_github_releases(url, "tarball_url", msg, capt, parent=parent.GetParent())
    if tarball[1]:
        caption = f"Videomass - {tarball[1].__class__.__name__}"
        wx.MessageBox(str(tarball[1]), caption, wx.ICON_ERROR, parent)
        return

    name = f"Videomass-presets-{tarball[0].split('/v')[-1]}.tar.gz"
    pathname = os.path.join(path, name)
    download = io_tools.get_presets(
        tarball[0],
        pathname,
        _("Wait....\nThe archive is being downloaded"),
        parent=parent.GetParent(),
    )
    if download[1]:
        wx.MessageBox(f"{download[1]}", "Videomass", wx.ICON_ERROR, parent)
        return

    wx.MessageBox(
        _('Successfully downloaded to "{0}"').format(pathname),
        "Videomass",
        wx.ICON_INFORMATION,
        parent,
    )


def check_videomass_releases(parent: wx.Frame) -> None:
    """Check GitHub for newer Videomass releases."""
    url = "https://api.github.com/repos/jeanslack/Videomass/releases/latest"
    vers = io_tools.get_github_releases(
        url,
        "tag_name",
        _("Please wait, retrieving information..."),
        _("Videomass - Checking for updates"),
        parent=parent.GetParent(),
    )
    if vers[1]:
        caption = f"Videomass - {vers[1].__class__.__name__}"
        wx.MessageBox(str(vers[1]), caption, wx.ICON_ERROR, parent)
        return

    remote_str = vers[0].split("v")[1]
    released_version = int("".join(remote_str.split(".")))
    this_version = int("".join(VERSION.split(".")))

    if released_version > this_version:
        msg = _("A new release is available - v.{0}\n").format(remote_str)
    elif this_version > released_version:
        msg = _("You are using a development version that has not yet been released!\n")
    else:
        msg = _("Congratulation! You are already using the latest version.\n")

    with videomass_check_version.CheckNewVersion(parent, msg, remote_str, VERSION) as dlg:
        dlg.ShowModal()


def save_window_options(frame: wx.Frame) -> None:
    """Persist window geometry, timeline state, and column widths on exit."""
    confmanager = ConfigManager(frame.appdata["fileconfpath"])
    sett = confmanager.read_options()
    sett["main_window_size"] = list(frame.GetSize())
    sett["main_window_pos"] = list(frame.GetPosition())

    sett["timeline_window_show"] = frame.appdata["timeline_window_show"]
    sett["timeline_window_pos"] = list(frame.TimeLine.GetPosition())
    sett["timeline_window_size"] = list(frame.TimeLine.GetSize())

    prst = frame.PrstsPanel.lctrl
    sett["prstmng_column_width"] = [prst.GetColumnWidth(i) for i in range(prst.GetColumnCount())]

    fdrop = frame.fileDnDTarget.flCtrl
    sett["filedrop_column_width"] = [fdrop.GetColumnWidth(i) for i in range(fdrop.GetColumnCount())]

    sett["ffplay_win_dim"] = frame.appdata["ffplay_win_dim"]

    cuetracks = frame.AudioCueSplitter.tracklist
    sett["cuetracks_column_width"] = [cuetracks.GetColumnWidth(i) for i in range(cuetracks.GetColumnCount())]
    collection = frame.AudioCueSplitter.ckbx_collection
    sett["cuetracks_colection"] = collection.GetValue()
    cuecodcopy = frame.AudioCueSplitter.ckbx_codec_copy
    sett["cuecodec_copy"] = cuecodcopy.GetValue()
    cueformat = frame.AudioCueSplitter.cmbx_formats
    sett["cueformat_sel"] = cueformat.GetSelection()
    cuequality = frame.AudioCueSplitter.cmbx_quality
    sett["cuequality_sel"] = cuequality.GetSelection()

    confmanager.write_options(**sett)


def trigger_auto_shutdown(frame: wx.Frame) -> None:
    """Display countdown dialog and shut down the OS if confirmed."""
    if frame.checks_running_processes():
        return

    sudo_pwd = frame.appdata.get("sudo_password", None)
    save_window_options(frame)

    dlg = CountDownDlg(
        frame,
        timeout=5,
        message=_("The system will turn off in {0} seconds"),
        caption=_("Videomass - Shutdown!"),
    )
    res = dlg.ShowModal() == wx.ID_OK
    dlg.Destroy()

    if res and not shutdown_system(sudo_pwd):
        wx.LogError(_("Error while shutting down. Please see file log for details."))
        frame.view_logs(None, flog="Shutdown.log")
