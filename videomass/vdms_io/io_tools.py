# -*- coding: UTF-8 -*-
"""
Name: io_tools.py
Purpose: input/output redirection to processes (aka threads)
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
   along with Videomass.  If not, see <http://www.gnu.org/licenses/>.
"""

import wx
from pubsub import pub

from videomass.vdms_io.make_filelog import make_log_template
from videomass.vdms_threads.check_bin import (
    ff_codecs,
    ff_conf,
    ff_formats,
    ff_topics,
)
from videomass.vdms_threads.ffmpeg_query import FFmpegQueryThread
from videomass.vdms_threads.generic_task import FFmpegGenericTask
from videomass.vdms_threads.network_task import FetchVersion, GenericDownload
from videomass.vdms_threads.volumedetect import VolumeDetectThread
from videomass.vdms_utils.utils import open_default_application
from videomass.vdms_utils.widget_utils import PopupDialog


def show_msg_notify(
    parent,
    warnlev: str = "error",
    logname: str = "log",
    addmsg=None,
    showlogdialog=True,
):
    """
    This function shows and characterizes pop-up dialog messages
    according to the passed arguments. It can be used to notify
    errors, warnings, and information at the end of threads.

    The `parent` is the child (given by `GetParent()` method) and must
    descend from the first ancestor which is a top-level window
    (i.e `main_frame`).

    Default parameter `warnlev` accepts one of the following
    strings: "info", "warning", "error", default is "error".

    Default parameter `logname` must be a string containing
    the basename of the file to be displayed in the log file
    dialog. See `applognames` for a list of supported lognames.

    Default parameter `addmsg`, which represents the body of a message.
    Default parameter `showlogdialog`, which displays the additional
    log file dialog after the pop-up message has been confirmed.

    """
    get = wx.GetApp()
    applognames = get.appset["applognames"]  # list of logs files included

    if addmsg:
        msg = addmsg
    else:
        msg = _("Please, see «{0}» file for details.").format(logname)

    if warnlev in ("info", "information"):
        ico = wx.ICON_INFORMATION
        caption = "Videomass"
    elif warnlev in ("warn", "warning"):
        ico = wx.ICON_WARNING
        caption = "Videomass"
    elif warnlev in ("err", "error"):
        caption = "Videomass"
        ico = wx.ICON_ERROR
    else:
        raise ValueError(
            "The `warnlev` argument only accepts 'information', "
            "'warning', 'error' or, more briefly, 'info', "
            "'warn', 'err'. Default is 'error'"
        )

    wx.MessageBox(msg, caption, ico, parent)

    if showlogdialog and logname in applognames:
        toplevparent = wx.GetTopLevelParent(parent)
        toplevparent.view_logs(None, flog=logname)


# ----------------------------------------------------------------#


def generic_operation_process(
    args, editor="", msg="", parent=None, showlog=True, delay_ms=600
):
    """
    Run FFmpegGenericTask and return its exit status (`None`, `"STOP"`, or
    an error string). Shows `PopupDialog` only if the task takes longer
    than `delay_ms` milliseconds, avoiding dialog flicker on fast operations.
    """
    get = wx.GetApp()
    logfile = make_log_template(
        "generic_task.log", get.appset["logdir"], mode="w"
    )

    thread = FFmpegGenericTask(args, editor, logfile)
    state = {"done": False, "show_popup": False}
    loop = wx.GUIEventLoop()

    def _on_fast_done(status):
        state["done"] = True
        if loop.IsRunning():
            loop.Exit()

    def _on_timeout():
        if not state["done"]:
            state["show_popup"] = True
            if loop.IsRunning():
                loop.Exit()

    pub.subscribe(_on_fast_done, "RESULT_EVT")
    timer = wx.CallLater(delay_ms, _on_timeout)
    thread.start()

    if not state["done"]:
        loop.Run()

    timer.Stop()
    pub.unsubscribe(_on_fast_done, "RESULT_EVT")

    if state["show_popup"] and not state["done"]:
        dlgload = PopupDialog(
            parent,
            _("Videomass - Loading..."),
            msg=msg,
            thread=thread,
        )

        if thread.is_alive():
            dlgload.ShowModal()
        else:
            pub.unsubscribe(dlgload.getMessage, "RESULT_EVT")
        dlgload.Destroy()

    status = thread.status
    if status and status != "STOP":
        show_msg_notify(
            parent, logname="generic_task.log", showlogdialog=showlog
        )
    return status


# def generic_operation_process(args, editor="", msg="", parent=None):
#     """
#     Executes a generic FFmpeg task, displaying a po-pup dialog
#     and returning the final status (None, "STOP", or an error message)
#     """
#     get = wx.GetApp()
#     logfile = make_log_template(
#         "generic_task.log", get.appset["logdir"], mode="w"
#     )
#
#     thread = FFmpegGenericTask(args, editor, logfile)
#     dlgload = PopupDialog(
#         parent,
#         _("Videomass - Loading..."),
#         msg=msg,
#         thread=thread,
#     )
#     thread.start()
#     dlgload.ShowModal()
#     status = thread.status
#     dlgload.Destroy()
#
#     if status and status != "STOP":
#         show_msg_notify(parent, logname="generic_task.log")
#
#     return status


# ----------------------------------------------------------------#


def volume_detect_process(filelist, timeseq, audiomap, parent=None):
    """
    Run thread to get audio peak level data
    showing a pop-up message dialog.
    """
    get = wx.GetApp()
    logfile = make_log_template(
        "volumedetected.log", get.appset["logdir"], mode="w"
    )

    if timeseq:
        splseq = timeseq.split()
        tseq = f"{splseq[0]} {splseq[1]}", f"{splseq[2]} {splseq[3]}"
    else:
        tseq = "", ""

    thread = VolumeDetectThread(tseq, filelist, audiomap, logfile)
    dlgload = PopupDialog(
        parent,
        _("Videomass - Loading..."),
        _("Wait....\nAudio peak analysis."),
        thread,
    )
    thread.start()
    dlgload.ShowModal()
    data = thread.data
    dlgload.Destroy()

    if data[1] and data[1] != "STOP":
        show_msg_notify(parent, logname="volumedetected.log")

    elif data[1] == "STOP":
        msg = "volumedetect: STOP command event received."
        show_msg_notify(
            parent,
            warnlev="info",
            logname="volumedetected.log",
            addmsg=msg,
            showlogdialog=False,
        )

    return data


# -------------------------------------------------------------------------#


def test_conf(callback):
    """
    Call `check_bin.ff_conf` asynchronously to get the building
    configurations of the used FFmpeg executable.
    """
    get = wx.GetApp()
    worker = FFmpegQueryThread(
        ff_conf,
        callback,
        get.appset["ffmpeg_cmd"],
        get.appset["ostype"],
    )
    worker.start()


# -------------------------------------------------------------------------#


def test_formats(callback):
    """
    Call `check_bin.ff_formats` asynchronously to get available formats
    supported by the FFmpeg executable.
    """
    get = wx.GetApp()
    worker = FFmpegQueryThread(
        ff_formats,
        callback,
        get.appset["ffmpeg_cmd"],
        get.appset["ostype"],
    )
    worker.start()


# -------------------------------------------------------------------------#


def test_codecs(type_opt, callback):
    """
    Call `check_bin.ff_codecs` asynchronously to get available encoders
    and decoders supported by the FFmpeg executable.
    """
    get = wx.GetApp()
    worker = FFmpegQueryThread(
        ff_codecs,
        callback,
        get.appset["ffmpeg_cmd"],
        type_opt,
        get.appset["ostype"],
    )
    worker.start()


# -------------------------------------------------------------------------#


def findtopic(topic, callback):
    """
    Call `check_bin.ff_topics` asynchronously to search a certain topic.
    """
    get = wx.GetApp()

    def _run_topic(ffmpeg_cmd, topic_args, ostype):
        retcod = ff_topics(ffmpeg_cmd, topic_args, ostype)
        if "Not found" in retcod[0]:
            return f"\n{retcod[1]}"
        return retcod[1]

    worker = FFmpegQueryThread(
        _run_topic,
        callback,
        get.appset["ffmpeg_cmd"],
        topic,
        get.appset["ostype"],
    )
    worker.start()


# -------------------------------------------------------------------------#


def openpath(where):
    """
    Call `vdms_threads.opendir.open_default_application`.
    """
    ret = open_default_application(where)
    if ret:
        wx.MessageBox(ret, "Videomass", wx.ICON_ERROR, None)


# -------------------------------------------------------------------------#


def get_github_releases(url, keyname, msgbody, msgcapt, parent=None):
    """
    Check for the latest release data on GitHub using the REST API:
        https://github.com

    See keyname examples at:
        <https://github.com>
    """
    thread = FetchVersion(url, keyname)
    dlgload = PopupDialog(parent, msgcapt, msgbody)
    thread.start()
    dlgload.ShowModal()
    status = thread.data
    dlgload.Destroy()

    return status


# --------------------------------------------------------------------------#


def get_presets(url, dest, msg, parent=None):
    """
    get latest Videomass presets
    """
    thread = GenericDownload(url, dest)
    dlgload = PopupDialog(parent, _("Videomass - Downloading..."), msg)
    thread.start()
    dlgload.ShowModal()
    status = thread.data
    dlgload.Destroy()

    return status
