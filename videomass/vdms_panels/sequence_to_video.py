# -*- coding: UTF-8 -*-
"""
Name: sequence_to_video.py
Purpose: A slideshow maker based on FFmpeg
Compatibility: Python >= 3.11, wxPython Phoenix
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.19.2026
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

import wx
import wx.lib.agw.hyperlink as hpl
from pubsub import pub

from videomass.vdms_dialogs.epilogue import Formula
from videomass.vdms_dialogs.filter_scale import Scale
from videomass.vdms_main.state import AppState
from videomass.vdms_threads.ffprobe import ffprobe
from videomass.vdms_threads.probe_worker import GenericTaskWorker
from videomass.vdms_utils.get_bmpfromsvg import get_bmp
from videomass.vdms_utils.media_stream_utils import extract_video_stream
from videomass.vdms_utils.utils import (
    integer_to_time,
    time_to_integer,
    trailing_name_with_prog_digit,
)
from videomass.vdms_utils.widget_utils import NormalTransientPopup


def compare_video_dimension(flist):
    """
    Compare image sizes in a list of video files.
    Return `True` if image dimensions in flist are not all equal,
    `None` otherwise.
    """
    sizes = set()
    for index in flist:
        video_stream = extract_video_stream(index)
        if video_stream:
            sizes.add(f"{video_stream['width']}x{video_stream['height']}")

    return len(sizes) > 1


def _probe_singlefile(filename, appdata):
    """Helper function for thread target"""
    probe = ffprobe(
        filename,
        cmd=appdata["ffprobe_cmd"],
        txtenc=appdata["encoding"],
        hide_banner=None,
    )
    return filename, probe


class SequenceToVideo(wx.Panel):
    """GUI panel to create slideshows and static videos from images."""

    VIOLET = "#D64E93"
    SUPPORTED_IMAGE_EXTS = (".jpeg", ".jpg", ".png", ".tif", ".tiff", ".bmp")
    SUPPORTED_FORMAT_NAME = ("image2", "bmp_pipe", "tiff_pipe", "png_pipe")

    def __init__(self, parent: wx.Window, state: AppState):
        """
        Initializing few controls to create slideshows
        based on ffmpeg syntax.
        """
        super().__init__(parent, -1, style=wx.BORDER_THEME)
        app = wx.GetApp()
        self.appdata = app.appset
        self.state = state
        icons = app.iconset
        color_info = self.appdata["colorscheme"]["INFO"]

        self.opt = {
            "Scale": "",
            "Setdar": "",
            "Setsar": "",
            "RESIZE": "",
            "ADuration": 0,
            "AudioMerging": "",
            "Map": "-map 0:v?",
            "Shortest": ["", "Disabled"],
            "Interval": "",
            "Clock": "00:00:00:000",
            "Preinput": "1/0",
            "Fps": ["fps=10,", "10"],
        }

        bmpresize = get_bmp(icons["scale"], (16, 16))
        bmpatrack = get_bmp(icons["atrack"], (16, 16))
        self.bmpreset = get_bmp(icons["clear"], (16, 16))

        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add((20, 20))
        btn_quicktip = wx.Button(self, wx.ID_ANY, _("?"), size=(40, -1))
        font = btn_quicktip.GetFont()
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        btn_quicktip.SetFont(font)
        btn_quicktip.SetForegroundColour(wx.Colour(color_info))
        sizer.Add(btn_quicktip, 0, wx.ALL, 5)
        sizer.Add((20, 20))

        sbox = wx.StaticBox(self, wx.ID_ANY)
        boxctrl = wx.StaticBoxSizer(sbox, wx.VERTICAL)
        sizer.Add(boxctrl, 0, wx.ALL | wx.EXPAND, 5)

        self.ckbx_static_img = wx.CheckBox(sbox, wx.ID_ANY, _("Enable a single still image"))
        boxctrl.Add(self.ckbx_static_img, 0, wx.ALL | wx.EXPAND, 5)
        boxctrl.Add((15, 15), 0)

        siz_sec = wx.BoxSizer(wx.HORIZONTAL)
        boxctrl.Add(siz_sec)
        siz_sec.Add(
            wx.StaticText(
                sbox,
                wx.ID_ANY,
                label=_("Time interval between images (in seconds):"),
            ),
            0,
            wx.LEFT | wx.ALIGN_CENTER_VERTICAL,
            5,
        )
        self.spin_sec = wx.SpinCtrl(
            sbox,
            wx.ID_ANY,
            "1",
            min=1,
            max=1000,
            style=wx.TE_PROCESS_ENTER,
        )
        siz_sec.Add(self.spin_sec, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        boxctrl.Add((15, 15), 0)

        siz_pict = wx.BoxSizer(wx.HORIZONTAL)
        boxctrl.Add(siz_pict)
        siz_pict.Add(
            wx.StaticText(sbox, wx.ID_ANY, label="FPS:"),
            0,
            wx.LEFT | wx.ALIGN_CENTER_VERTICAL,
            5,
        )
        self.cmb_fps = wx.ComboBox(
            sbox,
            wx.ID_ANY,
            choices=[
                "None",
                "ntsc",
                "pal",
                "film",
                "23.976",
                "24",
                "25",
                "29.97",
                "30",
                "5",
                "10",
                "15",
                "60",
            ],
            size=(160, -1),
            style=wx.CB_DROPDOWN | wx.CB_READONLY,
        )
        self.cmb_fps.SetSelection(10)
        siz_pict.Add(self.cmb_fps, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)

        self.btn_resize = wx.Button(sbox, wx.ID_ANY, _("Resize"))
        self.btn_resize.SetBitmap(bmpresize, wx.LEFT)
        siz_pict.Add(self.btn_resize, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)

        self.ckbx_far = wx.CheckBox(
            sbox,
            wx.ID_ANY,
            _("Force original aspect ratio using\npadding rather than stretching"),
        )
        self.ckbx_far.Disable()
        siz_pict.Add(self.ckbx_far, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)
        boxctrl.Add((15, 15), 0)
        siz_audio = wx.BoxSizer(wx.HORIZONTAL)
        boxctrl.Add(siz_audio)
        self.ckbx_audio = wx.CheckBox(sbox, wx.ID_ANY, _("Include audio file"))
        siz_audio.Add(self.ckbx_audio, 0, wx.ALL | wx.CENTRE, 5)
        self.ckbx_shortest = wx.CheckBox(sbox, wx.ID_ANY, _("Play the video until audio track finishes"))
        self.ckbx_shortest.Disable()
        siz_audio.Add(self.ckbx_shortest, 0, wx.ALL | wx.CENTRE, 5)

        siz_afile = wx.BoxSizer(wx.HORIZONTAL)
        boxctrl.Add(siz_afile)
        self.btn_openaudio = wx.Button(sbox, wx.ID_ANY, _("Open audio file"))
        self.btn_openaudio.SetBitmap(bmpatrack, wx.LEFT)
        self.btn_openaudio.Disable()
        siz_afile.Add(self.btn_openaudio, 0, wx.ALL | wx.ALIGN_CENTER_VERTICAL, 5)

        self.txt_apath = wx.TextCtrl(sbox, wx.ID_ANY, size=(500, -1), style=wx.TE_READONLY)
        self.txt_apath.Disable()
        siz_afile.Add(self.txt_apath, 0, wx.ALL, 5)

        boxctrl.Add((15, 15), 0)
        siz_addparams = wx.BoxSizer(wx.HORIZONTAL)
        boxctrl.Add(siz_addparams, 0, wx.EXPAND, 0)

        self.ckbx_edit = wx.CheckBox(sbox, wx.ID_ANY, _("Additional arguments"))
        siz_addparams.Add(self.ckbx_edit, 0, wx.ALL | wx.CENTRE, 5)
        self.txt_addparams = wx.TextCtrl(
            sbox,
            wx.ID_ANY,
            value="-c:v libx264 -crf 23 -tune:v stillimage",
        )
        self.txt_addparams.Disable()
        siz_addparams.Add(self.txt_addparams, 1, wx.ALL | wx.EXPAND, 5)

        sizer.Add((20, 20))
        fgs1 = wx.BoxSizer(wx.VERTICAL)
        sizer_link1 = wx.BoxSizer(wx.HORIZONTAL)
        fgs1.Add(sizer_link1)
        lbl_link = wx.StaticText(self, wx.ID_ANY, label=_("Official FFmpeg documentation:"))
        link1 = hpl.HyperLinkCtrl(
            self,
            -1,
            "FFmpeg Slideshow Wiki",
            URL="https://ffmpeg.org",
        )
        sizer_link1.Add(lbl_link, 0, wx.ALL | wx.EXPAND, 5)
        sizer_link1.Add(link1)
        sizer.Add(fgs1, 0, wx.ALL | wx.EXPAND, 5)
        self.SetSizer(sizer)

        font_size = 11 if self.appdata["ostype"] == "Darwin" else 8
        lbl_link.SetFont(wx.Font(font_size, wx.SWISS, wx.NORMAL, wx.NORMAL))

        self.Bind(wx.EVT_BUTTON, self.on_help, btn_quicktip)
        self.Bind(wx.EVT_CHECKBOX, self.on_enable_audio, self.ckbx_audio)
        self.Bind(wx.EVT_BUTTON, self.on_addaudio_track, self.btn_openaudio)
        self.Bind(wx.EVT_CHECKBOX, self.on_shortest, self.ckbx_shortest)
        self.Bind(wx.EVT_CHECKBOX, self.on_addparams, self.ckbx_edit)
        self.Bind(wx.EVT_CHECKBOX, self.on_force_aspect_ratio, self.ckbx_far)
        self.Bind(wx.EVT_COMBOBOX, self.on_fps, self.cmb_fps)
        self.Bind(wx.EVT_BUTTON, self.on_resizing, self.btn_resize)

    def on_help(self, event):
        """
        event on button help
        """
        tostr = [e.replace(".", "").upper() for e in SequenceToVideo.SUPPORTED_IMAGE_EXTS]
        msg = _(
            "1. Import one or more image files such as {} formats (even in "
            "mixed mode), then select one as your starting point."
            "\n\n2. Use the Resize tool if your images have different width "
            "and height dimensions. You only need to do this once for the "
            "selected file; the remaining images will be resized "
            "automatically to match it. Otherwise, this step is optional."
            "\n\n3. Set a time interval between images, or set the duration "
            "for a single image if you check the 'Enable a single still "
            "image' option."
            "\n\n4. Run the conversion."
            "\n\nThe produced video will take the name of the selected file "
            "in the 'File List' panel and will be saved in a folder named "
            "'Still_Images' with a sequential number, in the path you "
            "specify."
        ).format(", ".join(tostr))

        win = NormalTransientPopup(self, wx.SIMPLE_BORDER, msg, wrap=500)
        btn = event.GetEventObject()
        win.Position(btn.ClientToScreen((0, 0)), (0, btn.GetSize()[1]))
        win.Popup()

    def on_addparams(self, event):
        """
        Enable additional args to command line
        """
        self.txt_addparams.Enable(self.ckbx_edit.IsChecked())

    def on_force_aspect_ratio(self, event):
        """
        Adds extra params to scale filter to preserving
        images aspect ratio.
        """
        scale = self.opt["Scale"]
        if self.ckbx_far.IsChecked():
            width = scale.split(":", maxsplit=1)[0][8:]
            height = scale.split(":", maxsplit=1)[1][2:]
            params = f":force_original_aspect_ratio=decrease:eval=frame,pad={width}:{height}:-1:-1:eval=frame"
            scale = f"{scale}{params}"

        if self.opt["Setdar"]:
            scale = f"{scale},{self.opt['Setdar']}"
        if self.opt["Setsar"]:
            scale = f"{scale},{self.opt['Setsar']}"
        self.opt["RESIZE"] = f'-vf "{scale}"'

    def file_selection(self):
        """
        Gets the selected file on files list and returns an object
        of type list [int(index)), (str('selected file name')].
        Returns None if no files are selected.
        """
        if len(self.state.file_src) == 1:
            return (0, self.state.file_src[0])

        if not self.state.filedropselected:
            wx.MessageBox(
                _("Have to select an item in the file list first"),
                "Videomass",
                wx.ICON_INFORMATION,
                self,
            )
            return None

        selected = self.state.filedropselected
        return (self.state.file_src.index(selected), selected)

    def on_resizing(self, event):
        """
        Enable or disable scale, setdar and setsar filters
        """
        indx = self.file_selection()
        if not indx:
            return

        kwa = extract_video_stream(self.state.data_files[indx[0]])
        if not kwa:
            wx.MessageBox(
                _("The selected file is not a frame or a video file"),
                "Videomass",
                wx.ICON_INFORMATION,
                self,
            )
            return

        with Scale(
            self,
            self.opt["Scale"],
            self.opt["Setdar"],
            self.opt["Setsar"],
            self.bmpreset,
            **kwa,
        ) as sizing:
            if sizing.ShowModal() != wx.ID_OK:
                return
            data = sizing.getvalue()

        if not any(data.values()):
            self.btn_resize.SetBackgroundColour(wx.NullColour)
            self.opt["Setdar"] = self.opt["Setsar"] = ""
            self.opt["Scale"] = self.opt["RESIZE"] = ""
            self.ckbx_far.SetValue(False)
            self.ckbx_far.Disable()
            return

        self.btn_resize.SetBackgroundColour(wx.Colour(self.VIOLET))
        self.opt["Scale"] = data["scale"]
        self.opt["Setdar"] = data["setdar"]
        self.opt["Setsar"] = data["setsar"]

        flt = ",".join(x for x in data.values() if x)
        if flt:
            self.opt["RESIZE"] = f'-vf "{flt}"'
            if "=-1" in data["scale"] or "=-2" in data["scale"]:
                self.ckbx_far.SetValue(False)
                self.ckbx_far.Disable()
            else:
                self.ckbx_far.Enable()
            if self.ckbx_far.IsChecked():
                self.on_force_aspect_ratio(self)

    def on_fps(self, event):
        """
        Set frame per seconds using ComboBox
        """
        val = self.cmb_fps.GetValue()
        self.opt["Fps"] = ["", "None"] if val == "None" else [f"fps={val},", val]

    def on_shortest(self, event):
        """
        Enable or disable shortest when audio file is loaded.
        Always disabled otherwise.
        """
        if self.ckbx_shortest.IsChecked():
            self.opt["Shortest"] = ["", "Disabled"]
        else:
            self.opt["Shortest"] = ["-shortest", "Enabled"]

    def on_enable_audio(self, event):
        """
        Enables controls to create a video file from a
        sequence of images using Concat Demuxer.
        """
        if self.ckbx_audio.IsChecked():
            self.btn_openaudio.Enable()
            self.txt_apath.Enable()
            self.ckbx_shortest.Enable()
            self.opt["Shortest"] = ["-shortest", "Enabled"]
        else:
            self.btn_openaudio.Disable()
            self.txt_apath.Disable()
            self.txt_apath.Clear()
            self.ckbx_shortest.Disable()
            self.ckbx_shortest.SetValue(False)
            self.btn_openaudio.SetBackgroundColour(wx.NullColour)
            self.btn_openaudio.SetLabel(_("Open audio file"))
            self.opt["AudioMerging"] = ""
            self.opt["Map"] = "-map 0:v?"
            self.opt["ADuration"] = 0
            self.opt["Shortest"] = ["", "Disabled"]

    def _on_probe_done(self, results, threaderr):
        """Callback probe data"""

        if wx.IsBusy():
            wx.EndBusyCursor()
        if not self:  # it returns False as soon as the underlying C++ object is destroyed.
            return

        def _showerror(filename):
            """MessageBox display helper"""
            wx.MessageBox(
                _("Invalid file: '{}'\n\nIt doesn't appear to be an audio file.").format(filename),
                "Videomass",
                wx.ICON_ERROR,
                self,
            )

        if threaderr:
            wx.MessageBox(str(threaderr), "Videomass", wx.ICON_ERROR, self)
            return

        filename = results[0]
        probe_data, probe_err = results[1]

        if probe_err:
            wx.MessageBox(
                _("Invalid file: '{}'\n\n{}").format(filename, probe_err),
                "Videomass",
                wx.ICON_ERROR,
                self,
            )
            return

        streams = probe_data.get("streams", [])
        if not any(s.get("codec_type") == "audio" for s in streams):
            _showerror(filename)
            return

        try:
            duration_sec = float(probe_data.get("format", {}).get("duration", 0))
            if duration_sec <= 0:
                raise ValueError  # even handles exception below
        except (TypeError, ValueError):
            _showerror(filename)
            return

        self.btn_openaudio.SetBackgroundColour(wx.Colour(self.VIOLET))
        ext = os.path.splitext(filename)[1].lstrip(".").upper() or "AUDIO"
        self.btn_openaudio.SetLabel(ext)
        self.txt_apath.SetValue(filename)
        self.opt["AudioMerging"] = f'-i "{filename}"'
        self.opt["Map"] = "-map 0:v:0 -map 1:a:0"
        self.opt["ADuration"] = round(duration_sec * 1000)

    def on_addaudio_track(self, event):
        """
        Add audio track to video.
        """
        fmt = "*.wav;*.aiff;*.flac;*.oga;*.ogg;*.opus;*.tta;*.m4a;*.aac;*.ac3;*.mp3;"
        wild = f"Audio source ({fmt})|{fmt}| All files (*.*)|*.*"

        with wx.FileDialog(
            self,
            _("Open Audio File"),
            wildcard=wild,
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as fdlg:
            if fdlg.ShowModal() == wx.ID_CANCEL:
                return
            filename = fdlg.GetPath()

        if not wx.IsBusy():
            wx.BeginBusyCursor()

        worker = GenericTaskWorker(
            target=_probe_singlefile,
            callback=self._on_probe_done,
            filename=filename,
            appdata=self.appdata,
        )
        worker.start()

    def _has_active_audio_loop(self) -> bool:
        """Check loading audio file"""
        return self.ckbx_audio.IsChecked() and bool(self.txt_apath.GetValue().strip()) and not self.opt["Shortest"][0]

    def _build_output_args(self) -> str:
        """Checks for extra manual parameters"""
        addparam = self.txt_addparams.GetValue().strip() if self.txt_addparams.IsEnabled() else ""
        return (
            f"{self.opt['AudioMerging']} {addparam} -vf "
            f'"{self.opt["Fps"][0]}format=yuv420p" {self.opt["Map"]} '
            f"{self.opt['Shortest'][0]}"
        )

    def build_command_slideshow(self, timeline):
        """
        Build ffmpeg arguments for slideshow.
        """
        loop = ""
        if self._has_active_audio_loop():
            self.opt["Clock"] = integer_to_time(self.opt["ADuration"])
            sec = time_to_integer(timeline, sec=True, rnd=True)
            duration = self.opt["ADuration"]
            loop = f"-loop 1 -t {self.opt['Clock']}"
        else:
            sec = time_to_integer(timeline, sec=True, rnd=True)
            duration = sec * len(self.state.file_src) * 1000
            self.opt["Clock"] = integer_to_time(duration)

        framerate = "-framerate 1/1" if not sec else f"-framerate 1/{sec}"
        self.opt["Preinput"] = f"{loop} {framerate}"
        self.opt["Interval"] = sec
        return self._build_output_args(), duration

    def build_command_loop_image(self, timeline):
        """
        Build ffmpeg arguments for static video
        """
        if self._has_active_audio_loop():
            self.opt["Clock"] = integer_to_time(self.opt["ADuration"])
            duration = self.opt["ADuration"]
            sec = round(self.opt["ADuration"] / 1000)
        else:
            sec = time_to_integer(timeline, sec=True, rnd=True)
            duration = sec * 1000
            self.opt["Clock"] = integer_to_time(duration)

        self.opt["Preinput"] = f"-loop 1 -t {self.opt['Clock']}"
        self.opt["Interval"] = sec
        return self._build_output_args(), duration

    def _validate_images(self, items) -> bool:
        """Return True if any image item is invalid or missing on disk."""
        for item in items:
            fname = item.get("format", {})["filename"]
            video_format = item.get("format", {}).get("format_name", "")
            if not video_format or video_format not in SequenceToVideo.SUPPORTED_FORMAT_NAME:
                wx.MessageBox(
                    _("Invalid file: '{}'").format(fname),
                    "Videomass",
                    wx.ICON_INFORMATION,
                    self,
                )
                return True

            if not os.path.isfile(os.path.abspath(fname)):
                wx.MessageBox(
                    _('File does not exist:\n\n"{}"\n').format(fname),
                    "Videomass",
                    wx.ICON_ERROR,
                    self,
                )
                return True

        return False

    def get_args_line(self):
        """
        get arguments line for 'loop' or 'slide' modes
        """
        timeline = integer_to_time(self.spin_sec.GetValue() * 1000)
        if self.ckbx_static_img.IsChecked():
            return self.build_command_loop_image(timeline)
        return self.build_command_slideshow(timeline)

    def on_start(self):
        """
        Redirect to `switch_to_processing`
        """
        fget = self.file_selection()
        if not fget:
            return

        idx, src_path = fget
        destdir = os.path.dirname(src_path) if self.appdata["outputdir_asinput"] else self.appdata["outputdir"]
        name = self.state.outputnames[idx]
        outputdir = trailing_name_with_prog_digit(destdir, "Still_Images")

        if isinstance(outputdir, tuple) and outputdir[0] == "ERROR":
            wx.MessageBox(f"{outputdir[1]}", "Videomass", wx.ICON_ERROR, self)
            return

        dest_file = os.path.join(outputdir, f"{name}.mkv")

        if self.ckbx_static_img.IsChecked():
            countmax = 1
            files = (src_path,)
            if self._validate_images([self.state.data_files[idx]]):
                return
        else:
            files = self.state.file_src
            countmax = len(files)
            if self._validate_images(self.state.data_files):
                return
            if not self.opt["RESIZE"] and countmax != 1 and compare_video_dimension(self.state.data_files):
                wx.MessageBox(
                    _("Images need to be resized, please use Resize function."),
                    "Videomass",
                    wx.ICON_INFORMATION,
                )
                return

        args = self.get_args_line()
        kwargs = {
            "logname": "Still Image Maker.log",
            "type": "sequence_to_video",
            "source": files,
            "destination": dest_file,
            "outputdir": outputdir,
            "args": args[0],
            "nmax": countmax,
            "duration": args[1],
            "pre-input-1": self.opt["Preinput"],
            "resize": self.opt["RESIZE"],
            "start-time": "",
            "end-time": "",
            "preset name": "Still Image Maker",
        }
        keyval = self.update_dict(f"{name}.mkv", outputdir, countmax, "mkv")
        with Formula(
            self,
            (700, 320),
            self.state.movetotrash,
            self.state.emptylist,
            **keyval,
        ) as ending:
            if ending.ShowModal() != wx.ID_OK:
                return
            self.state.movetotrash, self.state.emptylist = ending.getvalue()

        try:
            os.makedirs(outputdir, mode=0o777)
        except OSError as err:
            wx.MessageBox(f"{err}", "Videomass", wx.ICON_ERROR, self)
            return

        pub.sendMessage(
            "START_PROCESSING",
            proc_type=kwargs["type"],
            logname=kwargs["logname"],
            datalist=kwargs,
        )

    def update_dict(self, newfile, destdir, count, ext):
        """
        Update informations before send to epilogue.
        """
        time_val = self.opt["Clock"]
        resize = _("Enabled") if self.opt["RESIZE"] else _("Disabled")
        short = self.opt["Shortest"][1]
        preinput = self.opt["Preinput"]
        duration = self.opt["Interval"]
        addargs = self.txt_addparams.GetValue() if self.ckbx_edit.IsChecked() else ""

        keys = _(
            "Items to concatenate\nOutput filename"
            "\nDestination\nOutput Format"
            "\nAdditional arguments"
            "\nAudio file\nShortest\nResize\nPre-input"
            "\nFrame per Second (FPS)\nStill image duration"
            "\nOverall video duration"
        )
        vals = (
            f"{count}\n{newfile}\n{destdir}\n{ext}\n{addargs}"
            f"\n{self.txt_apath.GetValue()}\n{short}"
            f"\n{resize}\n{preinput}\n{self.opt['Fps'][1]}"
            f"\n{duration} Seconds\n{time_val}"
        )
        return {"key": keys, "val": vals}
