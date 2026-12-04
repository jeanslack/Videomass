# -*- coding: UTF-8 -*-
"""
Name: check_bin.py
Purpose: A set of functions that invoke FFmpeg executables
         in order to obtain the build features.
Compatibility: Python >= 3.11 (Unix, Windows)
Author: Gianluca Pernigotto <jeanlucperni@gmail.com>
Copyleft - 2026 Gianluca Pernigotto <jeanlucperni@gmail.com>
license: GPL3
Rev: Dec.04.2026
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

import subprocess


def subp(cmdargs: list, ostype: str):
    """
    Execute FFmpeg command lines for help purposes.

    Parameters:
        [*args* command list object]
        *ostype* result of the platform.system()

    Returns:
        tuple(stdout_str, None) on success, or tuple(None, error) on failure.

    """
    cmd = " ".join(cmdargs) if ostype == "Windows" else cmdargs
    creationflags = subprocess.CREATE_NO_WINDOW if ostype == "Windows" else 0
    try:
        with subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,  # mod text
            encoding="utf-8",
            creationflags=creationflags,
        ) as proc:
            out = proc.communicate()

            if proc.returncode:  # if returncode == 1
                return (None, out[0])

    except (OSError, FileNotFoundError) as oserr:  # no executable found
        return (None, oserr)

    return (out[0], None)


# -----------------------------------------------------------#


def ff_conf(ffmpeg_url, ostype):
    """
    Build command args to grab generic informations and build
    configuration from FFmpeg executable.

    Returns lists of:
        - info = [version number etc, release and building]
        - others = [building flags]
        - enable = [enabled features]
        - disable = [disable features]

    Returns:
        tuple((info, others, enable, disable), None) on success,
        or tuple(None, error) on failure.
    """

    # ------- grab generic informations:
    version, err = subp([ffmpeg_url, "-loglevel", "error", "-version"], ostype)

    if err is not None:
        return (None, err)

    enable, disable, others, conf, info = [], [], [], [], []

    for vers in version.split("\n"):
        if "ffmpeg version" in vers:
            info.append(vers.strip())

        if "built with" in vers:
            info.append(vers.strip())

    # ------- grab buildconf:
    build, err = subp([ffmpeg_url, "-loglevel", "error", "-buildconf"], ostype)

    if err is not None:
        return (None, err)

    for bld in build.split("\n"):
        conf.append(bld.strip())

    for enc in conf:
        if enc.startswith("--enable"):
            enable.append(enc.split("--enable-")[1])

        elif enc.startswith("--disable"):
            disable.append(enc.split("--disable-")[1])

        else:
            others.append(enc)

    if "configuration:" in others:
        others.remove("configuration:")

    return ((info, others, enable, disable), None)


# -------------------------------------------------------------------#


def ff_formats(ffmpeg_url, ostype):
    """
    Build command args to get *ffmpeg -formats* output
    from FFmpeg executable.

    Return a dict object with the follow keys and values:

        * KEYS                  * VALUES
        'Demuxing Supported' :  [list of (D)emuxing formats support]
        'Muxing Supported' :    [list of (M)uxing formats support]
        'Mux/Demux Supported' : [list of (D)emuxing(M)uxing formats support]

    Returns tuple(dict, None) on success, or tuple(None, error) on failure.
    """
    ret, err = subp([ffmpeg_url, "-loglevel", "error", "-formats"], ostype)

    if err is not None:
        return (None, err)

    frmt = ret.split("\n")

    dic = {
        "Demuxing Supported": [],
        "Muxing Supported": [],
        "Mux/Demux Supported": [],
    }
    for its in frmt:
        if its.strip().startswith("D "):
            dic["Demuxing Supported"].append(its.replace("D", "", 1).strip())
        elif its.strip().startswith("E "):
            dic["Muxing Supported"].append(its.replace("E", "", 1).strip())
        elif its.strip().startswith("DE "):
            dic["Mux/Demux Supported"].append(its.replace("DE", "", 1).strip())

    return (dic, None)


# -------------------------------------------------------------------#


def ff_codecs(ffmpeg_url, type_opt, ostype):
    """
    Build command args to get *ffmpeg -encoders* or
    *ffmpeg -decoders* output from FFmpeg executable.

    Returns a dict object with the follow keys and values:

        * KEYS                  * VALUES
        'Video' :    [list of V.....   name    descrition]
        'Audio' :    [list of A.....   name    descrition]
        'Subtitle' : [list of S.....   name    descrition]

    Accept two arguments: the call to FFmpeg and the type of
    option used to obtain data on the encoding and decoding
    capabilities of FFmpeg. The options to pass as arguments
    are the following:

    -encoders
    -decoders

    Returns tuple(dict, None) on success, or tuple(None, error) on failure.
    """
    ret, err = subp([ffmpeg_url, "-loglevel", "error", type_opt], ostype)

    if err is not None:
        return (None, err)

    codecs = ret.split("\n")

    dic = {"Video": [], "Audio": [], "Subtitle": []}

    for sup in codecs:
        if sup.strip().startswith("V"):
            if "V..... = Video" not in sup:
                dic["Video"].append(sup.strip())

        elif sup.strip().startswith("A"):
            if "A..... = Audio" not in sup:
                dic["Audio"].append(sup.strip())

        elif sup.strip().startswith("S") and "S..... = Subtitle" not in sup:
            dic["Subtitle"].append(sup.strip())

    return (dic, None)


# -------------------------------------------------------------------#


def ff_topics(ffmpeg_url, topic, ostype):
    """
    Get output of the options help command of FFmpeg.
    Note that the 'topic' parameter is always a list.

    Returns tuple("None", data) object
    Returns ("Not found", error) if any error occurs
    """
    args = [ffmpeg_url, "-loglevel", "error"] + list(topic)
    ret, err = subp(args, ostype)

    if err is not None:
        return (None, err)

    return (ret, None)
