# -*- coding: UTF-8 -*-
"""
Name: network_task.py
Purpose: generic network operations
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

import os
import threading

import requests
import wx
from pubsub import pub


class BaseNetworkThread(threading.Thread):
    """
    Base worker thread for network tasks using requests and pubsub,
    supporting cooperative cancellation.
    """

    def __init__(self, url, timeout=15):
        super().__init__(daemon=True)
        self.url = url
        self.timeout = timeout
        self.headers = {"User-Agent": "Mozilla/5.0"}
        self.status = None
        self.data = None
        self._stop_event = threading.Event()

    def stop(self):
        """Signal the thread to abort the current operation."""
        self._stop_event.set()

    def stopped(self):
        """Return True if stop() has been called."""
        return self._stop_event.is_set()

    def notify(self):
        """
        Store final status and notify the main thread via pubsub.
        "RESULT_EVT" will send the signal to close the popup dialog.
        """
        self.data = self.status
        wx.CallAfter(pub.sendMessage, "RESULT_EVT", status="")


# ---------------------------------------------------------------------#


class GenericDownload(BaseNetworkThread):
    """
    Download a remote file to a local destination with abort support.
    """

    def __init__(self, url, filename, timeout=15):
        super().__init__(url, timeout=timeout)
        self.filename = filename

    def run(self):
        aborted = False
        try:
            with (
                requests.get(
                    self.url,
                    headers=self.headers,
                    stream=True,
                    timeout=(5, self.timeout),
                ) as response,
                open(self.filename, "wb") as out_file,
            ):
                response.raise_for_status()
                for chunk in response.iter_content(chunk_size=8192):
                    if self.stopped():
                        aborted = True
                        break
                    if chunk:
                        out_file.write(chunk)
            if aborted:
                self._cleanup_partial_file()
                self.status = (
                    None,
                    InterruptedError("Download aborted by user"),
                )
            else:
                self.status = self.url, None

        except requests.RequestException as err:
            self._cleanup_partial_file()
            self.status = None, err

        except OSError as err:
            self.status = None, err

        self.notify()

    def _cleanup_partial_file(self):
        """
        Remove incomplete file if download fails or is aborted.
        """
        if os.path.exists(self.filename):
            try:
                os.remove(self.filename)
            except OSError:
                pass


# ---------------------------------------------------------------------#


class FetchVersion(BaseNetworkThread):
    """
    Fetch a specific key value from a remote JSON endpoint.
    """

    def __init__(self, url, keyname, timeout=15):
        super().__init__(url, timeout=timeout)
        self.keyname = keyname
        self.headers["Accept"] = "application/vnd.github+json"

    def run(self):
        try:
            response = requests.get(
                self.url,
                headers=self.headers,
                timeout=(5, self.timeout),
            )
            response.raise_for_status()

            if self.stopped():
                self.status = (
                    None,
                    InterruptedError("Request aborted by user"),
                )
            else:
                version = response.json()[self.keyname]
                self.status = version, None

        except requests.RequestException as err:
            self.status = None, err

        except (KeyError, ValueError, TypeError) as err:
            self.status = None, err

        self.notify()


# ---------------------------------------------------------------------#


def download_bigfile(url, filename):
    """
    Network download operation via `requests`. It is used to
    download big files and save them on filesystem.

    Example to get tarball_url name from github:
    `get_github_releases(url, keyname)` see function on IO module.
    url = 'https://api.github.com/repos/jeanslack/Vidtuber/releases/latest'
    filename = '/home/gianluca/Modelli/porzione.tar.gz'

    """
    # ------------------------------------------

    # Se l'URL punta alle API GitHub, estrae dinamicamente link tarball reale
    if "api.github.com" in url:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        url = response.json()["tarball_url"]

    # Removed encoding='utf-8' not compatible with binary mode 'wb'
    with requests.get(url, stream=True, timeout=10) as dwnl:
        dwnl.raise_for_status()
        with open(filename, "wb") as fname:
            for chunk in dwnl.iter_content(chunk_size=8192):
                fname.writelines(chunk)

    return filename
