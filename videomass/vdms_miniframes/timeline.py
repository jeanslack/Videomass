# -*- coding: UTF-8 -*-
"""
Name: timeline.py
Purpose: Time trimming settings
Compatibility: Python >= 3.11, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.10.2026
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

import hashlib
import os
from collections.abc import Callable

import wx
from pubsub import pub

from videomass.vdms_io.io_tools import generic_operation_process
from videomass.vdms_main import theme
from videomass.vdms_main.state import AppState
from videomass.vdms_threads.ffplay_file import FilePlay, FilePlayWithprogress
from videomass.vdms_utils.get_bmpfromsvg import get_bmp
from videomass.vdms_utils.media_stream_utils import extract_audio_streams
from videomass.vdms_utils.utils import (
    integer_to_time,
    split_args,
    time_to_integer,
)
from videomass.vdms_utils.widget_utils import NormalTransientPopup


def _build_palette(appset: dict) -> dict:
    """Return theme-aware colors for the timeline ruler and waveform."""
    cscheme = appset["colorscheme"]
    icontheme = appset["icon_color_theme"]

    base = {
        "YELLOW": theme.YELLOW,
        "BLACK": theme.BLACK,
        "ORANGE": theme.ORANGE,
        "RULER_BKGRD": cscheme["BACKGRD"],
        "DELIMITER_COLOR": "#00F5D4",
        "SELECTION_INVALID": (255, 38, 38, 110),
        "TEXT_INVALID": "#FFD700",
    }

    if icontheme in ("Default", "Black and White"):
        if appset["IS_DARK_THEME"]:
            base.update(
                COLORWAVE="0xFB923C@0.50",
                SELECTION=(0, 245, 212, 55),
                DURATION_RESET="#A7AEAE",
                DURATION_START="#E6FFFC",
                TEXT_PEN_COLOR="#E6FFFC",
            )
        else:
            base.update(
                COLORWAVE="0xB45309@0.40",
                SELECTION=(0, 245, 212, 40),
                DURATION_RESET=cscheme["TXT1"],
                DURATION_START=cscheme["TXT3"],
                TEXT_PEN_COLOR=cscheme["TXT0"],
            )
    elif icontheme == "Windows dark theme":
        base.update(
            COLORWAVE="0x0A192F@0.55",
            SELECTION=(0, 245, 212, 40),
            DURATION_RESET=cscheme["TXT3"],
            DURATION_START=cscheme["SUCCESS"],
            TEXT_PEN_COLOR=cscheme["TXT0"],
        )
    elif icontheme == "Ubuntu Aubergine":
        base.update(
            COLORWAVE="0xFDA4AF@0.50",
            SELECTION=(0, 245, 212, 55),
            DURATION_RESET="#A7AEAE",
            DURATION_START="#E6FFFC",
            TEXT_PEN_COLOR="#E6FFFC",
        )
    else:
        base.update(
            COLORWAVE="0xB45309@0.40",
            SELECTION=(0, 245, 212, 40),
            DURATION_RESET=cscheme["TXT1"],
            DURATION_START=cscheme["TXT3"],
            TEXT_PEN_COLOR=cscheme["TXT0"],
        )

    return base


class Time_Selector(wx.Dialog):
    """
    fine-tune segments duration
    """

    def __init__(self, parent, clockstr, mode):
        """
        When this dialog is called, the values already set
        in the timeline panel are reproduced exactly here.
        """
        wx.Dialog.__init__(self, parent, -1, style=wx.DEFAULT_DIALOG_STYLE)
        sizer_base = wx.BoxSizer(wx.VERTICAL)
        caption = "No caption"
        if mode == "start":
            caption = _("Start point adjustment")
        elif mode == "duration":
            caption = _("End point adjustment")
        boxs = wx.StaticBox(self, wx.ID_ANY, "HH:MM:SS.ms")
        staticbox1 = wx.StaticBoxSizer(boxs, wx.VERTICAL)
        boxsiz1 = wx.BoxSizer(wx.HORIZONTAL)
        staticbox1.Add(boxsiz1, 0, wx.ALL | wx.ALIGN_CENTER, 0)
        sizer_base.Add(staticbox1, 0, wx.ALL | wx.EXPAND, 5)

        self.box_hour = wx.SpinCtrl(
            boxs,
            wx.ID_ANY,
            value=f"{clockstr[0:2]}",
            min=0,
            max=23,
            style=wx.SP_ARROW_KEYS,
        )

        boxsiz1.Add(self.box_hour, 0, wx.ALL | wx.ALIGN_CENTER, 5)
        lab1 = wx.StaticText(boxs, wx.ID_ANY, (":"))
        lab1.SetFont(wx.Font(10, wx.DEFAULT, wx.NORMAL, wx.BOLD, 0, ""))
        boxsiz1.Add(lab1, 0, wx.ALIGN_CENTER, 5)

        self.box_min = wx.SpinCtrl(
            boxs,
            wx.ID_ANY,
            value=f"{clockstr[3:5]}",
            min=0,
            max=59,
            style=wx.SP_ARROW_KEYS,
        )

        boxsiz1.Add(self.box_min, 0, wx.ALL | wx.ALIGN_CENTER, 5)
        lab2 = wx.StaticText(boxs, wx.ID_ANY, (":"))
        lab2.SetFont(wx.Font(10, wx.DEFAULT, wx.NORMAL, wx.BOLD, 0, ""))
        boxsiz1.Add(lab2, 0, wx.ALIGN_CENTER, 5)

        self.box_sec = wx.SpinCtrl(
            boxs,
            wx.ID_ANY,
            value=f"{clockstr[6:8]}",
            min=0,
            max=59,
            style=wx.SP_ARROW_KEYS,
        )

        boxsiz1.Add(self.box_sec, 0, wx.ALL | wx.ALIGN_CENTER, 5)
        lab3 = wx.StaticText(boxs, wx.ID_ANY, ("."))
        lab3.SetFont(wx.Font(10, wx.DEFAULT, wx.NORMAL, wx.BOLD, 0, ""))
        boxsiz1.Add(lab3, 0, wx.ALIGN_CENTER, 5)

        self.box_mills = wx.SpinCtrl(
            boxs,
            wx.ID_ANY,
            value=f"{clockstr[9:12]}",
            min=000,
            max=999,
            style=wx.SP_ARROW_KEYS,
        )
        boxsiz1.Add(self.box_mills, 0, wx.ALL | wx.ALIGN_CENTER, 5)
        # confirm buttons:
        gridexit = wx.BoxSizer(wx.HORIZONTAL)
        btn_close = wx.Button(self, wx.ID_CANCEL, "")
        gridexit.Add(btn_close, 0, wx.ALL, 5)
        btn_ok = wx.Button(self, wx.ID_OK, "")
        gridexit.Add(btn_ok, 0, wx.ALL, 5)
        sizer_base.Add(gridexit, 0, wx.ALL | wx.ALIGN_RIGHT | wx.RIGHT, 0)

        self.SetSizer(sizer_base)
        sizer_base.Fit(self)
        self.Layout()

        # ----------------------Properties ----------------------#

        self.SetTitle(caption)
        self.box_hour.SetToolTip(_("Hours"))
        self.box_min.SetToolTip(_("Minutes"))
        self.box_sec.SetToolTip(_("Seconds"))
        self.box_mills.SetToolTip(_("Milliseconds"))

        # ----------------------Binding (EVT)----------------------#
        self.Bind(wx.EVT_BUTTON, self.on_close, btn_close)
        self.Bind(wx.EVT_BUTTON, self.on_ok, btn_ok)

    # ----------------------Event handler (callback)----------------------#

    def on_close(self, event):
        """
        Close this dialog without saving anything
        """
        event.Skip()  # need if destroy from parent

    # ------------------------------------------------------------------#

    def on_ok(self, event):
        """
        Confirm event
        """
        event.Skip()

    # ------------------------------------------------------------------#

    def getvalue(self):
        """
        This method return values via the getvalue() interface
        from the caller.
        """
        val = (
            f"{str(self.box_hour.GetValue()).zfill(2)}:"
            f"{str(self.box_min.GetValue()).zfill(2)}:"
            f"{str(self.box_sec.GetValue()).zfill(2)}."
            f"{str(self.box_mills.GetValue()).zfill(3)}"
        )
        return val, time_to_integer(val)


class Float_TL(wx.MiniFrame):
    """
    A floating ruler bar for trimming and slicing time segments
    from media duration.
    """

    RW = 900  # ruler width
    RM = 0  # ruler margin
    PW = 906  # panel width
    PH = 80  # panel height

    def __init__(
        self,
        parent: wx.Window,
        state: AppState,
        get_preview_args: Callable[[], list | None] | None = None,
    ):
        """
        self.pix: scale pixels to milliseconds
        self.milliseconds: int(milliseconds)
        duration: see self.state.duration
        self.bar_w: END point value in pixel
        self.bar_x: START point value in pixel

        """
        super().__init__(
            parent,
            -1,
            style=wx.CAPTION | wx.CLOSE_BOX | wx.SYSTEM_MENU | wx.FRAME_FLOAT_ON_PARENT | wx.RESIZE_BORDER,
        )
        app = wx.GetApp()
        self.appdata = app.appset
        self.icons = app.iconset
        self.state = state
        self._get_preview_args = get_preview_args
        self.palette = _build_palette(self.appdata)

        self.tmproot = os.path.join(self.appdata["cachedir"], "tmp", "Waveforms")
        self.tmpsrc = os.path.join(self.tmproot, "tmpsrc")
        os.makedirs(self.tmpsrc, mode=0o777, exist_ok=True)

        bmp_reset = get_bmp(self.icons["clear"], (16, 16))
        bmp_tstart = get_bmp(self.icons["start_time"], (16, 16))
        bmp_tend = get_bmp(self.icons["end_time"], (16, 16))
        bmp_wave = get_bmp(self.icons["waveform"], (16, 16))
        self.bmp_play = get_bmp(self.icons["playback"], (16, 16))
        self.bmp_stop = get_bmp(self.icons["playstop"], (16, 16))

        self.overalltime = "00:00:00.000"
        self.milliseconds = 86399999  # 23:59:59:999
        self.clock_start = "00:00:00.000"  # seek position
        self.clock_end = "00:00:00.000"
        self.mills_end = 0  # end point in milliseconds
        self.mills_start = 0  # stat point in milliseconds
        self.pix = self.RW / self.milliseconds  # scale factor
        self.bar_w = 0  # End point value in pixel
        self.bar_x = 0  # Start point value in pixel
        self.pointpx = [0, 0]  # mouse points (see on_move(), on_leftdown())
        self.sourcedur = _("No source duration:")
        self.filename = None  # selected filename on file list
        self.frame = None  # waveform image located on cache dir
        self.invalidselection = False  # booleaan reference
        self.playpoint = None  # `x` point pixel representation or None
        self.playback = None  # playback thread
        self.intindx = ""  # real int index for audio stream
        self.wave_indx = ""  # audio stream index string for waveform cmd

        self._build_ui(bmp_reset, bmp_tstart, bmp_tend, bmp_wave)
        self._bind_events()

        self.set_ui_ctrl(state=False)
        self.panelruler.Refresh()

        pub.subscribe(self.on_audio_index, "TIMELINE_AUDIO_INDEX")
        pub.subscribe(self.set_values, "RESET_ON_CHANGED_LIST")
        pub.subscribe(self.update_counter_thread, "UPDATE_PLAY_COUNTER")
        pub.subscribe(self.end_playback_thread, "END_PLAY")

    def _build_ui(self, bmp_reset, bmp_tstart, bmp_tend, bmp_wave):
        """Populate the widgets"""

        self.panelbase = wx.Panel(self, wx.ID_ANY, style=wx.TAB_TRAVERSAL | wx.BORDER_THEME)
        sizer_base = wx.BoxSizer(wx.VERTICAL)
        self.panelruler = wx.Panel(
            self.panelbase,
            wx.ID_ANY,
            size=(self.PW, self.PH),
            style=wx.BORDER_SUNKEN,
        )
        sizer_base.Add(self.panelruler, 0, wx.ALL | wx.CENTRE, 2)

        sizer_btns = wx.BoxSizer(wx.HORIZONTAL)
        sizer_base.Add(sizer_btns, 0, wx.ALL | wx.CENTRE, 8)

        self.btn_play = wx.Button(self.panelbase, wx.ID_ANY, "", size=(40, -1))
        self.btn_play.SetBitmap(self.bmp_play, wx.LEFT)
        sizer_btns.Add(self.btn_play, 0, wx.RIGHT | wx.CENTRE, 20)

        self.counterplay = wx.StaticText(self.panelbase, wx.ID_ANY, "00:00:00.000")
        self.counterplay.SetFont(wx.Font(12, wx.DEFAULT, wx.NORMAL, wx.BOLD, 0, ""))
        sizer_btns.Add(
            self.counterplay,
            0,
            wx.RIGHT | wx.ALIGN_CENTRE_VERTICAL | wx.ALIGN_CENTRE_HORIZONTAL,
            20,
        )

        self.btn_tstart = wx.Button(self.panelbase, wx.ID_ANY, "", size=(40, -1))
        self.btn_tstart.SetBitmap(bmp_tstart, wx.LEFT)
        sizer_btns.Add(self.btn_tstart, 0, wx.CENTRE, 5)

        self.btn_reset = wx.Button(self.panelbase, wx.ID_ANY, "", size=(40, -1))
        self.btn_reset.SetBitmap(bmp_reset, wx.LEFT)
        sizer_btns.Add(self.btn_reset, 0, wx.LEFT | wx.CENTRE, 5)

        self.btn_tend = wx.Button(self.panelbase, wx.ID_ANY, "", size=(40, -1))
        self.btn_tend.SetBitmap(bmp_tend, wx.LEFT)
        sizer_btns.Add(self.btn_tend, 0, wx.LEFT | wx.CENTRE, 5)

        self.btn_wave = wx.ToggleButton(self.panelbase, wx.ID_ANY, _("Wave"), size=(-1, -1))
        self.btn_wave.SetBitmap(bmp_wave, wx.LEFT)
        sizer_btns.Add(self.btn_wave, 0, wx.LEFT | wx.CENTRE, 20)

        self.btn_quicktip = wx.Button(self.panelbase, wx.ID_ANY, _("?"), size=(40, -1))
        font = self.btn_quicktip.GetFont()
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        self.btn_quicktip.SetFont(font)
        self.btn_quicktip.SetForegroundColour(wx.Colour(self.appdata["colorscheme"]["INFO"]))
        sizer_btns.Add(self.btn_quicktip, 0, wx.LEFT | wx.CENTRE, 20)

        self.panelruler.SetBackgroundColour(wx.Colour(self.palette["RULER_BKGRD"]))
        self.panelruler.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        if self.appdata["ostype"] == "Windows":
            self.panelruler.SetDoubleBuffered(True)

        self.SetTitle("Timeline Editor")
        icon = wx.Icon()
        icon.CopyFromBitmap(wx.Bitmap(self.icons["videomass"], wx.BITMAP_TYPE_ANY))
        self.SetIcon(icon)

        self.sb = self.CreateStatusBar(1)
        msg = _("{0} {1}  |  Segment Duration: {2}").format(self.sourcedur, self.overalltime, "00:00:00.000")
        self.statusbar_msg(msg, None)

        self.panelbase.SetSizer(sizer_base)
        sizer_base.Fit(self)
        self.Layout()

        self.SetMinSize((920, 190))
        self.SetSize(tuple(self.appdata["timeline_window_size"]))
        self.Move(tuple(self.appdata["timeline_window_pos"]))
        wx.CallAfter(self._restore_geometry)

        font_sizes = {"Linux": 9, "Windows": 10, "Darwin": 12}
        fsize = font_sizes.get(self.appdata["ostype"], 10)
        self.font_med = wx.Font(fsize, wx.DEFAULT, wx.NORMAL, wx.BOLD)

        self.btn_tend.SetToolTip(_("End adjustment"))
        self.btn_tstart.SetToolTip(_("Start adjustment"))
        self.btn_wave.SetToolTip(_("Toggles the display of the audio waveform in the background ruler"))
        self.btn_reset.SetToolTip(_("Reset segment on timeline"))
        self.btn_quicktip.SetToolTip(_("Timeline Editor Usage"))
        self.btn_play.SetToolTip(_("Play/Stop segment"))

    def _bind_events(self):
        """The binding event on timeline"""
        self.Bind(wx.EVT_TOGGLEBUTTON, self.on_load_waveform, self.btn_wave)
        self.Bind(
            wx.EVT_BUTTON,
            lambda event: self.on_set_pos(event, mode="duration"),
            self.btn_tend,
        )
        self.Bind(
            wx.EVT_BUTTON,
            lambda event: self.on_set_pos(event, mode="start"),
            self.btn_tstart,
        )
        self.Bind(wx.EVT_BUTTON, self.on_trim_time_reset, self.btn_reset)
        self.Bind(wx.EVT_BUTTON, self.on_help, self.btn_quicktip)
        self.Bind(wx.EVT_BUTTON, self.on_play_segment, self.btn_play)
        self.panelruler.Bind(wx.EVT_PAINT, self.OnPaint)
        self.panelruler.Bind(wx.EVT_LEFT_DOWN, self.on_leftdown)
        self.panelruler.Bind(wx.EVT_LEFT_UP, self.on_leftup)
        self.panelruler.Bind(wx.EVT_LEFT_DCLICK, self.on_set_pos)
        self.panelruler.Bind(wx.EVT_MOTION, self.on_move)
        self.Bind(wx.EVT_CLOSE, self.on_close)

    def _restore_geometry(self):
        """
        Workaround to correctly restore the last position.
        """
        if not self or not self.IsShown():
            return
        x, y = self.appdata["timeline_window_pos"]
        w, h = self.appdata["timeline_window_size"]
        self.SetRect((max(0, x), max(0, y), w, h))

    def set_ui_ctrl(self, state=True):
        """
        Enable or disable the graphical user interface controls.
        Accepts True to enable or False to disable the widgets.
        """
        # Lista dei widget da aggiornare in blocco
        widgets = [
            self.btn_play,
            self.btn_wave,
            self.btn_tstart,
            self.btn_reset,
            self.btn_tend,
            self.panelruler,
        ]
        if self.playback is not None and self.playback.is_alive():
            widgets.pop(0)

        for widget in widgets:
            widget.Enable(state)

    def file_selection(self):
        """
        Defines the selected file as filename. Returns an object
        of type list [int(index)), (str('selected file name')].
        Returns None type if no file is selected.
        """
        if not self.state.filedropselected:
            wx.MessageBox(
                _("Have to select an item in the file list first"),
                "Videomass",
                wx.ICON_INFORMATION,
                self,
            )
            return None
        self.filename = self.state.filedropselected
        return (self.state.file_src.index(self.filename), self.filename)

    def make_frame_from_file(self):
        """
        This method is responsible for making available
        an audio waveform frame from a selected file.
        Return None on success, error string or 'STOP' otherwise

        Update: To save on FFmpeg processes and speed up loading tasks,
        the last modification timestamp (mtime) and file size have been
        added to the names of the generated frames; this ensures that
        the cache is automatically regenerated if the file is overwritten
        or modified.
        """
        name = os.path.splitext(os.path.basename(self.filename))[0][:30]
        stat = os.stat(self.filename)
        colorwave = self.palette["COLORWAVE"]
        raw_key = f"{self.filename}_{stat.st_size}_{stat.st_mtime_ns}_{self.wave_indx}_{colorwave}"
        short_hash = hashlib.blake2b(raw_key.encode(), digest_size=8).hexdigest()
        self.frame = os.path.join(self.tmpsrc, f"{name}-{short_hash}.png")

        if os.path.exists(self.frame):
            return None

        filtercomplex = (
            f"{self.wave_indx}"
            f"aformat=channel_layouts=mono,compand,showwavespic=s="
            f"{self.RW + 10}x{self.PH}:colors={colorwave}:"
            f"split_channels=1:draw=full:filter=peak"
        )
        args = [
            self.appdata["ffmpeg_cmd"],
            *split_args(self.appdata["ffmpeg-default-args"]),
            *split_args(self.appdata["ffmpeg_loglev"]),
            "-i",
            self.filename,
            "-filter_complex",
            filtercomplex,
            *split_args("-update 1"),
            *split_args("-frames:v 1"),
            self.frame,
        ]
        return generic_operation_process(
            args,
            editor="Timeline Waveform",
            msg=_("Please wait...\nLoading waveform."),
            parent=self.GetParent(),
        )

    def get_audio_stream(self, fileselect):
        """
        Given a selected media file (object of type `file_selection()`),
        returns the list of audio stream dicts if present, otherwise None.
        """
        isaudio = extract_audio_streams(self.state.data_files[fileselect[0]])
        return isaudio if isaudio else None

    def stop_playback(self):
        """
        Extension of the btn_play event when the user clicks
        the button to stop playback.
        """
        if self.playback is not None:
            self.playback.stop(self.playback.__class__.__name__)
        self.playback = None
        self.end_playback_thread()

    def on_audio_index(self, event, dataindex):
        """
        Set a specific index from audio streams. Validates the index against
        the selected file and resets any active waveform.
        See: <http://ffmpeg.org/ffmpeg.html#Advanced-options>
        """
        self.intindx = dataindex
        self.wave_indx = "" if dataindex == 0 else f"[0:a:{dataindex - 1}]"

        # delete waveform if activated
        if self.btn_wave.GetValue():
            self.btn_wave.SetValue(False)
            self.on_load_waveform(event)

        # stop playback
        if self.playback is not None and self.playback.is_alive():
            self.stop_playback()

    def on_play_segment(self, event):
        """
        Button play event. Plays a segment of a selected file.
        IMPORTANT: To make this effective, set ffplay's loglevel
        args to info: `-loglevel info.
        """
        # if FilePlay.is_playing():
        #     self.btn_play.Disable()
        #
        fselect = self.file_selection()
        if not fselect or not self._get_preview_args:
            return

        args = self._get_preview_args()
        if not args:
            return

        if self.invalidselection:
            wx.MessageBox(
                _("Invalid segment selection!\n«End» cursor must be moved to the right side of the «Start» cursor."),
                "Videomass",
                wx.ICON_WARNING,
                self,
            )
            return

        if self.playback is not None and self.playback.is_alive():
            self.stop_playback()
            return

        self.btn_play.SetBitmap(self.bmp_stop)

        try:
            with open(fselect[1], encoding="utf-8"):
                if not self.state.autoexit:
                    self.playback = FilePlay(self.GetParent(), args)
                else:
                    self.playback = FilePlayWithprogress(self.GetParent(), args)
                self.playback.start()
        except OSError:
            wx.MessageBox(
                _("Invalid or unsupported file:\n'{}'").format(fselect[1]),
                "Videomass",
                wx.ICON_ERROR,
                self,
            )
            return

        self.set_ui_ctrl(False)
        self.playpoint = round(self.bar_x)

    def update_counter_thread(self, output, status):
        """
        Updates the counter, sets self.playpoint taking into account the
        slice/segment offset, and requests thread-safe redraw.

        This method uses pub/sub protocol subscribing "UPDATE_PLAY_COUNTER"
        message. It is called by `FilePlayWithprogress` class thread to update
        the output lines of the ffplay stderr (see `on_play_segment` def).

        """
        if status or not output:
            # Set the timeline to be disabled while playing the file
            return

        clean_line = output.strip()
        # Check the diagnostic line from ffplay's actual counter
        if not clean_line or not any(x in clean_line for x in ("A-V:", "M-A:", "aq=", "vq=")):
            return
        # exclude lines unrelated to the number of seconds
        line_parts = clean_line.split()
        if not line_parts:
            return

        try:
            if line_parts[0] == "nan":
                return
            # Extracts the current milliseconds from the ffplay output
            timemils = float(line_parts[0]) * 1000
            # Update the visual text counter
            wx.CallAfter(self.counterplay.SetLabel, integer_to_time(round(timemils)))
            # Limiti effettivi: segmento selezionato oppure intero file
            has_selection = bool(self.state.time_seq)
            start_ms = self.mills_start if has_selection else 0
            end_ms = self.mills_end if has_selection else self.milliseconds
            start_px = round(self.bar_x) if has_selection else 0
            end_px = round(self.bar_w) if has_selection else round(self.RW)

            # Checks whether playback is still in the "previous keyframe"
            # phase before the actual slice start.
            if timemils < start_ms:
                pixpos = start_px
            # Check whether the end of the set slice/file has been exceeded
            elif timemils > end_ms:
                pixpos = end_px
            # when the video is at the very beginning
            elif timemils == 0:
                pixpos = 0
            else:
                pixpos = round(self.pix / (self.RW / timemils) * self.RW)

            def safe_ui_update(px):
                """
                Safe graphical update on the main thread.
                Update the variable read by OnPaint and redraw.
                """
                self.playpoint = px
                self.panelruler.Refresh()

            wx.CallAfter(safe_ui_update, pixpos)

        except (ValueError, IndexError, ZeroDivisionError):
            wx.CallAfter(self.counterplay.SetLabel, "N/A")

    def end_playback_thread(self):
        """
        This method uses pub/sub protocol subscribing "END_PLAY" message.
        It is called by `BaseFilePlay` class thread to indicate the end
        of the thread.
        """

        def reset_gui():
            # Enables cmponents of the timeline
            self.set_ui_ctrl(True)
            self.btn_play.SetBitmap(self.bmp_play)
            # Move the cursor back to the beginning of the segment (bar_x)
            self.playpoint = round(self.bar_x)
            self.panelruler.Refresh()

        # Dispatch execution to the main GUI thread to avoid freezing on Windows
        wx.CallAfter(reset_gui)

    def on_load_waveform(self, event):
        """
        Event on toggle waveform button
        """
        if self.btn_wave.GetValue():
            selected = self.file_selection()
            if not selected:
                self.btn_wave.SetValue(False)
                return

            if not self.get_audio_stream(selected):
                wx.MessageBox(
                    _(
                        'Unable to create waveform.\nThe selected source file does not contain any audio streams:\n"{}"'
                    ).format(selected[1]),
                    "Videomass",
                    wx.ICON_INFORMATION,
                    self,
                )
                self.btn_wave.SetValue(False)
                return

            if self.make_frame_from_file():
                self.btn_wave.SetValue(False)
                self.frame = None
        else:
            self.frame = None

        self.onRedraw()

    def on_help(self, event):
        """
        Event clicking on button Quick Tip.
        """
        msg = _(
            "The timeline editor allows you to trim slices of time on "
            "selected files.\nThe time format used to report durations "
            "is expressed in hours, minutes,\nseconds and milliseconds "
            "(HH:MM:SS.ms).\n\nThe «Start»/«End» duration values always "
            "refer to the initial position of\na overall duration. "
            "The overall duration of a file and the duration of a\n"
            "selected segment (including warnings) are displayed on the "
            "timeline\nstatus bar.\n\nPlease note that actions such as "
            "importing new files, selecting, deselecting,\ndeleting, and "
            "sorting items will reset the timeline to its default "
            "values.\n\nIf no source file, the duration values will be "
            "set to the default value\n(00:00:00.000) and all timeline "
            "controls will be disabled.\nThis behavior also applies when "
            "deselecting files."
        )
        win = NormalTransientPopup(self, wx.SIMPLE_BORDER, msg)
        btn = event.GetEventObject()
        win.Position(btn.ClientToScreen((0, 0)), (0, btn.GetSize()[1]))
        win.Popup()

    def on_trim_time_reset(self, event):
        """
        Reset all timeline values to default.
        """
        self.pix = self.RW / self.milliseconds
        self.bar_w = 0
        self.bar_x = 0
        self.mills_end = 0
        self.clock_end = "00:00:00.000"
        self.mills_start = 0
        self.clock_start = "00:00:00.000"
        msg = _("{0} {1}  |  Segment Duration: {2}").format(self.sourcedur, self.overalltime, "00:00:00.000")
        self.playpoint = None
        self.counterplay.SetLabel("00:00:00.000")
        self.statusbar_msg(msg, None)
        self.set_time_seq(False)
        self.onRedraw()

    def set_values(self, msg):
        """
        Any change to the file list in the drag panel reset
        timeline data. This method is called using pub/sub protocol
        subscribing "RESET_ON_CHANGED_LIST" by adding, selecting or
        removing imported files (see`filedrop.py`).
        """
        if self.playback is not None and self.playback.is_alive():
            self.stop_playback()
            # self.btn_play.SetBitmap(self.bmp_play)

        self.sourcedur = _("No source duration:")
        if msg is None:
            self.milliseconds = 86399999
            self.overalltime = "00:00:00.000"
            self.set_ui_ctrl(False)
        elif self.state.duration[msg] < 100:
            self.milliseconds = 40
            self.overalltime = "00:00:00.040"
            self.set_ui_ctrl(True)
        else:
            self.milliseconds = self.state.duration[msg]
            self.sourcedur = _("Source duration:")
            self.set_ui_ctrl(True)
            self.overalltime = integer_to_time(self.milliseconds)

        self.btn_wave.SetValue(False)
        self.frame = None
        self.wave_indx = ""
        self.intindx = ""
        self.on_trim_time_reset(None)

    def set_time_seq(self, isset=True):
        """
        Set state time_seq attr. This method sends messages to
        the subscriber using the pub/sub protocol whenever segments
        on the timeline are changed (see `AVConv.reset_on_timeline_change()`).
        """
        old_time_seq = self.state.time_seq

        if isset:
            dur = integer_to_time(self.mills_end - self.mills_start)
            new_time_seq = f"-ss {self.clock_start} -t {dur}"
        else:
            dur = "00:00:00.000"
            new_time_seq = ""

        msg = _("{0} {1}  |  Segment Duration: {2}").format(self.sourcedur, self.overalltime, dur)
        self.statusbar_msg(msg, None)

        if old_time_seq != new_time_seq:
            self.state.time_seq = new_time_seq
            pub.sendMessage("TIMELINE_TRIM_CHANGED")

    def set_coordinates(self):
        """
        Set data for x axis rectangle selection and
        call onRedraw.
        """
        if self.pointpx[1] > 30:
            self.bar_w = self.pointpx[0]
            self.mills_end = round(self.bar_w / self.pix)
            self.clock_end = integer_to_time(self.mills_end)
            self.onRedraw()
        elif self.pointpx[1] < 30:
            self.bar_x = self.pointpx[0]
            self.mills_start = round(self.bar_x / self.pix)
            self.clock_start = integer_to_time(self.mills_start)
            self.onRedraw()

    def on_leftdown(self, event):
        """
        Event on clicking the left mouse button
        """
        self.panelruler.SetCursor(wx.Cursor(wx.CURSOR_HAND))
        self.pointpx = event.GetPosition()
        if self.pointpx[0] >= self.RW or self.pointpx[0] <= 0:
            return
        self.set_coordinates()

    def on_leftup(self, event):
        """
        Event on releasing the left mouse button
        """
        self.panelruler.SetCursor(wx.Cursor(wx.CURSOR_ARROW))

        if self.bar_w == 0 and self.bar_x == 0:
            self.set_time_seq(isset=False)
            return

        if self.bar_w <= self.bar_x or self.mills_end > self.milliseconds or self.mills_start < 0:
            msg = _("WARNING: Invalid segment selection, out of range.")
            self.statusbar_msg(msg, self.palette["ORANGE"], self.palette["BLACK"])
            return

        self.set_time_seq(isset=True)

    def on_set_pos(self, event, mode=None):
        """
        Event on mouse double click right button.
        Note that pixpos variable is the KEY
        """
        if mode in ("duration", "start"):
            clock = self.clock_end if mode == "duration" else self.clock_start
        elif self.pointpx[1] > 30:
            clock, mode = self.clock_end, "duration"
        elif self.pointpx[1] < 30:
            clock, mode = self.clock_start, "start"
        else:
            return

        with Time_Selector(self, clock, mode) as selector:
            if selector.ShowModal() == wx.ID_OK:
                clock_val, ms_val = selector.getvalue()
                pixpos = self.pix / (self.RW / ms_val) * self.RW
                self.pointpx[0] = round(pixpos)
                if mode == "start":
                    self.bar_x = pixpos
                    self.mills_start = ms_val
                    self.clock_start = clock_val
                elif mode == "duration":
                    self.bar_w = pixpos
                    self.mills_end = ms_val
                    self.clock_end = clock_val

                self.onRedraw()
                self.on_leftup(None)

    def on_move(self, event):
        """
        Mouse event when moving it on the panel bar
        """
        if event.Dragging() and event.LeftIsDown():
            self.pointpx = event.GetPosition()
            if self.pointpx[1] > 30 and self.mills_end == self.milliseconds:
                return
            if self.pointpx[1] < 30 and self.mills_start == 0:
                return
            dur = integer_to_time(self.mills_end - self.mills_start)
            msg = _("{0} {1}  |  Segment Duration: {2}").format(self.sourcedur, self.overalltime, dur)
            self.statusbar_msg(msg, None)
            self.set_coordinates()

    def OnPaint(self, event):
        """
        A centralized, cross-platform graphics manager protected by
        double buffering. It unifies the `onRedraw` logic, the waveform
        display (background), and the real-time red cursor.
        """
        # Initialize the multi-platforms graphics context
        dc = wx.PaintDC(self.panelruler)
        if self.appdata["ostype"] != "Darwin":
            dc = wx.GCDC(dc)
        # Manual background handling to avoid artifacts with BG_STYLE_PAINT
        dc.SetBackground(wx.Brush(self.panelruler.GetBackgroundColour()))
        dc.Clear()
        # Waveform background, must be placed strictly BEFORE the indicators
        if self.frame:
            # try:
            bmp = wx.Image(self.frame, wx.BITMAP_TYPE_ANY).ConvertToBitmap()
            dc.DrawBitmap(bmp, 0, 0, True)
            # except Exception as err:
            # Prevents crashes if removed from the cache
            # pass
        # determination of the selection status and colors
        show_help_msg = False
        if self.bar_w == 0 and self.bar_x == 0:
            self.invalidselection = False
            selcolor = wx.Colour(*self.palette["SELECTION"])
            textcolor = wx.Colour(self.palette["DURATION_RESET"])
            show_help_msg = True
        elif self.bar_x >= self.bar_w or self.pointpx[0] > self.RW or self.pointpx[0] < 0:
            self.invalidselection = True
            selcolor = wx.Colour(*self.palette["SELECTION_INVALID"])
            textcolor = wx.Colour(self.palette["TEXT_INVALID"])
        else:
            self.invalidselection = False
            selcolor = wx.Colour(*self.palette["SELECTION"])
            textcolor = wx.Colour(self.palette["DURATION_START"])
        # design of indicators and notches
        self.text_time_indicator(dc, textcolor, selcolor)
        self.ruler_notches(dc)

        if show_help_msg:  # help text message
            msg = _(
                "Start by dragging the handles in the left corners or\n"
                "click the Start/End adjustment buttons for fine tuning."
            )
            dc.SetFont(self.font_med)
            dc.SetTextForeground(wx.Colour(self.palette["DURATION_START"]))
            dc.DrawText(msg, 310, 20)
        # real-time red cursor drawing
        if self.playpoint is not None:
            dc.SetBrush(wx.Brush(wx.RED, wx.BRUSHSTYLE_SOLID))
            dc.SetPen(wx.Pen(wx.RED))
            dc.DrawRectangle(round(self.playpoint), 0, 3, self.PH)

    def onRedraw(self, dc=None):
        """
        Legacy method retained for compatibility with mouse handlers.
        Requires safe redrawing of the panel.
        """
        self.panelruler.Refresh()

    def text_time_indicator(self, dc, textcolor, selcolor):
        """
        Make text indicator & drag handles next to the boundaries
        e.g start/duration delimiters.
        """
        delim_color = self.palette["DELIMITER_COLOR"]
        dc.SetPen(wx.Pen(delim_color, 1, wx.PENSTYLE_SOLID))
        bar_w, bar_x = round(self.bar_w), round(self.bar_x)
        dc.SetBrush(wx.Brush(selcolor, wx.BRUSHSTYLE_SOLID))
        dc.DrawRectangle(bar_x, -2, bar_w - bar_x, 85)

        dc.SetFont(self.font_med)
        dc.SetPen(wx.Pen(delim_color, 2, wx.PENSTYLE_SOLID))
        dc.SetBrush(wx.Brush(delim_color))
        # Make start txt
        txt1 = f"{_('Start')}  {self.clock_start}"
        dc.SetTextForeground(textcolor)
        w = dc.GetTextExtent(txt1)[0]
        if w > bar_x:
            dc.DrawText(txt1, bar_x + 3, 20)
            dc.DrawRectangle(bar_x, 1, 7, 9)
        else:
            dc.DrawText(txt1, bar_x - w - 2, 20)
            dc.DrawRectangle(bar_x - 5, 1, 7, 9)
        # Make duration txt
        txt2 = f"{_('End')}  {self.clock_end}"
        w = dc.GetTextExtent(txt2)[0]
        if w < self.RW - bar_w:
            dc.DrawText(txt2, bar_w + 1, 42)
            dc.DrawRectangle(bar_w - 1, 68, 7, 10)
        else:
            dc.DrawText(txt2, bar_w - w - 5, 42)
            dc.DrawRectangle(bar_w - 6, 68, 7, 10)

    def ruler_notches(self, dc):
        """
        Make ruler delimiters sign
        """
        pen_color = self.palette["TEXT_PEN_COLOR"]
        dc.SetPen(wx.Pen(pen_color))
        dc.SetTextForeground(pen_color)

        for i in range(self.RW):
            if not i % 600 or not i % 300 or not i % 150:
                dc.DrawLine(i + self.RM, 0, i + self.RM, 10)
            elif not i % 25:
                dc.DrawLine(i + self.RM, 0, i + self.RM, 5)

        dc.DrawLine(self.RW - 1, 0, self.RW - 1, 10)

    def move_play_cursor(self, playpoint):
        """
        Updates the cursor position and requests a graphical update.
        """
        self.playpoint = playpoint
        # Requires a partial redraw of only the ruler panel, maximizing FPS
        self.panelruler.Refresh()

        # NOTE Su alcune versioni di Linux/GTK, potrebbe essere
        # necessario forzare l'elaborazione immediata dell'evento
        # di refresh se la riproduzione va a scatti:
        # self.panelruler.Update()

    def statusbar_msg(self, msg, bcolor, fcolor=None):
        """
        Set the status-bar message and color.
        See main_frame docstrings for details.
        """
        if self.appdata["ostype"] == "Linux":
            if not bcolor:
                self.sb.SetBackgroundColour(wx.NullColour)
                self.sb.SetForegroundColour(wx.NullColour)
            else:
                self.sb.SetBackgroundColour(bcolor)
                self.sb.SetForegroundColour(fcolor)

        if self.appdata["ostype"] == "Windows":
            self.sb.SetDoubleBuffered(True)  # prevents flickers
        self.sb.SetStatusText(msg)
        self.sb.Refresh()

    def on_close(self, event):
        """
        Hide this frame
        """
        pub.sendMessage("TIMELINE_CLOSED")
        self.Hide()
