# -*- coding: UTF-8 -*-
"""
FileName: av_conversions.py
Purpose: audio/video conversions interface
Compatibility: Python >= 3.11, wxPython4 Phoenix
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

import os
from typing import Any, ClassVar

import wx
import wx.lib.scrolledpanel as scrolled
from pubsub import pub

from videomass.vdms_dialogs import setting_profiles
from videomass.vdms_dialogs.avconv_cmd_line import Raw_Cmd_Line
from videomass.vdms_dialogs.epilogue import Formula
from videomass.vdms_dialogs.filter_colorcorrection import ColorEQ
from videomass.vdms_dialogs.filter_crop import Crop
from videomass.vdms_dialogs.filter_deinterlace import Deinterlace
from videomass.vdms_dialogs.filter_denoisers import Denoisers
from videomass.vdms_dialogs.filter_scale import Scale
from videomass.vdms_dialogs.filter_stab import VidstabSet
from videomass.vdms_dialogs.filter_transpose import Transpose
from videomass.vdms_dialogs.singlechoicedlg import SingleChoice
from videomass.vdms_io.checkup import check_files
from videomass.vdms_main.state import AppState
from videomass.vdms_threads.ffmpeg import get_raw_cmdline_args
from videomass.vdms_utils.get_bmpfromsvg import get_bmp
from videomass.vdms_utils.media_stream_utils import extract_video_stream
from videomass.vdms_utils.utils import (
    opt_arg,
    split_args,
    update_timeseq_duration,
)
from videomass.vdms_utils.widget_utils import NormalTransientPopup

from . import av_cmd_builder
from .audio_encoders.acodecs import AudioEncoders
from .miscellaneous.miscell import Miscellaneous
from .video_encoders.av1_aom import AV1_Aom
from .video_encoders.av1_svt import AV1_Svt
from .video_encoders.avc_x264 import Avc_X264
from .video_encoders.hevc_x265 import Hevc_X265
from .video_encoders.mpeg4 import Mpeg_4
from .video_encoders.video_encodercopy import Copy_Vcodec
from .video_encoders.video_no_enc import Video_No_Enc
from .video_encoders.vp9_webm import Vp9_WebM


class AV_Conv(wx.Panel):
    """Panel GUI for audio and video conversions."""

    VIOLET = "#D64E93"
    # Namings in the video container selection combo box:
    VCODECS: ClassVar[dict[str, Any]] = {
        "MPEG-4": {"-c:v mpeg4": ["avi"]},
        "XVID MPEG-4": {"-c:v libxvid": ["avi"]},
        "H.264": {"-c:v libx264": ["mkv", "mp4", "avi", "m4v"]},
        "H.264 10-bit": {"-c:v libx264": ["mkv", "mp4", "avi", "m4v"]},
        "H.265": {"-c:v libx265": ["mkv", "mp4", "avi", "m4v"]},
        "H.265 10-bit": {"-c:v libx265": ["mkv", "mp4", "avi", "m4v"]},
        "AOM-AV1": {"-c:v libaom-av1": ["mkv", "webm", "mp4"]},
        "SVT-AV1": {"-c:v libsvtav1": ["mkv", "webm"]},
        "SVT-AV1 10-bit": {"-c:v libsvtav1": ["mkv", "webm"]},
        "VP9": {"-c:v libvpx-vp9": ["webm", "mkv"]},
        "Copy": {"-c:v copy": ["mkv", "mp4", "avi", "m4v", "webm", "Copy"]},
    }
    # Namings in the audio format selection on Container combobox:
    A_FORMATS = ("wav", "mp3", "ac3", "ogg", "flac", "m4a", "aac", "opus")

    # FFplay default window dimensions
    FFPLAY_DIM: ClassVar[dict[str, Any]] = {
        "native": "",
        "medium": "-x 854 -y 480",
        "small": "-x 640 -y 360",
    }

    def __init__(self, parent: wx.Window, state: AppState):
        """Initializing definitions"""
        super().__init__(parent, -1)
        get = wx.GetApp()
        self.appdata = get.appset
        self.state = state
        icons = get.iconset
        self.videopanel = None

        color_info = self.appdata["colorscheme"]["INFO"]

        self.bmpreset = get_bmp(icons["clear"], (16, 16))
        bmpresize = get_bmp(icons["scale"], (16, 16))
        bmpcrop = get_bmp(icons["crop"], (16, 16))
        bmprotate = get_bmp(icons["rotate"], (16, 16))
        bmpdeinterlace = get_bmp(icons["deinterlace"], (16, 16))
        bmpdenoiser = get_bmp(icons["denoiser"], (16, 16))
        bmpstab = get_bmp(icons["stabilizer"], (16, 16))
        bmpsaveprf = get_bmp(icons["addtoprst"], (16, 16))
        bmpcoloreq = get_bmp(icons["coloreq"], (16, 16))
        bmpcmd = get_bmp(icons["cmdshow"], (16, 16))

        # Default keys:values dictionary definition in this class
        self.opt = {
            "Media": "Video",
            "VidCmbxStr": "H.264",
            "OutputFormat": "mkv",
            "VideoCodec": "-c:v libx264",
            "ext_input": "",
            "Passes": "Auto",
            "InputDir": "",
            "OutputDir": "",
            "SubtitleMap": "-map 0:s?",
            "SubtitleEnc": "",
            "Deinterlace": "",
            "Interlace": "",
            "ColorEQ": "",
            "PixelFormat": "",
            "Orientation": ["", ""],
            "Crop": "",
            "CropColor": "",
            "Scale": "",
            "Setdar": "",
            "Setsar": "",
            "Denoiser": "",
            "Vidstabtransform": "",
            "Vidstabdetect": "",
            "Unsharp": "",
            "Makeduo": False,
            "VFilters": "",
            "CmdVideoParams": "",
            "CmdAudioParams": "",
            "VideoMap": "-map 0:v?",
        }

        sizer_base = wx.BoxSizer(wx.VERTICAL)
        sizer_base.Add(10, 10)
        box1 = wx.StaticBox(self, wx.ID_ANY, _("Target"))
        sizer_convin = wx.BoxSizer(wx.HORIZONTAL)
        sizer_convin.Add(
            wx.StaticText(box1, wx.ID_ANY, _("Media:")),
            0,
            wx.LEFT | wx.CENTRE,
            5,
        )
        self.cmb_Media = wx.ComboBox(
            box1,
            wx.ID_ANY,
            choices=["Video", "Audio"],
            size=(100, -1),
            style=wx.CB_DROPDOWN | wx.CB_READONLY,
        )
        sizer_convin.Add(self.cmb_Media, 0, wx.LEFT | wx.CENTRE, 5)
        sizer_convin.Add(
            wx.StaticText(box1, wx.ID_ANY, "Video Encoder:"),
            0,
            wx.LEFT | wx.CENTRE,
            20,
        )
        self.cmb_vencoder = wx.ComboBox(
            box1,
            wx.ID_ANY,
            choices=list(AV_Conv.VCODECS.keys()),
            size=(120, -1),
            style=wx.CB_DROPDOWN | wx.CB_READONLY,
        )
        sizer_convin.Add(self.cmb_vencoder, 0, wx.LEFT | wx.CENTRE, 5)
        sizer_convin.Add(
            wx.StaticText(box1, wx.ID_ANY, _("Container:")),
            0,
            wx.LEFT | wx.CENTRE,
            20,
        )
        choices = next(iter(AV_Conv.VCODECS["H.264"].values()))
        self.cmb_cont = wx.ComboBox(
            box1,
            wx.ID_ANY,
            choices=choices,
            size=(100, -1),
            style=wx.CB_DROPDOWN | wx.CB_READONLY,
        )
        sizer_convin.Add(self.cmb_cont, 0, wx.LEFT | wx.CENTRE, 5)
        self.btn_saveprst = wx.Button(box1, wx.ID_ANY, "", size=(40, -1))
        self.btn_saveprst.SetBitmap(bmpsaveprf, wx.LEFT)
        sizer_convin.Add(self.btn_saveprst, 0, wx.LEFT | wx.CENTRE, 20)
        self.btn_cmd = wx.Button(box1, wx.ID_ANY, "", size=(40, -1))
        self.btn_cmd.SetBitmap(bmpcmd, wx.LEFT)
        sizer_convin.Add(self.btn_cmd, 0, wx.LEFT | wx.CENTRE, 10)
        sizer_convin.Add(5, 0)
        box_convin = wx.StaticBoxSizer(box1, wx.HORIZONTAL)
        box_convin.Add(sizer_convin, 0, wx.ALL | wx.CENTRE, 5)
        sizer_base.Add(box_convin, 0, wx.BOTTOM | wx.CENTRE, 5)

        # Notebook
        self.notebook = wx.Notebook(self, wx.ID_ANY, style=wx.NB_NOPAGETHEME | wx.NB_TOP)
        sizer_base.Add(self.notebook, 1, wx.ALL | wx.EXPAND, 5)

        # Notebook Page 1: Video
        self.nb_Video = wx.Panel(self.notebook, wx.ID_ANY)
        sizer_nbVideo = wx.BoxSizer(wx.HORIZONTAL)
        box3 = wx.StaticBox(self.nb_Video, wx.ID_ANY, "")
        box_opt = wx.StaticBoxSizer(box3, wx.VERTICAL)
        sizer_nbVideo.Add(box_opt, 1, wx.ALL | wx.EXPAND, 5)
        # Inizializing VIDEO panels:
        self.mpeg4panel = Mpeg_4(box3, self.opt)
        self.aompanel = AV1_Aom(box3, self.opt)
        self.svtpanel = AV1_Svt(box3, self.opt)
        self.vp9panel = Vp9_WebM(box3, self.opt)
        self.h264panel = Avc_X264(box3, self.opt)
        self.h265panel = Hevc_X265(box3, self.opt)
        self.vcopypanel = Copy_Vcodec(box3, self.opt)
        self.disablevidpanels = Video_No_Enc(box3)

        for vpan in (
            self.aompanel,
            self.svtpanel,
            self.vp9panel,
            self.mpeg4panel,
            self.h264panel,
            self.h265panel,
            self.vcopypanel,
            self.disablevidpanels,
        ):
            box_opt.Add(vpan, 0, wx.ALL | wx.EXPAND, 5)
            vpan.Hide()

        self.videopanel = self.h264panel
        self.videopanel.Show()

        # Video filters box
        box4 = wx.StaticBox(self.nb_Video, wx.ID_ANY, "")
        box_Vfilters = wx.StaticBoxSizer(box4, wx.VERTICAL)
        sizer_nbVideo.Add(box_Vfilters, 0, wx.ALL | wx.EXPAND, 5)
        self.filterVpanel = scrolled.ScrolledPanel(
            box4,
            -1,
            size=(70, 700),
            style=wx.TAB_TRAVERSAL | wx.BORDER_NONE,
            name="panelscroll",
        )
        sizer_Vfilter = wx.BoxSizer(wx.VERTICAL)

        btn_quicktip = wx.Button(self.filterVpanel, wx.ID_ANY, _("?"), size=(40, -1))
        font = btn_quicktip.GetFont()
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        btn_quicktip.SetFont(font)
        btn_quicktip.SetForegroundColour(wx.Colour(color_info))
        sizer_Vfilter.Add(btn_quicktip, 0, wx.ALL | wx.CENTRE, 5)

        self.btn_reset = wx.Button(self.filterVpanel, wx.ID_ANY, "", size=(40, -1))
        self.btn_reset.SetBitmap(self.bmpreset, wx.LEFT)
        sizer_Vfilter.Add(self.btn_reset, 0, wx.ALL | wx.CENTRE, 5)
        self.btn_reset.Disable()

        sizer_Vfilter.Add(
            wx.StaticLine(self.filterVpanel, wx.ID_ANY, style=wx.LI_HORIZONTAL),
            0,
            wx.ALL | wx.EXPAND,
            10,
        )

        filter_buttons = [
            ("btn_videosize", bmpresize, _("Resize"), self.on_Set_scale),
            ("btn_crop", bmpcrop, _("Crop"), self.on_Set_crop),
            ("btn_rotate", bmprotate, _("Transpose"), self.on_Set_transpose),
            ("btn_lacing", bmpdeinterlace, _("Deinterlace"), self.on_Set_deinterlace),
            ("btn_denois", bmpdenoiser, _("Denoise"), self.on_Set_denoiser),
            ("btn_vidstab", bmpstab, _("Stabilize"), self.on_Set_stabilizer),
            ("btn_coloreq", bmpcoloreq, _("Equalize"), self.on_Set_coloreq),
        ]
        for attr_name, bmp, tip, handler in filter_buttons:
            btn = wx.Button(self.filterVpanel, wx.ID_ANY, "", size=(40, -1))
            btn.SetBitmap(bmp, wx.LEFT)
            btn.SetToolTip(tip)
            sizer_Vfilter.Add(btn, 0, wx.ALL | wx.CENTRE, 5)
            setattr(self, attr_name, btn)
            self.Bind(wx.EVT_BUTTON, handler, btn)

        box_Vfilters.Add(self.filterVpanel, 1, wx.EXPAND)
        self.filterVpanel.SetSizer(sizer_Vfilter)
        self.filterVpanel.SetAutoLayout(1)
        self.nb_Video.SetSizer(sizer_nbVideo)
        self.notebook.AddPage(self.nb_Video, _("Video"))
        self.filterVpanel.SetupScrolling()

        # Notebook Page 2: Audio
        self.nb_Audio = wx.Panel(self.notebook, wx.ID_ANY)
        sizer_nbAudio = wx.BoxSizer(wx.HORIZONTAL)
        box5 = wx.StaticBox(self.nb_Audio, wx.ID_ANY, "")
        box_audio = wx.StaticBoxSizer(box5, wx.VERTICAL)
        sizer_nbAudio.Add(box_audio, 1, wx.ALL | wx.EXPAND, 5)
        self.audioenc = AudioEncoders(box5, self.opt, self.state)
        box_audio.Add(self.audioenc, 1, wx.ALL | wx.EXPAND, 5)
        self.nb_Audio.SetSizer(sizer_nbAudio)
        self.notebook.AddPage(self.nb_Audio, _("Audio"))

        # Notebook Page 3: Miscellaneous
        self.nb_misc = wx.Panel(self.notebook, wx.ID_ANY)
        sizer_nbmisc = wx.BoxSizer(wx.HORIZONTAL)
        box6 = wx.StaticBox(self.nb_misc, wx.ID_ANY, "")
        box_misc = wx.StaticBoxSizer(box6, wx.VERTICAL)
        sizer_nbmisc.Add(box_misc, 1, wx.ALL | wx.EXPAND, 5)
        self.miscfunc = Miscellaneous(box6, self.opt)
        box_misc.Add(self.miscfunc, 1, wx.ALL | wx.EXPAND, 5)
        self.nb_misc.SetSizer(sizer_nbmisc)
        self.notebook.AddPage(self.nb_misc, _("Miscellaneous"))

        self.SetSizer(sizer_base)
        self.Fit()
        self.Layout()

        # Tooltips
        self.btn_saveprst.SetToolTip(_("Save as a new profile of the Presets Manager."))
        self.btn_cmd.SetToolTip(_("Displays the RAW commands for the selected file."))
        self.cmb_vencoder.SetToolTip(
            _(
                'Available video encoders. "Copy" means that the video '
                "stream will not be re-encoded and will allow you (depending "
                "on the encoder) to change the container, audio codec and a "
                "few other parameters."
            )
        )
        self.cmb_cont.SetToolTip(
            _(
                "Container format. It is usually represented by the file "
                "extension (output format).\n\nIf the Media target is set "
                'to "Video" and the Video Encoder to "Copy", optionally you '
                'can set this control to "Copy" the same container as '
                'source file.\n\nIf the media target is set to "Audio", you '
                "can extract only the audio streams from videos, or simply "
                "convert audio source files."
            )
        )
        self.cmb_Media.SetToolTip(
            _(
                'Set output files target: "Video" to save output files as '
                'video files; "Audio" to save files using an audio encoder '
                'and format.\n\nNote that by using "Audio" as the target, '
                "you will still be able to work on the video source files "
                "but you will only be able to extract the audio streams, "
                "convert them and apply audio filters such as "
                "normalization."
            )
        )
        btn_quicktip.SetToolTip(_("Quick tip"))
        self.btn_reset.SetToolTip(_("Disable active filters"))

        # Bindings
        self.Bind(wx.EVT_COMBOBOX, self.videoCodec, self.cmb_vencoder)
        self.Bind(wx.EVT_COMBOBOX, self.on_Container, self.cmb_cont)
        self.Bind(wx.EVT_COMBOBOX, self.on_Media, self.cmb_Media)
        self.Bind(wx.EVT_BUTTON, self.on_saveprst, self.btn_saveprst)
        self.Bind(wx.EVT_BUTTON, self.on_help, btn_quicktip)
        self.Bind(wx.EVT_BUTTON, self.on_vfilters_clear, self.btn_reset)
        self.Bind(wx.EVT_BUTTON, self.on_cmd_line, self.btn_cmd)

        # Initialize default layout
        self.cmb_vencoder.SetSelection(2)
        self.cmb_Media.SetSelection(0)
        self.cmb_cont.SetSelection(0)
        self.vencoder_panel_set(default=True)
        self.audioenc.startup_one_time()
        self.audioenc.normalize_default()

        pub.subscribe(self.reset_on_changed_data, "RESET_ON_CHANGED_LIST")
        pub.subscribe(self.reset_on_timeline_change, "TIMELINE_TRIM_CHANGED")

    def reset_on_changed_data(self, msg):
        """
        Called using pub/sub protocol.
        Be sure to call this method at the end of the `init` code
        above to allow the `AudioEncoders` class to set the
        required objects, e.g. some `opt` dictionary keys.
        """
        self.audioenc.normalize_default()
        self.on_vfilters_clear(self)

    def reset_on_timeline_change(self):
        """
        Called using pub/sub protocol when timeline trim selection
        changes. Clears cached PEAK/RMS data without resetting UI
        normalization settings.
        """
        del self.opt["PEAK"][:]
        del self.opt["RMS"][:]

    def vencoder_panel_set(self, default=False):
        """
        Show/Hide and Reset the correspondig panel of the specified
        encoder. Inizializing this class make sure to pass the
        `default=True` argument to this method.
        """
        if self.cmb_Media.GetValue() == "Audio":
            self.videopanel.default()
            self.videopanel.Hide()
            self.filterVpanel.Disable()
            self.on_vfilters_clear(self)
            self.videopanel = self.disablevidpanels
            self.videopanel.Show()
            self.videopanel.default()
            self.opt["CmdVideoParams"] = ""
            self.nb_Video.Layout()
            return

        codec_panels = {
            "-c:v libx264": (self.h264panel, "default"),
            "-c:v libx265": (self.h265panel, "default"),
            "-c:v libvpx-vp9": (self.vp9panel, "reset"),
            "-c:v libaom-av1": (self.aompanel, "default"),
            "-c:v libsvtav1": (self.svtpanel, "reset"),
            "-c:v mpeg4": (self.mpeg4panel, "default"),
            "-c:v libxvid": (self.mpeg4panel, "default"),
            "-c:v copy": (self.vcopypanel, "default"),
        }
        entry = codec_panels.get(self.opt["VideoCodec"])
        if entry:
            target_panel, reset_mode = entry
            if self.opt["VideoCodec"] == "-c:v copy":
                self.filterVpanel.Disable()
                self.on_vfilters_clear(self)
                self.videopanel.Hide()
                self.videopanel = target_panel
                self.videopanel.Show()
            elif not default:
                self.filterVpanel.Enable()
                self.videopanel.Hide()
                self.videopanel = target_panel
                self.videopanel.Show()

            if reset_mode == "reset":
                self.videopanel.on_reset_args(None)
            else:
                self.videopanel.default()

        self.nb_Video.Layout()

    def on_media_preview(self):
        """
        Concatenates all previously set audio and video filters and
        returns a tuple of two elements:
            (list[filters], int(audio stream index))
        """
        fget = self.file_selection()
        if not fget:
            return None

        filesel = self.state.file_src[fget[0]]
        vfilters = self.opt["VFilters"]  # has `-vf` flag
        raw_flt = split_args(vfilters)[1] if vfilters else ""

        # Excludes Vidstab (and the associated Unsharp) from the preview
        excluded = {self.opt["Vidstabtransform"], self.opt["Unsharp"]}
        flt = ",".join(f for f in raw_flt.split(",") if f and f not in excluded)
        vf = flt

        if self.state.checktimestamp:
            ts = self.appdata["ffplaytstamp"]
            vf = ",".join(f for f in (flt, ts) if f)

        audiodata = self.audioenc.on_audio_preview(fget)
        if audiodata is False:
            return None
        af = "" if audiodata is None else audiodata
        # audioindex = 0 if audiodata is None else audiodata[1]  NON pIU USATO

        cmdlist = [
            self.appdata["ffplay_cmd"],
            *split_args(self.appdata["ffplay-default-args"]),
            *split_args(self.appdata["ffplay_loglevel"]),
            "-autoexit" if self.state.autoexit else "-nostats",
            *split_args(AV_Conv.FFPLAY_DIM[self.appdata["ffplay_win_dim"]]),
            "-i",
            filesel,
            *split_args(self.state.time_seq),
            *split_args(af),
            *opt_arg("-vf", vf),
        ]
        return cmdlist

    def on_help(self, event):
        """
        Event clicking on button Quick Tip.
        """
        msg = _(
            "Turn on one or more video filters in this column, then preview "
            "the combined effect by clicking the Play/Stop button in the "
            "Timeline (CTRL+T).\n\n"
            "The Stabilize (vidstab) filter cannot be previewed live in the "
            "Timeline; instead, you can run a quick test render directly "
            "inside its filter window to check the result."
        )
        win = NormalTransientPopup(self, wx.SIMPLE_BORDER, msg, wrap=500)
        btn = event.GetEventObject()
        win.Position(btn.ClientToScreen((0, 0)), (0, btn.GetSize()[1]))
        win.Popup()

    def videoCodec(self, event):
        """
        This event triggers the setting to the default values.
        """
        selected = AV_Conv.VCODECS.get(self.cmb_vencoder.GetValue())
        libcodec = next(iter(selected.keys()))
        self.cmb_cont.Clear()
        for f in selected.values():
            self.cmb_cont.Append(f)
        self.cmb_cont.SetSelection(0)
        self.opt["VideoCodec"] = libcodec
        self.opt["VidCmbxStr"] = self.cmb_vencoder.GetValue()
        self.opt["OutputFormat"] = self.cmb_cont.GetValue()
        self.vencoder_panel_set()
        self.audioenc.audio_default()
        self.audioenc.set_audio_radiobox(None)
        self.miscfunc.set_subt_radiobox()

    def on_Media(self, event):
        """
        Combobox Media Sets layout to Audio or Video formats
        """
        if self.cmb_Media.GetValue() == "Audio":
            self.opt["Media"] = "Audio"
            self.cmb_vencoder.Disable()
            self.opt["VideoCodec"] = ""
            self.opt["VidCmbxStr"] = ""
            self.audioenc.audio_default()
            self.cmb_cont.Clear()
            for f in AV_Conv.A_FORMATS:
                self.cmb_cont.Append(f)
            self.cmb_cont.SetSelection(0)
            self.opt["OutputFormat"] = self.cmb_cont.GetValue()
            self.vencoder_panel_set()
            self.audioenc.set_audio_radiobox(None)
            self.miscfunc.set_subt_radiobox()

        elif self.cmb_Media.GetValue() == "Video":
            self.opt["Media"] = "Video"
            self.cmb_vencoder.Enable()
            self.cmb_vencoder.SetSelection(2)
            self.videoCodec(self)
            self.miscfunc.set_subt_radiobox()

    def on_Container(self, event):
        """
        Appends on container combobox according to audio and video formats
        """
        self.opt["OutputFormat"] = "" if self.cmb_cont.GetValue() == "Copy" else self.cmb_cont.GetValue()
        self.audioenc.set_audio_radiobox(None)
        self.miscfunc.set_subt_radiobox()

    def on_vfilters_clear(self, event):
        """
        Reset all enabled filters. If default disablevidstab
        arg is True, it disable only vidstab filter values.
        """
        if self.opt["VFilters"]:
            self.opt["Crop"], self.opt["Orientation"] = "", ["", ""]
            self.opt["Scale"], self.opt["Setdar"] = "", ""
            self.opt["Setsar"], self.opt["Deinterlace"] = "", ""
            self.opt["Interlace"], self.opt["Denoiser"] = "", ""
            self.opt["Vidstabtransform"], self.opt["Unsharp"] = "", ""
            self.opt["Vidstabdetect"], self.opt["Makeduo"] = "", False
            self.opt["VFilters"], self.opt["ColorEQ"] = "", ""

            for btn in (
                self.btn_videosize,
                self.btn_crop,
                self.btn_denois,
                self.btn_lacing,
                self.btn_rotate,
                self.btn_vidstab,
                self.btn_coloreq,
            ):
                btn.SetBackgroundColour(wx.NullColour)
            self.btn_reset.Disable()

    def file_selection(self):
        """
        Gets the selected file on files list and returns an object
        of type list [int(index)), (str('selected file name')].
        Returns `None` if no files are selected.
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

    def get_video_stream(self):
        """
        Given a frame or a video file, it returns a dict object
        containing required video parameters as width, height, etc.
        """
        selected = self.file_selection()
        if not selected:
            return None

        streaminfo = extract_video_stream(self.state.data_files[selected[0]])
        if not streaminfo:
            wx.MessageBox(
                _("The selected file is not a frame or a video file"),
                "Videomass",
                wx.ICON_INFORMATION,
                self,
            )
            self.on_vfilters_clear(self)
            return None

        return streaminfo

    def chain_all_video_filters(self):
        """
        Concatenate all video filters enabled and sorts
        them according to an consistance ffmpeg syntax.
        """
        orderf = (
            self.opt["Deinterlace"],
            self.opt["Interlace"],
            self.opt["Denoiser"],
            self.opt["Vidstabtransform"],
            self.opt["Unsharp"],
            self.opt["Crop"],
            self.opt["Scale"],
            self.opt["Setdar"],
            self.opt["Setsar"],
            self.opt["Orientation"][0],
            self.opt["ColorEQ"],
        )  # do not change the order of the filters on this tuple
        filters = ",".join(x for x in orderf if x)
        self.opt["VFilters"] = f"-vf {filters}" if filters else ""
        if filters:
            self.btn_reset.Enable()

    def on_Set_scale(self, event):
        """
        Enable or disable scale, setdar and setsar filters
        """
        kwa = self.get_video_stream()
        if not kwa:
            return
        with Scale(
            self,
            self.opt["Scale"],
            self.opt["Setdar"],
            self.opt["Setsar"],
            self.bmpreset,
            **kwa,
        ) as sizing:
            if sizing.ShowModal() == wx.ID_OK:
                data = sizing.getvalue()
                if not any(data.values()):
                    self.btn_videosize.SetBackgroundColour(wx.NullColour)
                    self.opt["Scale"] = self.opt["Setdar"] = self.opt["Setsar"] = ""
                else:
                    self.btn_videosize.SetBackgroundColour(wx.Colour(self.VIOLET))
                    self.opt["Scale"] = data["scale"]
                    self.opt["Setdar"] = data["setdar"]
                    self.opt["Setsar"] = data["setsar"]
                self.chain_all_video_filters()

    def on_Set_transpose(self, event):
        """
        Enable or disable transpose filter for frame rotations
        """
        kwa = self.get_video_stream()
        if not kwa:
            return
        with Transpose(
            self,
            self.opt["Orientation"][0],
            self.opt["Orientation"][1],
            self.bmpreset,
            **kwa,
        ) as rotate:
            if rotate.ShowModal() == wx.ID_OK:
                data = rotate.getvalue()
                self.opt["Orientation"] = [data[0], data[1]]
                color = wx.Colour(self.VIOLET) if data[0] else wx.NullColour
                self.btn_rotate.SetBackgroundColour(color)
                self.chain_all_video_filters()

    def on_Set_crop(self, event):
        """
        Enable or disable crop filter
        """
        kwa = self.get_video_stream()
        if not kwa:
            return
        with Crop(self, self.opt["Crop"], self.opt["CropColor"], self.bmpreset, **kwa) as crop:
            if crop.ShowModal() == wx.ID_OK:
                data = crop.getvalue()
                if not data:
                    self.btn_crop.SetBackgroundColour(wx.NullColour)
                    self.opt["Crop"] = self.opt["CropColor"] = ""
                else:
                    self.btn_crop.SetBackgroundColour(wx.Colour(self.VIOLET))
                    self.opt["Crop"] = f"crop={data[0]}"
                    self.opt["CropColor"] = data[1]
                self.chain_all_video_filters()

    def on_Set_deinterlace(self, event):
        """
        Enable or disable filter for deinterlacing
        (w3fdif and yadif) and interlace filter.
        """
        if not self.get_video_stream():
            return
        with Deinterlace(self, self.opt["Deinterlace"], self.opt["Interlace"], self.bmpreset) as lacing:
            if lacing.ShowModal() == wx.ID_OK:
                data = lacing.getvalue()
                if not data:
                    self.btn_lacing.SetBackgroundColour(wx.NullColour)
                    self.opt["Deinterlace"] = self.opt["Interlace"] = ""
                else:
                    self.btn_lacing.SetBackgroundColour(wx.Colour(self.VIOLET))
                    self.opt["Deinterlace"] = data.get("deinterlace", "")
                    self.opt["Interlace"] = data.get("interlace", "")
                self.chain_all_video_filters()

    def on_Set_denoiser(self, event):
        """
        Enable or disable denoiser filters (nlmeans and hqdn3d)
        useful in some case, i.e. when apply a deinterlace filter.
        <https://askubuntu.com/questions/866186/how-to-get-good-quality-when-
        converting-digital-video>
        """
        if not self.get_video_stream():
            return
        with Denoisers(self, self.opt["Denoiser"], self.bmpreset) as den:
            if den.ShowModal() == wx.ID_OK:
                data = den.getvalue()
                self.opt["Denoiser"] = data or ""
                color = wx.Colour(self.VIOLET) if data else wx.NullColour
                self.btn_denois.SetBackgroundColour(color)
                self.chain_all_video_filters()

    def on_Set_stabilizer(self, event):
        """
        Enable or disable libvidstab filter for video stabilization.
        Note, this filter is incompatible with two-pass encoding that
        includes `-pass 1` and` -pass 2` ffmpeg args/options.
        """
        sdf = self.get_video_stream()
        if not sdf:
            return
        with VidstabSet(
            self,
            self.opt["Vidstabdetect"],
            self.opt["Vidstabtransform"],
            self.opt["Unsharp"],
            self.opt["Makeduo"],
            self.bmpreset,
            **sdf,
        ) as stab:
            if stab.ShowModal() == wx.ID_OK:
                data = stab.getvalue()
                if not data:
                    self.btn_vidstab.SetBackgroundColour(wx.NullColour)
                    self.opt["Vidstabdetect"] = ""
                    self.opt["Vidstabtransform"] = ""
                    self.opt["Unsharp"] = ""
                    self.opt["Makeduo"] = False
                else:
                    self.btn_vidstab.SetBackgroundColour(wx.Colour(self.VIOLET))
                    self.opt["Vidstabdetect"] = data[0]
                    self.opt["Vidstabtransform"] = data[1]
                    self.opt["Unsharp"] = data[2]
                    self.opt["Makeduo"] = data[3]
                self.chain_all_video_filters()

    def on_Set_coloreq(self, event):
        """
        Enable or disable color correction filter like
        contrast, brightness, saturation, gamma.
        """
        kwa = self.get_video_stream()
        if not kwa:
            return
        with ColorEQ(self, self.opt["ColorEQ"], self.bmpreset, **kwa) as coloreq:
            if coloreq.ShowModal() == wx.ID_OK:
                data = coloreq.getvalue()
                self.opt["ColorEQ"] = data or ""
                color = wx.Colour(self.VIOLET) if data else wx.NullColour
                self.btn_coloreq.SetBackgroundColour(color)
                self.chain_all_video_filters()

    def get_codec_args(self):
        """
        Get data from encoder panels and set ffmpeg
        command arguments
        """
        self.opt["CmdVideoParams"] = self.videopanel.video_options()
        self.opt["CmdAudioParams"] = self.audioenc.audio_options()
        is_ebu = self.opt["EBU"][0] == "EBU R128 (High-Quality)"

        if self.opt["Media"] == "Video":
            if self.opt["Vidstabdetect"]:
                return av_cmd_builder.build_video_stabilizer(self.opt)
            if is_ebu:
                return av_cmd_builder.build_video_ebu(self.opt, self.cmb_vencoder.GetValue() == "Copy")
            return av_cmd_builder.build_video_std(self.opt, self.cmb_vencoder.GetValue() == "Copy")

        return av_cmd_builder.build_audio_ebu(self.opt) if is_ebu else av_cmd_builder.build_audio_std(self.opt)

    def check_options(self, index=None, checkexists=True):
        """
        Update entries and file check.
        """
        if index is not None:
            infile = [self.state.file_src[index]]
            outfilenames = [self.state.outputnames[index]]
        else:
            infile = self.state.file_src
            outfilenames = self.state.outputnames

        filecheck = check_files(
            infile,
            self.appdata["outputdir"],
            self.appdata["outputdir_asinput"],
            self.appdata["filesuffix"],
            self.opt["OutputFormat"],
            outfilenames,
            checkexists=checkexists,
        )
        if not filecheck:
            return None

        norm_sel = self.audioenc.rdbx_normalize.GetSelection()
        needs_vol = (norm_sel == 1 and not self.opt["PEAK"]) or (norm_sel == 2 and not self.opt["RMS"])
        if needs_vol and self.audioenc.on_analyzes():
            return None

        return filecheck

    def _build_single_item_payload(
        self, index: int, checkexists: bool = True, logname: str = ""
    ) -> dict[str, Any] | None:
        """
        Private method, build queue mode arguments and
        Return a dictionary of data.
        """
        check = self.check_options(index=index, checkexists=checkexists)
        if not check:
            return None

        f_src, f_dest = check[0][0], check[1][0]
        kwargs = self.get_codec_args()
        dur, ss, et = update_timeseq_duration(self.state.time_seq, self.state.duration)
        kwargs["extension"] = self.opt["OutputFormat"]
        kwargs["pre-input-1"] = kwargs["pre-input-2"] = ""
        if logname:
            kwargs["logname"] = logname
        kwargs["source"] = f_src
        kwargs["destination"] = f_dest
        kwargs["duration"] = dur[index]
        kwargs["start-time"], kwargs["end-time"] = ss, et
        kwargs["volume"] = kwargs["volume"][index] if kwargs.get("volume") else ""
        return kwargs

    def queue_mode(self):
        """
        This method is called by `main_frame.on_add_to_queue`.
        """
        index = self.state.file_src.index(self.state.filedropselected)
        return self._build_single_item_payload(index, checkexists=True, logname="Queue Processing.log")

    def batch_mode(self):
        """
        build batch mode arguments. This method is called
        by `main_frame.click_start`
        """
        logname = "AV Conversions.log"
        check = self.check_options()
        if not check:
            return

        f_src, f_dest = check
        kwargs = self.get_codec_args()
        dur, ss, et = update_timeseq_duration(self.state.time_seq, self.state.duration)
        kwargs["extension"] = self.opt["OutputFormat"]
        kwargs["pre-input-1"] = kwargs["pre-input-2"] = ""
        kwargs["logname"] = logname
        kwargs["start-time"], kwargs["end-time"] = ss, et

        batchlist = []
        for idx, _ in enumerate(self.state.file_src):
            kw = kwargs.copy()
            kw["source"] = f_src[idx]
            kw["destination"] = f_dest[idx]
            kw["duration"] = dur[idx]
            kw["volume"] = kw["volume"][idx] if kw.get("volume") else ""
            batchlist.append(kw)

        keyval = self.update_dict(len(f_src), **kwargs)
        with Formula(
            self,
            (700, 250),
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

    def update_dict(self, countmax, **kwa):
        """
        Update to epilogue
        """
        if self.opt["PEAK"]:
            normalize = "PEAK"
        elif self.opt["RMS"]:
            normalize = "RMS"
        elif self.opt["EBU"]:
            normalize = self.opt["EBU"][0]
        else:
            normalize = _("Off")

        outputformat = "Copy" if self.cmb_cont.GetValue() == "Copy" else self.opt["OutputFormat"]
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

        if self.opt["Media"] == "Audio":
            subtitles = _("Disabled")
        elif not self.opt["SubtitleEnc"]:
            subtitles = _("Auto")
        elif self.opt["SubtitleEnc"] == "-sn":
            subtitles = _("No Subtitles")
        else:
            subtitles = self.opt["SubtitleEnc"].split()[1]

        passes = "1" if kwa["args"][1] == "" else "2"
        keys = _(
            "Batch processing items\nDestination\nAutomation/Preset"
            "\nEncoding passes\nOutput Format\nVideo Codec"
            "\nSubtitle Stream\nAudio Codec\nAudio Normalization"
            "\nOutput multimedia type\nStart of segment"
            "\nClip duration"
        )
        vals = (
            f"{countmax}\n{dest}\n{kwa['preset name']}\n{passes}\n"
            f"{outputformat}\n{self.opt['VidCmbxStr']}\n{subtitles}\n"
            f"{self.opt['AudioCodStr']}\n{normalize}\n{self.opt['Media']}\n"
            f"{sst}\n{endt}"
        )
        return {"key": keys, "val": vals}

    def on_cmd_line(self, event):
        """
        Displays the raw command line output.
        """
        try:
            index = self.state.file_src.index(self.state.filedropselected)
        except ValueError:
            wx.MessageBox(
                _("Have to select an item in the file list first"),
                "Videomass",
                wx.ICON_INFORMATION,
                self,
            )
            return

        kwargs = self._build_single_item_payload(index, checkexists=False)
        if not kwargs:
            return

        cmd = get_raw_cmdline_args(**kwargs)
        with Raw_Cmd_Line(self, *cmd) as displaycmd:
            displaycmd.ShowModal()

    def save_to_preset(self, presetname):
        """
        Save the current profile in the Preset Manager
        """
        kwargs = self.get_codec_args()
        fname = os.path.basename(presetname)
        title = _("Write profile on «{0}»").format(fname)
        args = kwargs["args"][0], kwargs["args"][1], self.opt["OutputFormat"]
        with setting_profiles.SettingProfile(self, "addprofile", presetname, args, title) as prstdialog:
            if prstdialog.ShowModal() == wx.ID_CANCEL:
                return
        pub.sendMessage("REFRESH_PRESETS")

    def preset_name(self, action):
        """
        Writes the new preset/profile
        """
        defaultdir = os.path.join(self.appdata["confdir"], "presets")
        if action == 0:
            with wx.FileDialog(
                self,
                _("Enter name for new preset"),
                defaultDir=defaultdir,
                wildcard="Videomass preset (*.json;)|*.json;",
                style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
            ) as fileDialog:
                fileDialog.SetFilename("New preset.json")
                if fileDialog.ShowModal() == wx.ID_CANCEL:
                    return None
                filename = fileDialog.GetPath()
                if os.path.splitext(filename)[1].strip() != ".json":
                    wx.LogError(
                        _("Invalid file name, make sure to provide a valid name including the «.json» extension")
                    )
                    return None
            try:
                with open(filename, "w", encoding="utf-8") as file:
                    file.write("[]")
            except OSError:
                wx.LogError(_("Cannot save current data in file «{}».").format(filename))
                return None

        elif action == 1:
            with wx.FileDialog(
                self,
                _("Open Videomass preset"),
                defaultDir=defaultdir,
                wildcard="Videomass preset (*.json;)|*.json;",
                style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
            ) as fileDialog:
                if fileDialog.ShowModal() == wx.ID_CANCEL:
                    return None
                filename = fileDialog.GetPath()
        else:
            return None

        return filename

    def on_saveprst(self, event):
        """
        Asks to the user where add the new profile
        """
        caption = _("Videomass - Save new profile")
        message = _("Where do you want to save this profile?")
        choices = (
            _("Save the profile to a new preset"),
            _("Save the profile to an existing preset"),
        )
        with SingleChoice(self, caption, message, choices, 0) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            presetname = self.preset_name(dlg.getvalue())
            if presetname:
                self.save_to_preset(presetname)
