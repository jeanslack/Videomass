# -*- coding: UTF-8 -*-
"""
Name: configurator.py
Purpose: Set Videomass configuration on startup
Compatibility: Python >= 3.11
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Nov.26.2026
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
import platform
import sys

from videomass.vdms_sys.settings_manager import ConfigManager
from videomass.vdms_utils.utils import copydir_recursively


def msg(arg):
    """
    print logging messages during startup
    """
    print(arg)


def create_dirs(dirname, fconf):
    """
    This function is responsible for the recursive creation
    of directories required for Videomass if they do not exist.
    Returns dict:
        key == 'R'
        key == ERROR (if any errors)
    """
    if not os.path.exists(dirname):
        try:
            os.makedirs(dirname, mode=0o777)
        except OSError as err:
            return {"ERROR": err}

    return {"R": None}


def restore_dirconf(dirconf, srcdata, portable):
    """
    This function is responsible for restoring the
    configuration directory if it is missing and
    populating it with its essential files.
    Returns dict:
        key == 'R'
        key == ERROR (if any errors)
    """
    if not os.path.exists(dirconf):  # create the configuration directory
        try:
            os.mkdir(dirconf, mode=0o777)
        except FileNotFoundError as err:  # parent directory does not exist
            return {"ERROR": err}

    if not os.path.exists(os.path.join(dirconf, "presets")):
        drest = copydir_recursively(os.path.join(srcdata, "presets"), dirconf)
        if drest:
            return {"ERROR": drest}

    if portable:
        transoutdir = os.path.join(dirconf, "Media", "Transcoding")
        try:
            if not os.path.exists(transoutdir):
                os.makedirs(transoutdir, mode=0o777)
        except OSError as err:
            return {"ERROR": err}

    return {"R": None}


def get_options(fileconf, makeportable):
    """
    Check the application options. Reads the `settings.json`
    file; if it does not exist or is unreadable try to restore
    it. If VERSION is not the same as the version readed, it adds
    new missing items while preserving the old ones with the same
    values.

    Returns dict:
        key == 'R'
        key == ERROR (if any errors)
    """
    conf = ConfigManager(fileconf, makeportable)
    version = ConfigManager.VERSION

    if os.path.isfile(fileconf):
        data = {"R": conf.read_options()}
        if not data["R"]:
            conf.write_options()
            data = {"R": conf.read_options()}
        if float(data["R"]["confversion"]) != version:  # conf version
            data["R"]["confversion"] = version
            new = ConfigManager.DEFAULT_OPTIONS  # model
            data = {"R": {**new, **data["R"]}}
            conf.write_options(**data["R"])
    else:
        conf.write_options()
        data = {"R": conf.read_options()}

    diff = conf.default_outputdirs(**data["R"])
    if diff != data["R"]:
        conf.write_options(**diff)  # write default outputdirs
        data = {"R": conf.read_options()}

    return data


def conventional_paths():
    """
    Establish the conventional paths based on OS

    """
    user_name = os.path.expanduser("~")

    if platform.system() == "Windows":
        fpath = "\\AppData\\Roaming\\videomass\\settings.json"
        file_conf = os.path.join(user_name + fpath)
        dir_conf = os.path.join(user_name + "\\AppData\\Roaming\\videomass")
        log_dir = os.path.join(dir_conf, "log")  # logs
        cache_dir = os.path.join(dir_conf, "cache")  # updates executable
        trash_dir = os.path.join(dir_conf, "Trash")

        win_font = r"C:\Windows\Fonts\arial.ttf"
        tsfont = r"fontfile='C\:/Windows/Fonts/arial.ttf'" if os.path.exists(win_font) else "font='Arial'"

    elif platform.system() == "Darwin":
        fpath = "Library/Application Support/videomass/settings.json"
        file_conf = os.path.join(user_name, fpath)
        dir_conf = os.path.join(user_name, os.path.dirname(fpath))
        log_dir = os.path.join(user_name, "Library/Logs/videomass")
        cache_dir = os.path.join(user_name, "Library/Caches/videomass")
        trash_dir = os.path.join(dir_conf, "Trash")

        mac_fonts = (
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/Library/Fonts/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
        )
        found = next((f for f in mac_fonts if os.path.exists(f)), None)
        tsfont = f"fontfile='{found}'" if found else "font='Arial'"

    else:  # Linux, FreeBsd, etc.
        fpath = ".config/videomass/settings.json"
        file_conf = os.path.join(user_name, fpath)
        dir_conf = os.path.join(user_name, ".config/videomass")
        log_dir = os.path.join(user_name, ".local/share/videomass/log")
        cache_dir = os.path.join(user_name, ".cache/videomass")
        trash_dir = os.path.join(dir_conf, "Trash")
        tsfont = "font='Sans'"

    # set command line for timestamp
    fontsize = "fontsize=h/10:x=(w-text_w)/2:y=(h-text_h*2)"  # autosize
    ptshms = r"%{pts\:hms}"
    ffplaytstamp = (
        f"drawtext={tsfont}:text='{ptshms}':fontcolor=White:"
        f"shadowcolor=Black:shadowx=1:shadowy=1:{fontsize}:"
        f"box=1:boxcolor=DeepPink"
    )

    return file_conf, dir_conf, log_dir, cache_dir, trash_dir, ffplaytstamp


def portable_paths(portdirname):
    """
    Make portable-data paths based on OS

    """
    dir_conf = portdirname
    file_conf = os.path.join(dir_conf, "settings.json")
    log_dir = os.path.join(dir_conf, "log")  # logs
    cache_dir = os.path.join(dir_conf, "cache")  # updates executable
    trash_dir = os.path.join(dir_conf, "Trash")

    return file_conf, dir_conf, log_dir, cache_dir, trash_dir


def get_color_scheme(theme, isdark=None):
    """
    Returns the corrisponding colour scheme according to
    chosen theme.
    Update 29-11-2026:  Icon themes automatically set the appropriate
    color scheme based on whether the system theme is light or dark.
    """
    if theme in ("Default", "Black and White"):
        if isdark:
            c_scheme = {
                "BACKGRD": "#232424",  # DARK Grey background color
                "TXT0": "#FFFFFF",  # WHITE for title or URL in progress
                "TXT1": "#959595",  # GREY for all other text messages
                "ERR0": "#FF4A1B",  # ORANGE for error text messages
                "WARN": "#DFB72F",  # YELLOW for warning text messages
                "ERR1": "#EA312D",  # LIGHTRED for errors 2
                "SUCCESS": "#30EC30",  # Light GREEN when it is successful
                "TXT3": "#11B584",  # medium green
                "INFO": "#118DB5",  # AZURE
                "DEBUG": "#0CE3AC",  # light green
                "FAILED": "#D21814",  # RED_DEEP if failed
                "ABORT": "#A41EA4",  # VIOLET the user stops the processes
            }
        else:
            c_scheme = {
                "BACKGRD": "#CED0D1",  # WHITE background color
                "TXT0": "#1F1F1F",  # BLACK for title or URL in progress
                "TXT1": "#576470",  # LIGHT_SLATE for all other text msg
                "ERR0": "#D25C07",  # ORANGE for error text messages
                "WARN": "#988313",  # YELLOW for warning text messages
                "ERR1": "#C8120B",  # LIGHTRED for errors 2
                "SUCCESS": "#35A735",  # DARK_GREEN when it is successful
                "TXT3": "#005C00",  # Light Green
                "INFO": "#3298FB",  # AZURE
                "DEBUG": "#005C00",  # Light Green
                "FAILED": "#D21814",  # RED_DEEP if failed
                "ABORT": "#A41EA4",  # VIOLET the user stops the processes
            }
    elif theme == "Ubuntu Aubergine":
        if isdark:
            c_scheme = {
                "BACKGRD": "#2C001E",  # Dark-Aubergine background color
                "TXT0": "#FFFFFF",  # WHITE for titles
                "TXT1": "#F7C3B1",  # Ubuntu orange light 30%
                "ERR0": "#E95420",  # ORANGE for error text messages
                "WARN": "#DFB72F",  # YELLOW for warning messages
                "ERR1": "#F90808",  # RED_DEEP
                "SUCCESS": "#ABD533",  # Light GREEN when it is successful
                "TXT3": "#AEA79F",  # Ubuntu warm grey (base foreground)
                "INFO": "#8AB8E6",  # light Blue
                "DEBUG": "#8AB8E6",  # light Blue
                "FAILED": "#F90808",  # RED_DEEP
                "ABORT": "#F90808",  # RED_DEEP
            }
        else:
            c_scheme = {
                "BACKGRD": "#5E2750",  # Mid-Aubergine background color
                "TXT0": "#FFFFFF",  # WHITE for titles
                "TXT1": "#F7C3B1",  # Ubuntu orange light 30%
                "ERR0": "#E95420",  # ORANGE for error text messages
                "WARN": "#DFB72F",  # YELLOW for warning messages
                "ERR1": "#F90808",  # RED_DEEP
                "SUCCESS": "#ABD533",  # Light GREEN when it is successful
                "TXT3": "#AEA79F",  # Ubuntu warm grey (base foreground)
                "INFO": "#8AB8E6",  # light Blue
                "DEBUG": "#8AB8E6",  # light Blue
                "FAILED": "#F90808",  # RED_DEEP
                "ABORT": "#F90808",  # RED_DEEP
            }
    elif theme == "Windows dark theme":
        c_scheme = {
            "BACKGRD": "#646D6F",  # Med. GRAY: background color
            "TXT0": "#00F5D4",  # SAT.MINT GREEN: titles & end messages)
            "TXT1": "#030303",  # DEEP BLACK for debug and others
            "ERR0": "#C40804",  # RED_DEEP: errors 1 and others
            "WARN": "#C1AF16",  # YELLOW: warnings
            "ERR1": "#C40804",  # RED_DEEP: errors 2
            "SUCCESS": "#0DE40D",  # GREEN: successful
            "TXT3": "#E6FFFC",  # CYAN-WHITE: standard text
            "INFO": "#00BFFFFF",  # "#194C7E",  # BLUE: other info messages
            "DEBUG": "#333333",  # LIGHT BLACK
            "FAILED": "#C40804",  # RED_DEEP if failed
            "ABORT": "#A41EA4",  # SAT.MAGENTA if abort
        }
    else:
        c_scheme = {"ERROR": f'Unknow theme "{theme}"'}

    return c_scheme


def data_location(kwargs):
    """
    Determines data location and modes to make the app
    portable, fully portable or using conventional paths.
    Returns data location dict.
    """
    if kwargs["make_portable"]:
        portdir = kwargs["make_portable"]
        (conffile, confdir, logdir, cachedir, trash_dir) = portable_paths(portdir)
    else:
        conffile, confdir, logdir, cachedir, trash_dir, _ = conventional_paths()

    return {
        "conffile": conffile,
        "confdir": confdir,
        "logdir": logdir,
        "cachedir": cachedir,
        "trashdir_default": trash_dir,
    }


class DataSource:
    """
    DataSource class determines the Videomass's
    configuration according to the used Operating
    System and installed package.

    """

    def __init__(self, kwargs):
        """
        Having the pathnames returned by `dataloc`
        it performs the initialization described in
        DataSource.

        """
        self.dataloc = data_location(kwargs)
        self.relativepaths = bool(kwargs["make_portable"])
        self.makeportable = kwargs["make_portable"]

        if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
            sitepkg = getattr(sys, "_MEIPASS", os.path.abspath(__file__))
            srcdata = sitepkg
            self.dataloc["app"] = "pyinstaller"
            msg("Info: Stand-Alone application bundle (build by pyinstaller)")
        else:
            sitepkg = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
            srcdata = os.path.join(sitepkg, "videomass", "data")
            self.dataloc["app"] = None
            msg(f"Info: Package: «videomass»\nInfo: Location: «{sitepkg}»")

        self.dataloc["localepath"] = os.path.join(srcdata, "locale")
        self.dataloc["srcdata"] = srcdata
        self.dataloc["icodir"] = os.path.join(srcdata, "icons")
        self.dataloc["FFMPEG_DIR"] = os.path.join(srcdata, "FFMPEG")

        self.prg_icon = os.path.join(self.dataloc["icodir"], "videomass.png")

    # ---------------------------------------------------------------------

    def get_configuration(self):
        """
        Get configuration data of the application.
        Returns a dict object with current data-set for bootstrap.

        Note: If returns a dict key == ERROR it will raise a windowed
        fatal error in the gui_app bootstrap.
        """
        # checks configuration directory
        ckdconf = restore_dirconf(
            self.dataloc["confdir"],
            self.dataloc["srcdata"],
            self.makeportable,
        )
        if ckdconf.get("ERROR"):
            return ckdconf

        # handle configuration file
        userconf = get_options(self.dataloc["conffile"], self.makeportable)
        if userconf.get("ERROR"):
            return userconf
        userconf = userconf["R"]

        # create the required directories if not existing
        requiredirs = (
            os.path.join(self.dataloc["cachedir"], "tmp"),
            self.dataloc["logdir"],
            self.dataloc["trashdir_default"],
        )
        if not userconf["trashdir_loc"].strip():
            userconf["trashdir_loc"] = self.dataloc["trashdir_default"]
        for dirs in requiredirs:
            create = create_dirs(
                dirs,
                self.dataloc["conffile"],
            )
            if create.get("ERROR"):
                return create

        # Get command line for timestamp
        timestampfilter = conventional_paths()[5]

        def _relativize(path, relative=self.relativepaths):
            """
            Returns a relative pathname if *relative* param is True.
            If not, it returns the given pathname. Also return the given
            pathname if `ValueError` is raised. This function is called
            several times during program execution.
            """
            try:
                return os.path.relpath(path) if relative else path
            except (ValueError, TypeError):
                # return {'ERROR': f'{error}'}  # used `as error` here
                return path

        return {
            "ostype": platform.system(),
            "app": self.dataloc["app"],
            "srcdata": _relativize(self.dataloc["srcdata"]),
            "localepath": _relativize(self.dataloc["localepath"]),
            "fileconfpath": _relativize(self.dataloc["conffile"]),
            "confdir": _relativize(self.dataloc["confdir"]),
            "logdir": _relativize(self.dataloc["logdir"]),
            "cachedir": _relativize(self.dataloc["cachedir"]),
            "trashdir_default": _relativize(self.dataloc["trashdir_default"]),
            "colorscheme": None,
            "FFMPEG_DIR": _relativize(self.dataloc["FFMPEG_DIR"]),
            "relpath": self.relativepaths,
            "getpath": _relativize,
            "ffmpeg_cmd": _relativize(userconf["ffmpeg_cmd"]),
            "ffprobe_cmd": _relativize(userconf["ffprobe_cmd"]),
            "ffplay_cmd": _relativize(userconf["ffplay_cmd"]),
            "ffplaytstamp": timestampfilter,
            "ffmpeg-default-args": "-y -stats -hide_banner",
            "ffplay-default-args": ('-alwaysontop -window_title "Videomass Preview" -hide_banner'),
            "auto-restart-app": False,
            "make_portable": self.makeportable,
            "applognames": (
                "Audio CUE Splitter.log",
                "AV Conversions.log",
                "volumedetected.log",
                "Concatenate Media File.log",
                "ffplay.log",
                "From Movie to Pictures.log",
                "generic_task.log",
                "Presets Manager.log",
                "Shutdown.log",
                "Still Image Maker.log",
                "Queue Processing.log",
            ),
            **userconf,
        }

    # --------------------------------------------------------------------

    def icons_set(self, defaulticons, isdark):
        """
        Determines icons set assignment defined on the
        configuration file.
        Returns a icontheme dict object.
        """
        keys = (
            "videomass",
            "A/V-Conv",
            "startconv",
            "fileproperties",
            "playback",
            "concatenate",
            "clear",
            "addtoprst",
            "scale",
            "crop",
            "rotate",
            "deinterlace",
            "denoiser",
            "volanalyze",
            "settings",
            "presets_manager",
            "profile_add",
            "profile_del",
            "profile_edit",
            "previous",
            "next",
            "stabilizer",
            "profile_copy",
            "slideshow",
            "videotopictures",
            "atrack",
            "timerset",
            "coloreq",
            "stop",
            "home",
            "proc-queue",
            "add-queue",
            "delpreset",
            "exportall",
            "exportselected",
            "importfolder",
            "importpreset",
            "newpreset",
            "reload",
            "restoreall",
            "restoreselected",
            "cmdshow",
            "start_time",
            "end_time",
            "waveform",
            "paypaldon",
            "playstop",
            "audiocue",
            "open_cue",
            "CDinfo",
        )  # order must match with items on `iconset` tuple, see following

        icodir = self.dataloc["icodir"]
        icontheme = "COLORFUL" if defaulticons in ("Default", "Windows dark theme") else "DARK" if isdark else "LIGHT"

        iconames = {
            "LIGHT":  # Videomass icons for light themes
            {
                "x48": f"{icodir}/Sign_Icons/48x48_light",
                "x16": f"{icodir}/Videomass-Light/16x16",
                "x22": f"{icodir}/Videomass-Light/24x24",
            },
            "DARK":  # Videomass icons for dark themes
            {
                "x48": f"{icodir}/Sign_Icons/48x48_dark",
                "x16": f"{icodir}/Videomass-Dark/16x16",
                "x22": f"{icodir}/Videomass-Dark/24x24",
            },
            "COLORFUL":  # Videomass colorful icons themes
            {
                "x48": f"{icodir}/Sign_Icons/48x48",
                "x16": f"{icodir}/Videomass-Colours/16x16",
                "x22": f"{icodir}/Videomass-Colours/24x24",
            },
        }
        choose = iconames.get(icontheme)  # set appropriate icontheme
        ext = "svg"
        iconset = (
            self.prg_icon,
            f"{choose.get('x48')}/icon_videoconversions.{ext}",
            f"{choose.get('x22')}/convert.{ext}",
            f"{choose.get('x22')}/properties.{ext}",
            f"{choose.get('x16')}/playback.{ext}",
            f"{choose.get('x48')}/icon_concat.{ext}",
            f"{choose.get('x16')}/edit-clear.{ext}",
            f"{choose.get('x16')}/addtoprst.{ext}",
            f"{choose.get('x16')}/transform-scale.{ext}",
            f"{choose.get('x16')}/transform-crop.{ext}",
            f"{choose.get('x16')}/transform-rotate.{ext}",
            f"{choose.get('x16')}/deinterlace.{ext}",
            f"{choose.get('x16')}/denoise.{ext}",
            f"{choose.get('x16')}/volanalyze.{ext}",
            f"{choose.get('x16')}/settings.{ext}",
            f"{choose.get('x48')}/icon_prst_mng.{ext}",
            f"{choose.get('x16')}/newprf.{ext}",
            f"{choose.get('x16')}/delprf.{ext}",
            f"{choose.get('x16')}/editprf.{ext}",
            f"{choose.get('x22')}/go-previous.{ext}",
            f"{choose.get('x22')}/go-next.{ext}",
            f"{choose.get('x16')}/stabilizer.{ext}",
            f"{choose.get('x16')}/copyprf.{ext}",
            f"{choose.get('x48')}/icon_slideshow.{ext}",
            f"{choose.get('x48')}/icon_videopictures.{ext}",
            f"{choose.get('x16')}/audiotrack.{ext}",
            f"{choose.get('x16')}/timer.{ext}",
            f"{choose.get('x16')}/coloreq.{ext}",
            f"{choose.get('x22')}/stop.{ext}",
            f"{choose.get('x22')}/home.{ext}",
            f"{choose.get('x22')}/proc-queue.{ext}",
            f"{choose.get('x22')}/add-queue.{ext}",
            f"{choose.get('x16')}/delpreset.{ext}",
            f"{choose.get('x16')}/exportall.{ext}",
            f"{choose.get('x16')}/exportselected.{ext}",
            f"{choose.get('x16')}/importfolder.{ext}",
            f"{choose.get('x16')}/importpreset.{ext}",
            f"{choose.get('x16')}/newpreset.{ext}",
            f"{choose.get('x16')}/reload.{ext}",
            f"{choose.get('x16')}/restoreall.{ext}",
            f"{choose.get('x16')}/restoreselected.{ext}",
            f"{choose.get('x16')}/cmdshow.{ext}",
            f"{choose.get('x16')}/start_time.{ext}",
            f"{choose.get('x16')}/end_time.{ext}",
            f"{choose.get('x16')}/waveform.{ext}",
            f"{choose.get('x48')}/paypaldon.{ext}",
            f"{choose.get('x16')}/playstop.{ext}",
            f"{choose.get('x48')}/audiocue.{ext}",
            f"{choose.get('x16')}/open_cue.{ext}",
            f"{choose.get('x16')}/CDinfo.{ext}",
        )
        values = (os.path.join(norm) for norm in iconset)  # normalize pathns

        return dict(zip(keys, values, strict=True))
