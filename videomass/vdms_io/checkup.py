# -*- coding: UTF-8 -*-
"""
File Name: checkup.py
Purpose: input/output file check
Compatibility: Python >= 3.11, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.01.2026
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

import getpass
import os
import uuid
from datetime import datetime

import wx

from videomass.vdms_dialogs.list_warning import ListWarning


def resolve_suffix(raw_suffix):
    """
    Resolve dynamic tokens inside the user-defined output suffix.
    Supported tokens: {datetime}, {date}, {time}, {uuid}, {username}
    """
    if not raw_suffix:
        return ""

    now = datetime.now()
    safe_user = "".join(
        c for c in getpass.getuser() if c.isalnum() or c in ("_", "-")
    )

    resolved = raw_suffix
    resolved = resolved.replace("{datetime}", now.strftime("%Y%m%d_%H%M%S"))
    resolved = resolved.replace("{date}", now.strftime("%Y-%m-%d"))
    resolved = resolved.replace("{time}", now.strftime("%H%M%S"))
    resolved = resolved.replace("{uuid}", uuid.uuid4().hex[:8])
    resolved = resolved.replace("{username}", safe_user)

    return resolved


def check_destination_dir(file_dest):
    """
    Check output destination directory only.
    return `None` if it meets the condition requirements,
    otherwise an warning dialog will be shown and the function
    will return the boolean value `True`.

    """
    drn = os.path.abspath(file_dest)
    if os.path.exists(drn) and os.path.isdir(drn):
        return None

    wx.MessageBox(
        _('Output folder does not exist:\n\n"{}"\n').format(drn),
        "Videomass",
        wx.ICON_WARNING,
    )
    return True


# ------------------------------------------------------------------------#


def check_inout(file_sources, file_dest):
    """
    check for overwriting and file/dir existence.
    return tuple([file_sources], [file_dest]).
    return None otherwise.

    """
    # --------------- CHECK FOR MSSING INPUT FILES:
    files_exist = []

    for fln in file_sources:
        if not os.path.isfile(os.path.abspath(fln)):
            files_exist.append(f'"{fln}"')
    if files_exist:
        with ListWarning(
            None,
            dict.fromkeys(files_exist, _("Not found")),
            caption=_("Error list"),
            header=_("File(s) not found"),
            buttons="OK",
        ) as log:
            log.ShowModal()
        return None

    # --------------- CHECK FOR EXISTING DIRECTORIES:
    for drn in file_dest:
        drn = os.path.abspath(os.path.dirname(drn))
        if not os.path.isdir(drn):
            wx.MessageBox(
                _('Output folder does not exist:\n\n"{}"\n').format(drn),
                "Videomass",
                wx.ICON_WARNING,
            )
            return None

    # --------------- CHECK FOR SAME SOURCE AND DESTINATION:
    same_files = []
    for src, dst in zip(file_sources, file_dest):
        if os.path.abspath(src) == os.path.abspath(dst):
            same_files.append(f'"{dst}"')

    if same_files:
        msg = _(
            "The output file cannot overwrite the source file.\n"
            "Please set a suffix in preferences or choose a different "
            "output folder."
        )
        with ListWarning(
            None,
            dict.fromkeys(same_files, _("Same as input")),
            caption=_("Error list"),
            header=msg,
            buttons="OK",
        ) as log:
            log.ShowModal()
        return None

    # --------------- CHECK FOR FILE OVERWRITING:
    files_ow = []
    for files in file_dest:
        if os.path.exists(files):
            files_ow.append(f'"{files}"')

    if files_ow:
        msg = _("Files already exist, do you want to overwrite them?")
        with ListWarning(
            None,
            dict.fromkeys(files_ow, _("Already exist")),
            caption=_("Please confirm"),
            header=msg,
            buttons="CONFIRM",
        ) as log:
            if log.ShowModal() != wx.ID_YES:
                return None

    return (file_sources, file_dest)


# ------------------------------------------------------------------------#


def check_files(*args, checkexists=True):
    """
    Build the full path filename for output files.
    return ([file_sources], [file_dest])
    None otherwise.

    """
    file_sources, dir_destin, same_destin = args[0], args[1], args[2]
    suffix, extout, outputnames = args[3], args[4], args[5]

    if not file_sources:
        return None

    app = wx.GetApp()
    always_suffix = getattr(app, "appset", {}).get(
        "always_apply_suffix", False
    )
    active_suffix = suffix if (always_suffix or same_destin) else ""

    file_dest = []  # output path names (not files)

    for path, fname in zip(file_sources, outputnames):
        out_dir = os.path.dirname(path) if same_destin else dir_destin
        out_ext = (
            os.path.splitext(os.path.basename(path))[1]
            if not extout
            else f".{extout}"
        )
        resolved_suf = resolve_suffix(active_suffix)
        pathname = os.path.join(out_dir, f"{fname}{resolved_suf}{out_ext}")
        file_dest.append(pathname)

    if checkexists:
        return check_inout(file_sources, file_dest)
    return (file_sources, file_dest)
