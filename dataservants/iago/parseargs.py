# -*- coding: utf-8 -*-
#
#   This Source Code Form is subject to the terms of the Mozilla Public
#   License, v. 2.0. If a copy of the MPL was not distributed with this
#   file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on Thu Apr 19 11:41:18 GMT+7 2018
#
#  @author: rhamilton

"""Iago command-line argument extensions.

Provides the Iago-specific additions to the shared argument parser used
by the driver scripts.
"""


def extraArguments(parser):
    """ADDITIONAL command line arguments that Iago will use.

    Implies that they already contain the default set so there's no
    setup of the parser details/format/whatever.

    If there are none, it just returns the parser unchanged.

    Args:
        parser: The shared argparse parser to extend.

    Returns:
        parser: The parser, unchanged.
    """

    # An example...
    # parser.add_argument('-q', '--quiddich', action='store_true',
    #                     help='Define a useless argument',
    #                     default=False)

    return parser
