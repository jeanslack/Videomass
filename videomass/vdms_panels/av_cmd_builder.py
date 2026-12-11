# -*- coding: UTF-8 -*-
"""
FileName: av_cmd_builder.py
Purpose: FFmpeg command-line argument builders for AV_Conv.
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

from typing import Any


# MUXERS dictionary:
MUXERS: dict[str, str] = {
    "mkv": "matroska",
    "avi": "avi",
    "mp4": "mp4",
    "m4v": "null",
    "ogg": "ogg",
    "webm": "webm",
}


def _get_audnorm(opt: dict[str, Any]) -> list:
    """Returns audio volume data list RMS/PEAK"""
    return opt["RMS"] if not opt["PEAK"] else opt["PEAK"]


def build_video_stabilizer(opt: dict[str, Any]) -> dict[str, Any]:
    """Build FFmpeg command strings for two-pass video stabilization."""
    if opt["EBU"][0] == "EBU R128 (High-Quality)":
        if opt["Passes"] == "2":
            cmd1 = (
                f"{opt['CmdVideoParams']} "
                f"-filter:v {opt['Vidstabdetect']} "
                f"{opt['passlogfile1']} {opt['AudioIndex']} "
                f"-filter:a: {opt['EBU'][1]} -sn -dn "
                f"-f {MUXERS[opt['OutputFormat']]}"
            )
            cmd2 = (
                f"{opt['CmdVideoParams']} {opt['VFilters']} "
                f"{opt['passlogfile2']} "
                f"{opt['CmdAudioParams']} "
                f"{opt['SubtitleEnc']} {opt['SubtitleMap']} "
                f"{opt['Chapters']} {opt['MetaData']}"
            )
        else:
            cmd1 = f"-filter:v {opt['Vidstabdetect']} {opt['AudioIndex']} -filter:a: {opt['EBU'][1]} -sn -dn -f null"
            cmd2 = (
                f"{opt['CmdVideoParams']} "
                f"{opt['VFilters']} {opt['CmdAudioParams']} "
                f"{opt['SubtitleEnc']} {opt['SubtitleMap']} "
                f"{opt['Chapters']} {opt['MetaData']}"
            )
        return {
            "type": "Two pass EBU",
            "args": [" ".join(cmd1.split()), " ".join(cmd2.split())],
            "EBU": opt["EBU"][1],
            "audiomap": opt["AudioMap"],
            "preset name": "A/V Conversions - Video VIDSTAB/EBU Norm.",
        }

    audnorm = _get_audnorm(opt)
    cmd1 = f"-filter:v {opt['Vidstabdetect']} -an -sn -dn -f null"
    cmd2 = (
        f"{opt['CmdVideoParams']} {opt['VFilters']} "
        f"{opt['CmdAudioParams']} {opt['EBU'][1]} "
        f"{opt['SubtitleEnc']} {opt['SubtitleMap']} "
        f"{opt['Chapters']} {opt['MetaData']}"
    )
    return {
        "type": "Two pass VIDSTAB",
        "args": [" ".join(cmd1.split()), " ".join(cmd2.split())],
        "volume": [vol[5] for vol in audnorm],
        "preset name": "A/V Conversions - Video VIDSTAB.",
    }


def build_video_std(opt: dict[str, Any], is_copy: bool) -> dict[str, Any] | None:
    """Build FFmpeg argument strings for standard video conversions."""
    audnorm = _get_audnorm(opt)

    if is_copy:
        args = (
            f"{opt['CmdVideoParams']} "
            f"{opt['CmdAudioParams']} {opt['EBU'][1]} "
            f"{opt['SubtitleEnc']} {opt['SubtitleMap']} "
            f"{opt['Chapters']} {opt['MetaData']}"
        )
        return {
            "type": "One pass",
            "args": [" ".join(args.split()), ""],
            "volume": [vol[5] for vol in audnorm],
            "preset name": "A/V Conversions - Video standard",
        }

    if opt["Passes"] == "2":
        cmd1 = f"{opt['CmdVideoParams']} {opt['VFilters']} {opt['passlogfile1']} -an -sn -dn -f rawvideo"
        cmd2 = (
            f"{opt['CmdVideoParams']} {opt['VFilters']} "
            f"{opt['passlogfile2']} {opt['CmdAudioParams']} "
            f"{opt['EBU'][1]} {opt['SubtitleEnc']} "
            f"{opt['SubtitleMap']} {opt['Chapters']} "
            f"{opt['MetaData']}"
        )
        return {
            "type": "Two pass",
            "args": [" ".join(cmd1.split()), " ".join(cmd2.split())],
            "volume": [vol[5] for vol in audnorm],
            "preset name": "A/V Conversions - Video standard.",
        }

    if opt["Passes"] == "Auto":
        args = (
            f"{opt['CmdVideoParams']} {opt['VFilters']} "
            f"{opt['CmdAudioParams']} {opt['EBU'][1]} "
            f"{opt['SubtitleEnc']} {opt['SubtitleMap']} "
            f"{opt['Chapters']} {opt['MetaData']}"
        )
        return {
            "type": "One pass",
            "args": [" ".join(args.split()), ""],
            "volume": [vol[5] for vol in audnorm],
            "preset name": "A/V Conversions - Video standard",
        }

    return None


def build_video_ebu(opt: dict[str, Any], is_copy: bool) -> dict[str, Any]:
    """
    Build FFmpeg argument strings for video conversions with two-pass EBU.
    NOTE If you want leave same indexes and process a selected Input Audio
         Index use same Output Audio Index on Audio Streams Mapping box.
    """
    if is_copy:
        cmd_1 = f"{opt['AudioIndex']} -filter:a: {opt['EBU'][1]} -vn -sn -dn -f null"
        preset_name = "A/V Conversions - copy Video/EBU Norm."
    elif opt["Passes"] == "2":
        cmd_1 = (
            f"{opt['CmdVideoParams']} {opt['VFilters']} "
            f"{opt['passlogfile1']} {opt['AudioIndex']} "
            f"-filter:a: {opt['EBU'][1]} "
            f"-sn -dn -f {MUXERS[opt['OutputFormat']]}"
        )
        preset_name = "A/V Conversions - Video/EBU Norm."
    else:
        cmd_1 = f"{opt['AudioIndex']} -filter:a: {opt['EBU'][1]} -vn -sn -dn -f null"
        preset_name = "A/V Conversions - Video/EBU Norm."

    passlogfile2 = f"{opt['passlogfile2']} " if not is_copy and opt["Passes"] == "2" else ""
    cmd_2 = (
        f"{opt['CmdVideoParams']} {opt['VFilters']} "
        f"{passlogfile2}"
        f"{opt['CmdAudioParams']} {opt['SubtitleEnc']} "
        f"{opt['SubtitleMap']} {opt['Chapters']} "
        f"{opt['MetaData']}"
    )
    return {
        "type": "Two pass EBU",
        "args": [" ".join(cmd_1.split()), " ".join(cmd_2.split())],
        "EBU": opt["EBU"][1],
        "audiomap": opt["AudioMap"],
        "preset name": preset_name,
    }


def build_audio_std(opt: dict[str, Any]) -> dict[str, Any]:
    """Build FFmpeg argument strings for standard audio conversions."""
    audnorm = _get_audnorm(opt)
    args = f"{opt['CmdAudioParams']} {opt['EBU'][1]} -vn -sn {opt['MetaData']}"
    return {
        "type": "One pass",
        "args": [" ".join(args.split()), ""],
        "volume": [vol[5] for vol in audnorm],
        "preset name": "A/V Conversions - Audio standard",
    }


def build_audio_ebu(opt: dict[str, Any]) -> dict[str, Any]:
    """
    Build FFmpeg argument strings for audio conversions with EBU R128.
    WARNING do not map output audio file index on filter:a: , -c:a:
            and not send self.opt["AudioMap"] to process because the files
            audio has not indexes
    """
    cmd_1 = f"{opt['AudioMap'][0]} -filter:a: {opt['EBU'][1]} -vn -sn -dn -f null"
    cmd_2 = f"{opt['CmdAudioParams']} -vn -sn {opt['MetaData']}"
    return {
        "type": "Two pass EBU",
        "args": [" ".join(cmd_1.split()), " ".join(cmd_2.split())],
        "EBU": opt["EBU"][1],
        "audiomap": opt["AudioMap"],
        "preset name": "A/V Conversions - Audio/EBU Norm.",
    }
