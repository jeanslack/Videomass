# -*- coding: UTF-8 -*-
"""
FileName: acodecs.py
Purpose: Contains audio functionality for A/V Conversions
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

from typing import Any, ClassVar

import wx
import wx.lib.agw.floatspin as FS
import wx.lib.scrolledpanel as scrolled
from pubsub import pub

from videomass.vdms_dialogs.audioproperties import AudioProperties
from videomass.vdms_dialogs.shownormlist import AudioVolNormal
from videomass.vdms_io.io_tools import volume_detect_process
from videomass.vdms_main.state import AppState
from videomass.vdms_utils.get_bmpfromsvg import get_bmp
from videomass.vdms_utils.media_stream_utils import extract_audio_streams
from videomass.vdms_utils.utils import get_volume_data
from videomass.vdms_utils.widget_utils import NormalTransientPopup


class AudioEncoders(scrolled.ScrolledPanel):
    """This scroll panel implements audio controls for A/V Conversions."""

    VIOLET = "#D64E93"
    # Namings in the audio codec selection on audio radio box:
    ACODECS: ClassVar[dict[str, Any]] = {
        "Auto": "",
        "PCM": "pcm_s16le",
        "FLAC": "flac",
        "AAC": "aac",
        "ALAC": "alac",
        "AC3": "ac3",
        "VORBIS": "libvorbis",
        "LAME": "libmp3lame",
        "OPUS": "libopus",
        "Copy": "copy",
        "No Audio": "-an",
    }
    # compatibility between video formats and related audio codecs:
    AV_FORMATS: ClassVar[dict[str, Any]] = {
        "avi": ("default", "wav", None, None, None, "ac3", None, "mp3", None, "copy", "mute"),
        "mp4": ("default", None, None, "aac", None, "ac3", None, "mp3", "opus", "copy", "mute"),
        "m4v": ("default", None, None, "aac", "alac", None, None, None, None, "copy", "mute"),
        "mkv": ("default", "wav", "flac", "aac", None, "ac3", "ogg", "mp3", "opus", "copy", "mute"),
        "webm": ("default", None, None, None, None, None, "ogg", None, "opus", "copy", "mute"),
        "wav": (None, "wav", None, None, None, None, None, None, None, "copy", None),
        "mp3": (None, None, None, None, None, None, None, "mp3", None, "copy", None),
        "ac3": (None, None, None, None, None, "ac3", None, None, None, "copy", None),
        "ogg": (None, None, None, None, None, None, "ogg", None, "opus", "copy", None),
        "flac": (None, None, "flac", None, None, None, None, None, None, "copy", None),
        "m4a": (None, None, None, None, "alac", None, None, None, None, "copy", None),
        "aac": (None, None, None, "aac", None, None, None, None, None, "copy", None),
        "opus": (None, None, None, None, None, None, None, None, "opus", "copy", None),
    }

    def __init__(self, parent: wx.Window, opt: dict[str, Any], state: AppState):
        """
        This is a child of `nb_Audio` of `AV_Conv` class-panel (parent)
        """
        super().__init__(
            parent,
            -1,
            size=(1024, 1024),
            style=wx.TAB_TRAVERSAL | wx.BORDER_NONE,
            name="Audio Codecs scrolledpanel",
        )
        app = wx.GetApp()
        self.appdata = app.appset
        self.state = state  # data state
        self.opt = opt
        icons = app.iconset
        color_info = self.appdata["colorscheme"]["INFO"]

        bmpanalyzes = get_bmp(icons["volanalyze"], (16, 16))
        bmpasettings = get_bmp(icons["settings"], (16, 16))

        sizerbase = wx.BoxSizer(wx.VERTICAL)
        self.labinfo = wx.StaticText(
            self,
            wx.ID_ANY,
            label=_("Audio encoder settings, mapping and filters"),
            style=wx.ALIGN_CENTRE_HORIZONTAL,
        )
        sizerbase.Add(self.labinfo, 0, wx.EXPAND | wx.ALL, 2)
        title_size = 14 if self.appdata["ostype"] == "Darwin" else 11
        self.labinfo.SetFont(wx.Font(title_size, wx.DEFAULT, wx.NORMAL, wx.BOLD))

        self.rdb_a = wx.RadioBox(
            self,
            wx.ID_ANY,
            _("Audio Encoder"),
            choices=list(AudioEncoders.ACODECS.keys()),
            majorDimension=0,
            style=wx.RA_SPECIFY_COLS,
        )
        for idx, supported in enumerate(AudioEncoders.AV_FORMATS["mkv"]):
            if not supported:  # only disable not compatible one with mkv
                self.rdb_a.EnableItem(idx, enable=False)

        sizerbase.Add(self.rdb_a, 0, wx.ALL | wx.CENTRE, 5)
        self.btn_set = wx.Button(self, wx.ID_ANY, _("Settings"))
        self.btn_set.SetBitmap(bmpasettings, wx.LEFT)
        sizerbase.Add(self.btn_set, 0, wx.ALL | wx.CENTRE, 5)

        sizerbase.Add(
            wx.StaticLine(self, wx.ID_ANY, style=wx.LI_HORIZONTAL),
            0,
            wx.ALL | wx.EXPAND,
            15,
        )

        sizproper = wx.BoxSizer(wx.HORIZONTAL)
        sizerbase.Add(sizproper, 0, wx.CENTRE)
        sizproper.Add(
            wx.StaticText(self, wx.ID_ANY, _("Index Selection:")),
            0,
            wx.LEFT | wx.CENTRE,
            20,
        )
        self.cmb_A_inMap = wx.ComboBox(
            self,
            wx.ID_ANY,
            choices=["Auto", *(str(i) for i in range(1, 17))],
            style=wx.CB_DROPDOWN | wx.CB_READONLY,
        )
        sizproper.Add(self.cmb_A_inMap, 0, wx.LEFT | wx.CENTRE, 5)
        sizproper.Add(
            wx.StaticText(self, wx.ID_ANY, _("Map:")),
            0,
            wx.LEFT | wx.CENTRE,
            20,
        )
        self.cmb_A_outMap = wx.ComboBox(
            self,
            wx.ID_ANY,
            choices=["Auto", "All", "Index only"],
            style=wx.CB_DROPDOWN | wx.CB_READONLY,
        )
        sizproper.Add(self.cmb_A_outMap, 0, wx.LEFT | wx.CENTRE, 5)

        btn_quicktip = wx.Button(self, wx.ID_ANY, _("?"), size=(40, -1))
        font = btn_quicktip.GetFont()
        font.SetWeight(wx.FONTWEIGHT_BOLD)
        btn_quicktip.SetFont(font)
        btn_quicktip.SetForegroundColour(wx.Colour(color_info))
        sizproper.Add(btn_quicktip, 0, wx.LEFT | wx.CENTRE, 20)

        sizerbase.Add(
            wx.StaticLine(self, wx.ID_ANY, style=wx.LI_HORIZONTAL),
            0,
            wx.ALL | wx.EXPAND,
            15,
        )
        # Normalization section
        sizer_a_normaliz = wx.BoxSizer(wx.VERTICAL)
        sizerbase.Add(sizer_a_normaliz, 0, wx.EXPAND)
        normopt = [
            "Off",
            "PEAK",
            "RMS",
            "EBU R128 (Worst)",
            "EBU R128 (High-Quality)",
        ]
        self.rdbx_normalize = wx.RadioBox(
            self,
            wx.ID_ANY,
            _("Normalization"),
            choices=normopt,
            majorDimension=1,
            style=wx.RA_SPECIFY_ROWS,
        )
        sizer_a_normaliz.Add(self.rdbx_normalize, 0, wx.ALL | wx.CENTRE, 5)
        sizer_a_normaliz.AddSpacer(10)

        grid_peak = wx.FlexGridSizer(1, 3, 15, 4)
        sizer_a_normaliz.Add(grid_peak, 0, wx.ALL | wx.CENTRE, 5)
        self.btn_stat = wx.Button(self, wx.ID_ANY, _("Volume Statistics"))
        self.btn_stat.SetBitmap(bmpanalyzes, wx.LEFT)
        grid_peak.Add(self.btn_stat, 0, wx.ALIGN_CENTER_VERTICAL, 0)

        self.lab_amplitude = wx.StaticText(self, wx.ID_ANY, _("Target level:"))
        grid_peak.Add(self.lab_amplitude, 0, wx.LEFT | wx.ALIGN_CENTER_VERTICAL, 20)
        self.spin_target = FS.FloatSpin(
            self,
            wx.ID_ANY,
            min_val=-99.0,
            max_val=0.0,
            increment=0.5,
            value=-1.0,
            agwStyle=FS.FS_LEFT,
            size=(120, -1),
        )
        self.spin_target.SetFormat("%f")
        self.spin_target.SetDigits(1)
        grid_peak.Add(self.spin_target, 0, wx.LEFT | wx.CENTRE, 2)

        self.lab_help_norm = wx.StaticText(self, wx.ID_ANY, "", style=wx.ALIGN_CENTRE_HORIZONTAL)
        sizer_a_normaliz.Add(self.lab_help_norm, 0, wx.ALL | wx.CENTRE, 5)

        sizer_a_normaliz.AddSpacer(15)
        grid_ebu = wx.FlexGridSizer(1, 6, 0, 0)
        sizer_a_normaliz.Add(grid_ebu, 0, wx.ALL | wx.CENTRE, 5)

        grid_ebu.Add(wx.StaticText(self, wx.ID_ANY, "IL:"), 0, wx.ALIGN_CENTER_VERTICAL, 0)
        self.spin_i = FS.FloatSpin(
            self,
            wx.ID_ANY,
            min_val=-70.0,
            max_val=-5.0,
            increment=0.5,
            value=-16.0,
            agwStyle=FS.FS_LEFT,
            size=(120, -1),
        )
        self.spin_i.SetFormat("%f")
        self.spin_i.SetDigits(1)
        grid_ebu.Add(self.spin_i, 0, wx.LEFT | wx.CENTRE, 5)

        grid_ebu.Add(
            wx.StaticText(self, wx.ID_ANY, "TP:"),
            0,
            wx.LEFT | wx.ALIGN_CENTER_VERTICAL,
            20,
        )
        self.spin_tp = FS.FloatSpin(
            self,
            wx.ID_ANY,
            min_val=-9.0,
            max_val=0.0,
            increment=0.5,
            value=-1.5,
            agwStyle=FS.FS_LEFT,
            size=(120, -1),
        )
        self.spin_tp.SetFormat("%f")
        self.spin_tp.SetDigits(1)
        grid_ebu.Add(self.spin_tp, 0, wx.LEFT | wx.CENTRE, 5)

        grid_ebu.Add(
            wx.StaticText(self, wx.ID_ANY, "LRA:"),
            0,
            wx.LEFT | wx.ALIGN_CENTER_VERTICAL,
            20,
        )
        self.spin_lra = FS.FloatSpin(
            self,
            wx.ID_ANY,
            min_val=1.0,
            max_val=20.0,
            increment=0.5,
            value=11.0,
            agwStyle=FS.FS_LEFT,
            size=(120, -1),
        )
        self.spin_lra.SetFormat("%f")
        self.spin_lra.SetDigits(1)
        grid_ebu.Add(self.spin_lra, 0, wx.LEFT | wx.CENTRE, 5)

        self.lab_help_ebu = wx.StaticText(self, wx.ID_ANY, "", style=wx.ALIGN_CENTRE_HORIZONTAL)
        sizer_a_normaliz.Add(self.lab_help_ebu, 0, wx.ALL | wx.CENTRE, 5)

        help_size = 11 if self.appdata["ostype"] == "Darwin" else 8
        help_font = wx.Font(help_size, wx.DEFAULT, wx.NORMAL, wx.NORMAL)
        self.lab_help_norm.SetFont(help_font)
        self.lab_help_ebu.SetFont(help_font)

        self.SetSizer(sizerbase)
        self.SetAutoLayout(1)
        self.SetupScrolling()

        # Tooltips
        self.btn_stat.SetToolTip(
            _("View statistics for maximum volume (peak level) or average volume (RMS level) in dBFS.")
        )
        self.spin_target.SetToolTip(
            _(
                "Limiter for the maximum peak level or the mean level "
                "(when switch to RMS) in dBFS. From -99.0 to +0.0; default "
                "for PEAK level is -1.0; default for RMS is -20.0"
            )
        )
        self.cmb_A_inMap.SetToolTip(
            _(
                '"Auto" lets FFmpeg/FFplay select the audio stream to play or '
                "process (usually the first audio stream). If the source file(s) "
                "contain only an audio track, it is recommended to always "
                'set this control to "Auto".\n\n'
                '"1-16": if a video file contains more than one audio '
                'stream, you can select a specific one, e.g., "1" for the '
                'first available audio stream, "2" for the second audio '
                "stream, and so on."
            )
        )
        self.cmb_A_outMap.SetToolTip(
            _(
                '"Auto" keeps all audio streams and processes only the one '
                'selected by the "Index Selection" control.\n\n'
                '"All" processes all audio streams with the properties '
                'of the one selected by the "Index Selection" control. '
                'Don\'t use "All" to export audio files from videos.\n\n'
                '"Index Only" processes only the audio stream selected by '
                'the "Index Selection" control and removes all others '
                "from the output video."
            )
        )
        self.spin_i.SetToolTip(_("Integrated Loudness Target in LUFS. From -70.0 to -5.0, default is -16.0"))
        self.spin_tp.SetToolTip(_("Maximum True Peak in dBTP. From -1.5 to +0.0, default is -2.0"))
        self.spin_lra.SetToolTip(_("Loudness Range Target in LUFS. From +1.0 to +20.0, default is +11.0"))
        btn_quicktip.SetToolTip(_("Quick tip"))

        # Bindings
        self.Bind(wx.EVT_RADIOBOX, self.on_getting_acodec, self.rdb_a)
        self.Bind(wx.EVT_BUTTON, self.on_setting_acodec, self.btn_set)
        self.Bind(wx.EVT_COMBOBOX, self.on_audio_index, self.cmb_A_inMap)
        self.Bind(wx.EVT_COMBOBOX, self.on_audio_mapping, self.cmb_A_outMap)
        self.Bind(wx.EVT_RADIOBOX, self.on_normalize, self.rdbx_normalize)
        self.Bind(wx.EVT_SPINCTRL, self.on_enter_gain, self.spin_target)
        self.Bind(wx.EVT_BUTTON, self.on_show_vol_statistics, self.btn_stat)
        self.Bind(wx.EVT_BUTTON, self.on_help, btn_quicktip)

    def audio_options(self):
        """
        Get audio parameters method, called by AVConv
        """
        sel = self.rdbx_normalize.GetSelection()
        if sel == 0:
            del self.opt["PEAK"][:]
            del self.opt["RMS"][:]
            self.opt["EBU"] = ["", ""]
        elif sel == 1:
            del self.opt["RMS"][:]
            self.opt["EBU"] = ["", ""]
        elif sel == 2:
            del self.opt["PEAK"][:]
            self.opt["EBU"] = ["", ""]
        elif sel == 3:
            del self.opt["PEAK"][:]
            del self.opt["RMS"][:]
            self.opt["EBU"][1] = (
                f"-filter:a: loudnorm=I={self.spin_i.GetValue()}"
                f":LRA={self.spin_lra.GetValue()}"
                f":TP={self.spin_tp.GetValue()}"
            )
        elif sel == 4:
            del self.opt["PEAK"][:]
            del self.opt["RMS"][:]
            self.opt["EBU"][1] = (
                f"loudnorm=I={self.spin_i.GetValue()}:"
                f"TP={self.spin_tp.GetValue()}:"
                f"LRA={self.spin_lra.GetValue()}:"
                f"print_format=summary"
            )

        return (
            f"{self.opt['AudioMap'][0]} "
            f"{self.opt['AudioCodec'][0]} "
            f"{self.opt['AudioCodec'][1]} "
            f"{self.opt['AudioBitrate'][1]} "
            f"{self.opt['AudioRate'][1]} "
            f"{self.opt['AudioChannel'][1]} "
            f"{self.opt['AudioDepth'][1]}"
        )

    def startup_one_time(self):
        """
        This method needs to be called only once when the
        parent `init` method is started, to create the
        required default dict keys.
        """
        self.opt["AudioIndex"] = ""
        self.opt["AudioMap"] = ["-map 0:a:?", ""]
        self.opt["PEAK"] = []
        self.opt["RMS"] = []
        self.opt["EBU"] = ["", ""]
        self.audio_default()

    def audio_default(self):
        """
        Set default audio parameters. This method is called
        whenever changes the video container selection.
        """
        self.rdb_a.SetStringSelection("Auto")
        self.opt["AudioCodStr"] = "Auto"
        self.opt["AudioCodec"] = ["", ""]
        self.opt["AudioBitrate"] = ["", ""]
        self.opt["AudioChannel"] = ["", ""]
        self.opt["AudioRate"] = ["", ""]
        self.opt["AudioDepth"] = ["", ""]
        self.btn_set.Disable()
        self.btn_set.SetBackgroundColour(wx.NullColour)
        self.cmb_A_outMap.SetSelection(0)
        self.cmb_A_inMap.SetSelection(0)
        self.cmb_A_outMap.Disable()

    def normalize_default(self, setoff="all"):
        """
        Reset normalization parameters on the audio properties.
        This method even is called by `AVConv.reset_on_changed_data()`
        on start-up and when there are changing on `dragNdrop` panel.
        """
        del self.opt["PEAK"][:]
        del self.opt["RMS"][:]
        self.opt["EBU"] = ["", ""]
        self.cmb_A_outMap.SetSelection(0)
        self.cmb_A_inMap.SetSelection(0)
        self.cmb_A_outMap.Disable()

        if setoff == "all":
            self.rdbx_normalize.SetSelection(0)
            self.spin_i.Disable()
            self.spin_lra.Disable()
            self.spin_tp.Disable()
            self.spin_target.Disable()
            self.btn_stat.Disable()
            self.spin_target.SetValue(-1.0)
        elif setoff == "ebu":
            self.spin_target.Disable()
            self.btn_stat.Disable()
            self.spin_i.Enable()
            self.spin_lra.Enable()
            self.spin_tp.Enable()
            self.opt["EBU"][0] = self.rdbx_normalize.GetStringSelection()
        elif setoff == "rms":
            self.spin_i.Disable()
            self.spin_lra.Disable()
            self.spin_tp.Disable()
            self.spin_target.Enable()
            self.btn_stat.Enable()
            self.spin_target.SetValue(-20.0)
        elif setoff == "peak":
            self.spin_i.Disable()
            self.spin_lra.Disable()
            self.spin_tp.Disable()
            self.spin_target.Enable()
            self.btn_stat.Enable()
            self.spin_target.SetValue(-1.0)

    def on_audio_preview(self, fileget):
        """
        Accepts a `fileget` type object given by `file_selection()`.
        Returns the string composed of the audio filter arguments
        and the index of the selected audio stream.
        Returns False if an error occurs.

        """
        idx = "" if self.cmb_A_inMap.GetValue() == "Auto" else f"-ast a:{int(self.cmb_A_inMap.GetValue()) - 1}"

        sel = self.rdbx_normalize.GetSelection()
        if sel == 0:
            afilter = ""
        elif sel == 1:
            if not self.opt["PEAK"] and self.on_analyzes():
                return False
            afilter = f"-af {self.opt['PEAK'][fileget[0]][5].split()[1]}"
        elif sel == 2:
            if not self.opt["RMS"] and self.on_analyzes():
                return False
            afilter = f"-af {self.opt['RMS'][fileget[0]][5].split()[1]}"
        elif sel in (3, 4):
            afilter = (
                f"-af loudnorm=I={self.spin_i.GetValue()}:LRA={self.spin_lra.GetValue()}:TP={self.spin_tp.GetValue()}"
            )
        else:
            afilter = ""

        return f"{afilter} {idx}".strip()

    def file_selection(self):
        """
        Defines the selected file as filename. Returns an object
        of type list [int(index)), (str('selected file name')].
        Returns None type if no file is selected.
        """
        selected = self.state.filedropselected
        if not selected:
            wx.MessageBox(
                _("Have to select an item in the file list first"),
                "Videomass",
                wx.ICON_INFORMATION,
                self,
            )
            return None

        return (self.state.file_src.index(selected), selected)

    def get_audio_stream(self):
        """
        It evaluates whether it contains any audio streams and any
        indexes based on selected index (audio map).

        If there are no audio streams in the source file or the index
        does not match one of the existing audio streams, returns None.
        Return a list of audio indexes otherwise.
        Called by `on_audio_index()` and Normalization methods
        """
        fileselected = self.file_selection()
        if not fileselected:
            return None

        file_data = self.state.data_files[fileselected[0]]
        audio_streams = extract_audio_streams(file_data)
        idx = self.cmb_A_inMap.GetValue()

        if audio_streams:
            streamindexes = [x.get("index") for x in audio_streams]
            if idx.isdigit() and not 1 <= int(idx) <= len(streamindexes):
                wx.MessageBox(
                    _('Audio index ({0}) does not exist in the selected source file:\n"{1}"').format(
                        int(idx), fileselected[1]
                    ),
                    "Videomass",
                    wx.ICON_INFORMATION,
                    self,
                )
                return None
            return streamindexes

        wx.MessageBox(
            _('The source file does not contain any audio stream:\n"{}"').format(fileselected[1]),
            "Videomass",
            wx.ICON_INFORMATION,
            self,
        )
        return None

    def set_audio_radiobox(self, event):
        """
        Container combobox sets compatible audio codecs
        for the selected format. See AV_FORMATS dict

        """
        fmt = self.opt["OutputFormat"]
        if self.opt["Media"] == "Video":
            if not fmt:  # Copy, enable all audio enc
                for n in range(self.rdb_a.GetCount()):
                    self.rdb_a.EnableItem(n, enable=True)
            else:
                for n, v in enumerate(AudioEncoders.AV_FORMATS[fmt]):
                    self.rdb_a.EnableItem(n, enable=bool(v))
            self.rdb_a.SetSelection(0)
            return

        if self.opt["Media"] == "Audio":
            for n, v in enumerate(AudioEncoders.AV_FORMATS[fmt]):
                self.rdb_a.EnableItem(n, enable=bool(v))
            for x in range(self.rdb_a.GetCount()):
                if self.rdb_a.IsItemEnabled(x):
                    self.rdb_a.SetSelection(x)
                    break
            self.on_getting_acodec(self)

    def on_getting_acodec(self, event):
        """
        choosing an item on audio radiobox list, sets the
        audio format name and the appropriate command arg,
        (see ACODECS dict), resets the audio normalize and
        some `self.opt` keys.
        """
        audiocodec = self.rdb_a.GetStringSelection()

        def _param(enable_norm: bool, enable_btn: bool) -> None:
            """Helper function"""
            self.opt["AudioBitrate"] = ["", ""]
            self.opt["AudioChannel"] = ["", ""]
            self.opt["AudioRate"] = ["", ""]
            self.opt["AudioDepth"] = ["", ""]
            self.rdbx_normalize.Enable(enable_norm)
            self.btn_set.Enable(enable_btn)
            self.btn_set.SetBackgroundColour(wx.NullColour)

        codec_val = AudioEncoders.ACODECS.get(audiocodec, "")
        if audiocodec == "Auto":
            self.audio_default()
            self.rdbx_normalize.Enable()
            self.opt["AudioCodec"] = ["", ""]
        elif audiocodec == "Copy":
            self.rdbx_normalize.SetSelection(0)
            self.on_normalize(self)
            _param(False, False)
            self.opt["AudioCodec"] = [f"-c:a:{self.opt['AudioMap'][1]}", codec_val]
        elif audiocodec == "No Audio":
            self.rdbx_normalize.SetSelection(0)
            self.on_normalize(self)
            self.opt["AudioCodec"] = ["", codec_val]
            _param(False, False)
        else:
            _param(True, True)
            self.opt["AudioCodec"] = [f"-c:a:{self.opt['AudioMap'][1]}", codec_val]

        self.opt["AudioCodStr"] = audiocodec

        if audiocodec == "No Audio":
            self.cmb_A_inMap.Disable()
            self.cmb_A_outMap.Disable()
            self.opt["AudioMap"] = ["", ""]
            self.opt["AudioIndex"] = ""
        else:
            self.cmb_A_inMap.Enable()
            self.on_audio_index(self, normalize=False)

    def on_setting_acodec(self, event):
        """
        Event by Audio options button. Set audio codec string and audio
        command string and pass it to audio_dialogs method.
        """
        self.audio_dialog(
            self.opt["AudioCodStr"],
            f"{self.opt['AudioCodStr']} Audio Settings",
        )

    def audio_dialog(self, codecname, caption):
        """
        Given an audio codec specified by `codecname`,
        show a dialog for setting audio parameters
        related to the codec.
        """
        with AudioProperties(
            self,
            codecname,
            caption,
            self.opt["AudioRate"],
            self.opt["AudioDepth"],
            self.opt["AudioBitrate"],
            self.opt["AudioChannel"],
        ) as properties:
            if properties.ShowModal() != wx.ID_OK:
                return
            aparam = properties.getvalue()

        self.opt["AudioChannel"] = aparam[0]
        self.opt["AudioRate"] = aparam[1]
        self.opt["AudioBitrate"] = aparam[2]
        if codecname == "PCM":
            amap = f"-c:a:{self.opt['AudioMap'][1]}"
            codec = "pcm_s16le" if "Auto" in aparam[3][0] else aparam[3][1]
            self.opt["AudioCodec"] = [amap, codec]
            self.opt["AudioDepth"] = (f"{aparam[3][0]}", "")
        else:
            self.opt["AudioDepth"] = aparam[3]

        has_params = any(
            descr[1]
            for descr in (
                self.opt["AudioRate"],
                aparam[3],
                self.opt["AudioBitrate"],
                self.opt["AudioChannel"],
            )
        )
        color = wx.Colour(AudioEncoders.VIOLET) if has_params else wx.NullColour
        self.btn_set.SetBackgroundColour(color)

    def on_audio_index(self, event, normalize=True):
        """
        Set a specific index from audio streams.
        See: <http://ffmpeg.org/ffmpeg.html#Advanced-options>
        """
        cmb_val = self.cmb_A_inMap.GetValue()
        audio_streams = self.get_audio_stream()

        if not audio_streams:
            self.cmb_A_inMap.SetValue("Auto")
            self.cmb_A_outMap.Disable()
        elif cmb_val == "Auto":
            self.cmb_A_outMap.Disable()
            self.opt["AudioIndex"] = ""
        else:
            self.cmb_A_outMap.Enable()
            self.opt["AudioIndex"] = f"-map 0:a:{int(cmb_val) - 1}"

        if self.rdbx_normalize.GetSelection() in (1, 2) and audio_streams and normalize:
            self.on_analyzes()

        self.on_audio_mapping(None)
        pub.sendMessage(
            "TIMELINE_AUDIO_INDEX",
            event=event,
            dataindex=self.cmb_A_inMap.GetSelection(),
        )

    def on_audio_mapping(self, event):
        """
        Set the mapping of the audio streams.
        """
        index = self.cmb_A_inMap.GetValue()
        sel = self.cmb_A_outMap.GetValue()
        idx = "" if index == "Auto" else int(index) - 1

        if sel == "Auto":
            if self.opt["Media"] == "Video":
                self.opt["AudioMap"] = ["-map 0:a:?", idx]
            elif self.opt["Media"] == "Audio":
                self.opt["AudioMap"] = [f"-map 0:a:{idx}?", ""]
        elif sel == "All":
            self.opt["AudioMap"] = ["-map 0:a:?", ""]
        elif sel == "Index only":
            self.opt["AudioMap"] = [f"-map 0:a:{idx}?", ""]

        if self.opt["AudioCodec"][0]:
            self.opt["AudioCodec"][0] = f"-c:a:{self.opt['AudioMap'][1]}"

    def on_normalize(self, event):
        """
        Enable or disable functionality for volume normalization.
        """
        selection = self.rdbx_normalize.GetSelection()
        if selection != 0 and not self.get_audio_stream():
            self.rdbx_normalize.SetSelection(0)
            return

        msg_1 = _("PEAK level normalization, which will produce a maximum peak level equal to the set target level.")
        msg_2 = _(
            "RMS-based normalization, which according to mean volume "
            "calculates the amount of gain to reach same average power signal."
        )
        msg_3 = _(
            "Loudnorm normalization. Normalizes the perceived loudness "
            'using the "loudnorm" filter, which implements the EBU R128 '
            "algorithm.\nIdeal for live normalization. It produces worse "
            "results than the High-quality two-pass Loudnorm normalization, "
            "but is faster."
        )
        msg_4 = _(
            "High-quality two-pass Loudnorm normalization. Normalizes the "
            'perceived loudness using the "loudnorm" filter, which implements\n'
            "the EBU R128 algorithm. Ideal for postprocessing."
        )

        if selection == 0:
            self.normalize_default("all")
            self.lab_help_norm.SetLabel("")
            self.lab_help_ebu.SetLabel("")
        elif selection == 1:
            self.normalize_default("peak")
            self.lab_help_norm.SetLabel(msg_1)
            self.lab_help_ebu.SetLabel("")
        elif selection == 2:
            self.normalize_default("rms")
            self.lab_help_norm.SetLabel(msg_2)
            self.lab_help_ebu.SetLabel("")
        elif selection == 3:
            self.lab_help_ebu.SetLabel(msg_3)
            self.lab_help_norm.SetLabel("")
            self.normalize_default("ebu")
        elif selection == 4:
            self.lab_help_ebu.SetLabel(msg_4)
            self.lab_help_norm.SetLabel("")
            self.normalize_default("ebu")
        self.Layout()

    def on_enter_gain(self, event):
        """
        when spin_amplitude is changed, enables 'Volumedetect'
        to update new incomming
        """
        del self.opt["PEAK"][:]
        del self.opt["RMS"][:]

    def on_analyzes(self):
        """
        Performs the PEAK/RMS-based volume detection and analysis process
        required to calculate the offset for audio volume
        normalization in dBFS "Detect Volume":
            - PEAK-based Analyzes, get the MAXIMUM peak level data.
            - RMS-based Analyzes, get the MEAN peak level data.
        <https://superuser.com/questions/323119/how-can-i-normalize-audio-
        using-ffmpeg?utm_medium=organic>
        """
        data = volume_detect_process(
            self.state.file_src,
            self.state.time_seq,  # from -ss to -t
            self.opt["AudioIndex"],
            parent=self.GetParent(),
        )
        if data[1]:  # see `volume_detect_process` in `io_tools`
            return True

        sel = self.rdbx_normalize.GetSelection()
        if sel == 1:
            target = "PEAK"
        elif sel == 2:
            target = "RMS"
        else:
            return None

        del self.opt["PEAK"][:]
        del self.opt["RMS"][:]

        gain = self.spin_target.GetValue()
        for filename, vol in zip(self.state.file_src, data[0], strict=True):
            dataref = get_volume_data(
                filename,
                vol,
                gain=gain,
                target=target,
                audiomap=self.opt["AudioMap"][1],
            )
            self.opt[target].append(dataref)
        return None

    def on_show_vol_statistics(self, event):
        """
        Button event on clicking "Volume Statistics".
        Show a dialog of audio volume data.
        """
        selection = self.rdbx_normalize.GetSelection()
        if selection == 1:
            title = _("PEAK-based volume statistics")
            target = self.opt["PEAK"]
        elif selection == 2:
            title = _("RMS-based volume statistics")
            target = self.opt["RMS"]
        else:
            return

        if not target and self.on_analyzes():
            return

        with AudioVolNormal(self, title, target, self.appdata["ostype"]) as dlg:
            dlg.ShowModal()

    def on_help(self, event):
        """
        Event clicking on button Quick Tip.
        """
        msg = _(
            "Listen to how each audio normalization filter sounds "
            "by clicking the Play/Stop button in the Timeline (CTRL+T).\n\n"
            "If a video file has multiple audio streams (tracks)—for "
            "example, audio in different languages—you can choose the "
            "specific stream you want, apply normalization to it, and "
            "hear the result.\n\n"
            "You can also test audio normalization in advance on "
            "standalone audio files from your collection before "
            "starting the conversion."
        )
        win = NormalTransientPopup(self, wx.SIMPLE_BORDER, msg, wrap=500)
        btn = event.GetEventObject()
        win.Position(btn.ClientToScreen((0, 0)), (0, btn.GetSize()[1]))
        win.Popup()
