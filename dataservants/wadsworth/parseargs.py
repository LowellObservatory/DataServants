# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on Tue Feb 27 12:44:35 2018
#
#  @author: rhamilton

"""Wadsworth command-line argument extensions.

Provides the Wadsworth-specific additions to the shared argument
parser used by the driver scripts.
"""

from dataservants.archiveargs import addArchiveWindowArgs


def extraArguments(parser):
    """ADDITIONAL command line arguments that Wadsworth will use.

    Implies that they already contain the default set so there's no
    setup of the parser details/format/whatever.

    Adds the archiving window options: ``--rangeNew`` (maximum age in
    days of a directory to still be actively archived, default 7),
    ``--rangeOld`` (maximum age in days before a directory will be
    cleared, default 21), ``--oldest`` (age in days beyond which
    directories are ignored, default 180), and ``--hashtype`` (hash
    for file integrity checks, default 'xx64').

    Args:
        parser: The shared argparse parser to extend.

    Returns:
        parser: The parser with the Wadsworth options added.
    """

    # Wadsworth's archive-window policy (shared flag definitions live in
    #   dataservants.archiveargs; the other sites pass their own defaults).
    return addArchiveWindowArgs(parser,
                                range_new=7,
                                range_old=21,
                                oldest=180)
