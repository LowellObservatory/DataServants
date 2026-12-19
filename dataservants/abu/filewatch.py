# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 2 May 2018
#
#  @author: rhamilton

"""File-watching helpers for polling log files.

Tracks whether a watched log file has changed (inode, size, or content
hash) between polls, reads any new content, and deals with daily log
file rollover.
"""

import os
import time
import datetime as dt

from ligmos.utils import hashes


def checkFile(fname, last, startpos):
    """Check whether a watched file has new content and read it.

    Decision tree: a different inode means the file was replaced
    (position resets to 0 and it is read); the same inode with a larger
    size means it grew (read from the stored position); the same size
    means nothing new (no read); a smaller size is suspicious (possible
    copy truncation) and is not read. On a read, the file is opened,
    seeked to ``startpos``, and all lines are read.

    Args:
        fname: Path to the file to check.
        last: The ``os.stat`` result from the previous poll, or None on
            the first poll (in which case the file is always read).
        startpos: Byte offset where the previous read ended.

    Returns:
        (fstats, endpos): The current stat result for the file and the
        byte offset where the (possible) read ended.
    """
    # Gather up stats about the file
    fstats = os.stat(fname)
    inode = fstats.st_ino
    fsize = fstats.st_size
    mtime = fstats.st_mtime

    print("Inode: %d" % (inode))
    print("Filesize: %d" % (fsize))
    print("ModTime: %f" % (mtime))

    # Here's the decision tree:
    read = False
    if hasattr(last, 'st_ino'):
        # If it has a different inode, it's not the same file as last time
        if inode != last.st_ino:
            print("Different file!")
            startpos = 0
            read = True
        else:
            print("Same file!")
            if fsize > last.st_size:
                print("Got bigger!")
                read = True
            elif fsize == last.st_size:
                print("Same size as last time!")
                read = False
            else:
                print("Got smaller?")
                # (think about this; could indicate copy truncation)
    else:
        print("No file to compare against!")
        read = True

    if read is True:
        with open(fname, mode='r', encoding='utf-8') as f:
            f.seek(startpos)
            nlines = f.readlines()
            endpos = f.tell()
            print("Read %d lines" % (len(nlines)))
    else:
        # No read happened, so the read position is unchanged
        endpos = startpos

    return fstats, endpos


def checkFileHash(fname, oldhash=None, debug=True):
    """Hash a file and compare the digest to a previously stored one.

    Args:
        fname: Path to the file to hash.
        oldhash: Previously stored hex digest to compare against, or
            None if there is no stored hash yet (in which case the file
            is considered changed). Defaults to None.
        debug: Print a message describing whether the file changed.
            Defaults to True.

    Returns:
        (fdigest, different): The current hex digest (None if the file
        could not be read/hashed) and True/False for changed or not
        (None if the digest could not be computed).
    """
    shortName = os.path.basename(fname)
    fdigest = None
    try:
        fhash = hashes.hashfunc(fname, debug=True)
        fdigest = fhash.hexdigest()
    except (IOError, OSError) as err:
        print(str(err))

    different = None
    if fdigest is not None:
        if oldhash is not None:
            if oldhash == fdigest:
                different = False
            else:
                different = True
        else:
            different = True

    if debug is True:
        if different is not None:
            if different is True:
                print("File (%s) has changed: %s -> %s" %
                      (shortName, oldhash, fdigest))
            else:
                print("File (%s) has NOT changed: %s -> %s" %
                      (shortName, oldhash, fdigest))

    return fdigest, different


def whichLogDate(basen):
    """Return the path of the current daily log file.

    Daily logs are named ``basen`` + a UTC ``%Y%m%d`` date. If a file
    for tomorrow already exists, the log has rolled over and that is
    the file to watch; otherwise today's file is used.

    Args:
        basen: Log file basename (everything up to the date suffix).

    Returns:
        wfile: Full path to the log file to watch.
    """
    utctoday = dt.datetime.utcnow().date()
    utctomorrow = utctoday + dt.timedelta(days=1)

    # See if *tomorrow* exists, and if so use it
    exists = os.path.isfile(basen + utctomorrow.strftime("%Y%m%d"))
    if exists is True:
        wfile = basen + utctomorrow.strftime("%Y%m%d")
    else:
        wfile = basen + utctoday.strftime("%Y%m%d")

    return wfile


if __name__ == "__main__":
    # Starting values
    basename = './datatests/logs/lois_log.obslemi.'
    fstats, fpos = None, 0

    while True:
        # Check for log file rollover
        wfile = whichLogDate(basename)
        fstats, fpos = checkFile(wfile, fstats, fpos)

        time.sleep(60.)
