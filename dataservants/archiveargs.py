# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  @author: rhamilton

"""Shared archive-window command-line arguments.

The Wadsworth, Mandos (which reuses Wadsworth's arguments), and Yvette
drivers all work on directories of instrument data governed by
age-based policies, so they expose the same four flags:
``--rangeNew``, ``--rangeOld``, ``--oldest``, and ``--hashtype``.

The per-servant policy lives in the *defaults*, which each caller
passes explicitly so the difference between sites stays visible at
the call site.
"""

# Valid file-hash algorithms, shared by every servant that checks
#   file integrity (the choices must match what filehashing supports).
HASHTYPE_CHOICES = ['xx64', 'md5', 'sha1', 'sha256', 'sha512',
                    'sha3_256', 'sha3_512']


def addArchiveWindowArgs(parser, range_new, range_old, oldest):
    """Add the shared archive-window arguments to an existing parser.

    Extends ``parser`` with ``--rangeNew``, ``--rangeOld``, ``--oldest``,
    and ``--hashtype``. Does not create the parser or parse arguments;
    the caller owns both.

    Args:
        parser: The argparse parser to extend in place.
        range_new: Default for ``--rangeNew`` - maximum age (days) of
            a directory to still be actively archived.
        range_old: Default for ``--rangeOld`` - maximum age (days) of
            a directory before it will be cleared.
        oldest: Default for ``--oldest`` - age (days) beyond which
            directories are ignored entirely.

    Returns:
        parser: The same parser, now carrying the four arguments.
    """
    nhstr = 'Maximum age (days) of directory to still be actively archived'
    parser.add_argument('--rangeNew', type=int,
                        help=nhstr,
                        default=range_new, nargs="?")

    ohstr = 'Maximum age (days) of a directory before it will be cleared'
    parser.add_argument('--rangeOld', type=int,
                        help=ohstr,
                        default=range_old, nargs="?")

    parser.add_argument('--oldest', type=int,
                        help='Age (days) beyond which to ignore directories',
                        default=oldest, nargs="?")

    parser.add_argument('--hashtype', type=str,
                        choices=HASHTYPE_CHOICES,
                        help='Type of hash to use for file integrity checks',
                        default="xx64")

    return parser
