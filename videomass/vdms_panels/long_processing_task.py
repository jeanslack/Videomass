# -*- coding: UTF-8 -*-
"""
Name: long_processing_task.py
Purpose: Console to show logging messages during processing
Compatibility: Python >= 3.11, wxPython4 Phoenix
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
import re
import time
from shutil import move

import wx
from pubsub import pub

from videomass.vdms_io import io_tools
from videomass.vdms_io.make_filelog import make_log_template
from videomass.vdms_main.state import AppState
from videomass.vdms_threads.concat_demuxer import ConcatDemuxer
from videomass.vdms_threads.cue_splitter import CueSplitterThread
from videomass.vdms_threads.ffmpeg import FFmpeg
from videomass.vdms_threads.image_extractor import PicturesFromVideo
from videomass.vdms_threads.slideshow import SlideshowMaker
from videomass.vdms_utils.utils import integer_to_time, time_to_integer
from videomass.vdms_utils.widget_utils import notification_area


def delete_file_source(flist, trashdir):
    """
    Move processed source files to the Videomass Trash folder.
    Uses set() because source paths may appear multiple times.
    """
    try:
        os.makedirs(trashdir, mode=0o777, exist_ok=True)
    except OSError as err:
        wx.MessageBox(f"{err}", "Videomass", wx.ICON_ERROR)
        return

    date = time.strftime("%H%M%S-%a_%d_%B_%Y")
    for name in set(flist):
        if os.path.isfile(name):
            dest = os.path.join(trashdir, f"{date}_{os.path.basename(name)}")
            move(name, dest)


class LogOut(wx.Panel):
    """
    Displays a text control for output logging, a progress bar,
    and progressive percentage labels during long processing tasks.
    """

    MSG_done = "[Videomass]: SUCCESS !"
    MSG_failed = "[Videomass]: FAILED !"
    MSG_logread = _(
        "For details, please read the log file by clicking "
        'the "Current Log" button at the bottom, if available, '
        "or consult the complete activity logs now (Ctrl+L)."
    )
    MSG_stop = "[Videomass]: STOP command received."
    MSG_taskfailed = _("Sorry, all task failed !")
    MSG_fatalerror = _("The process was stopped due to a fatal error.")
    MSG_interrupted = _("Interrupted Process !")
    MSG_completed = _("Successfully completed !")
    MSG_unfinished = _("Not everything was successful.")

    def __init__(self, parent: wx.Window, state: AppState):
        """
        In the `previous` attribute is stored an ID string used to
        recover the previous panel from which the process is started.
        The `logname` attribute is the ``name_of_panel.log`` file in
        which log messages will be written.

        """
        super().__init__(parent=parent)
        self.appdata = wx.GetApp().appset
        self.state = state
        self.thread_type = None  # the instantiated thread
        self.with_eta = True  # create estimated time of arrival (ETA)
        self.abort = False  # if True set to abort current process
        self.error = False  # if True, all the tasks was failed
        self.previous = None  # panel name from which it starts
        self.logfile = None  # log pathname, None otherwise
        self.result = []  # result of the final process
        self.count = 0  # keeps track of the counts (see `update_count`)
        self.clr = self.appdata["colorscheme"]

        infolbl = _("Encoding Status")
        lbl = wx.StaticText(self, label=infolbl)
        if self.appdata["ostype"] != "Darwin":
            lbl.SetLabelMarkup(f"<b>{infolbl}</b>")

        self.btn_viewlog = wx.Button(self, wx.ID_ANY, _("Current Log"))
        self.btn_viewlog.Disable()
        self.txtout = wx.TextCtrl(
            self,
            wx.ID_ANY,
            "",
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2,
        )
        self.barprog = wx.Gauge(self, wx.ID_ANY, range=0)
        self.labprog = wx.StaticText(self, label="")
        self.labffmpeg = wx.StaticText(self, label="")

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add((0, 10))
        sizer.Add(lbl, 0, wx.ALL, 5)
        sizer.Add(self.txtout, 1, wx.EXPAND | wx.ALL, 5)
        sizer.Add(self.btn_viewlog, 0, wx.ALL, 5)
        sizer.Add(self.barprog, 0, wx.EXPAND | wx.ALL, 5)
        sizer.Add(self.labprog, 0, wx.ALL, 5)
        sizer.Add(self.labffmpeg, 0, wx.ALL, 5)
        sizer.Add(
            wx.StaticLine(self, wx.ID_ANY, style=wx.LI_HORIZONTAL),
            0,
            wx.ALL | wx.EXPAND,
            5,
        )

        self.txtout.SetBackgroundColour(self.clr["BACKGRD"])
        self.SetSizerAndFit(sizer)

        self.Bind(wx.EVT_BUTTON, self.view_log, self.btn_viewlog)

        pub.subscribe(self.append_messages, "NOTIFICATIONS_MSG_EVT")
        pub.subscribe(self.update_display, "UPDATE_EVT")
        pub.subscribe(self.update_count, "COUNT_EVT")
        pub.subscribe(self.end_proc, "END_EVT")

    def view_log(self, event):
        """
        Opens the log file corresponding to the last executed process.
        """
        if self.logfile:
            fname = str(self.logfile)
            if os.path.isfile(fname):
                io_tools.openpath(fname)

    def topic_thread(self, args, data, previous="View", mode="w"):
        """
        This method is resposible to create the Thread instance.
        mode="w" write or "a" append
        """
        self.previous = previous  # stores the panel id string
        if args[0] == "View":
            return

        self.txtout.Clear()
        self.labprog.SetLabel("")
        self.labffmpeg.SetLabel("")
        self.btn_viewlog.Disable()

        self.logfile = make_log_template(args[1], self.appdata["logdir"], mode)
        if args[0] in (
            "One pass",
            "Two pass",
            "Two pass EBU",
            "Two pass VIDSTAB",
            "Queue Processing",
        ):
            self.thread_type = FFmpeg(self.logfile, data)
            self.thread_type.start()
        elif args[0] == "video_to_sequence":
            self.with_eta = False
            self.thread_type = PicturesFromVideo(self.logfile, **data)
            self.thread_type.start()
        elif args[0] == "sequence_to_video":
            self.with_eta = False
            self.thread_type = SlideshowMaker(self.logfile, **data)
            self.thread_type.start()
        elif args[0] == "concat_demuxer":
            self.with_eta = False
            self.thread_type = ConcatDemuxer(self.logfile, **data)
            self.thread_type.start()
        elif args[0] == "audio_cue":
            self.with_eta = False
            self.thread_type = CueSplitterThread(self.logfile, **data)
            self.thread_type.start()

    def append_messages(self, msg, output):
        """
        Receive message from thread by pubsub NOTIFICATIONS_MSG_EVT protocol.
        Add brief informative messages regarding the status of processes.
        """
        if msg == "STOP":
            self.txtout.SetDefaultStyle(wx.TextAttr(self.clr["ABORT"]))
            self.txtout.AppendText(f"\n{LogOut.MSG_stop}")
            pub.sendMessage("UPDATE_STATUSBAR", msg=_("...Interrupted"), bcolor=None)
            self.result.append("failed")
        elif msg in ("ERROR", "FAILED"):
            self.txtout.SetDefaultStyle(wx.TextAttr(self.clr["ERR1"]))
            self.txtout.AppendText(f"\n{LogOut.MSG_failed}")
            self.txtout.SetDefaultStyle(wx.TextAttr(self.clr["DEBUG"]))
            self.txtout.AppendText(f"\n{LogOut.MSG_logread}\n")
            self.result.append("failed")
        elif msg == "INFO":
            self.txtout.SetDefaultStyle(wx.TextAttr(self.clr["INFO"]))
            self.txtout.AppendText(output)

    def update_display(self, output, duration, status):
        """
        Receive message from thread by pubsub UPDATE_EVT protocol.
        The received 'output' is parsed for calculate the bar
        progress value, percentage label and errors management.
        This method can be used even for non-loop threads.
        """
        if status != 0 or "time=" not in output:
            return

        pairs = re.findall(r"(\w+)=\s*([^\s]+)", output)
        data = dict(pairs)

        t_str = data.get("time")
        if not t_str:
            return

        try:
            msec = time_to_integer(t_str)
        except (ValueError, IndexError):
            return

        if msec > duration:
            self.barprog.SetValue(duration)
        elif msec > 0:
            self.barprog.SetValue(msec)

        percentage = round((msec / duration) * 100 if duration != 0 else 100)
        ffprog = [f"{k}: {v}" for k, v in data.items()]

        eta = ""
        if self.with_eta:
            speed_str = data.get("speed", "N/A").replace("x", "").strip()
            if speed_str in ("N/A", "0") or "N/A" in speed_str or not speed_str:
                eta = "   ETA: N/A"
            else:
                try:
                    speed_float = float(speed_str)
                    if speed_float > 0:
                        rem = (duration - msec) / speed_float
                        eta = f"   ETA: {integer_to_time(round(rem))}"
                    else:
                        eta = "   ETA: N/A"
                except ValueError:
                    eta = "   ETA: N/A"

        self.labprog.SetLabel(f"Processing: {int(percentage)}% {eta}")
        self.labffmpeg.SetLabel(" | ".join(ffprog))

    def update_count(self, count, duration, end):
        """
        Receive messages from file count, loop or non-loop thread.
        """
        if end == "DONE":
            self.txtout.SetDefaultStyle(wx.TextAttr(self.clr["SUCCESS"]))
            self.txtout.AppendText(f"\n{LogOut.MSG_done}")
            if self.with_eta:
                newlab = self.labprog.GetLabel().split()
                if "Processing:" in newlab:
                    newlab[1] = "100%   "
                if "ETA:" in newlab:
                    newlab[3] = "00:00:00.000"
                self.labprog.SetLabel(" ".join(newlab))
            else:
                self.labprog.SetLabel("Processing: 100%")
            return

        if end == "ERROR":
            self.txtout.SetDefaultStyle(wx.TextAttr(self.clr["ERR1"]))
            self.txtout.AppendText(f"\nERROR: {count}\n")
            self.error = True
        else:  # starts to process a new file
            self.barprog.SetRange(duration)
            self.barprog.SetValue(0)
            self.txtout.SetDefaultStyle(wx.TextAttr(self.clr["TXT3"]))
            self.txtout.AppendText(f"\n{count}\n")
        self.count += 1

    def end_proc(self, filetotrash):
        """At the process end."""
        if self.error:
            self.txtout.SetDefaultStyle(wx.TextAttr(self.clr["TXT0"]))
            self.txtout.AppendText(f"{LogOut.MSG_fatalerror}")
            notification_area(_("Fatal Error !"), LogOut.MSG_fatalerror, wx.ICON_ERROR)
        elif self.abort:
            self.txtout.SetDefaultStyle(wx.TextAttr(self.clr["ABORT"]))
            self.txtout.AppendText(f"\n{LogOut.MSG_interrupted}\n")
        else:
            if not self.result:
                endmsg = LogOut.MSG_completed
                self.txtout.SetDefaultStyle(wx.TextAttr(self.clr["TXT0"]))
                notification_area(
                    endmsg,
                    _("Get your files at the destination you specified"),
                    wx.ICON_INFORMATION,
                )
                if self.logfile and os.path.basename(str(self.logfile)) == "Queue Processing.log":
                    pub.sendMessage("QUEUE PROCESS SUCCESSFULLY", msg="Done")
            else:
                if len(self.result) == self.count:
                    endmsg = LogOut.MSG_taskfailed
                    color = self.clr["FAILED"]
                else:
                    endmsg = LogOut.MSG_unfinished
                    color = self.clr["WARN"]

                self.txtout.SetDefaultStyle(wx.TextAttr(color))
                notification_area(
                    endmsg,
                    _("For more details please read the Current Log."),
                    wx.ICON_ERROR,
                )

            pub.sendMessage("UPDATE_STATUSBAR", msg=_("...Finished"), bcolor=None)
            self.txtout.AppendText(f"\n{endmsg}\n")
            self.barprog.SetValue(0)

            if filetotrash and self.state.movetotrash:
                delete_file_source(filetotrash, self.appdata["trashdir_loc"])

        self.txtout.AppendText("\n")
        self.reset_all()
        pub.sendMessage("PROCESS TERMINATED", msg="Terminated")

    def on_stop(self):
        """
        The user change idea and was stop process
        """
        self.thread_type.stop()
        self.abort = True

    def reset_all(self):
        """
        Reset to default at any process terminated
        """
        self.thread_type = None
        self.abort = False
        self.error = False
        self.result.clear()
        self.count = 0
        self.with_eta = True
        self.btn_viewlog.Enable()
