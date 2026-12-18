# -*- coding: utf-8 -*-
#
#   This Source Code Form is subject to the terms of the Mozilla Public
#   License, v. 2.0. If a copy of the MPL was not distributed with this
#   file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on Thu Apr 19 11:41:18 GMT+7 2018
#
#  @author: rhamilton

"""Abu command-line argument extensions.

Provides the Abu-specific additions to the shared argument parser used
by the driver scripts.
"""

from __future__ import division, print_function, absolute_import

import argparse as argp


def extraArguments(parser):
    """Abu's additional command line arguments.

    Implies that they already contain the default set, so there is no
    setup of the parser details/format/whatever. Abu currently adds
    nothing, so the parser is returned unchanged.

    Args:
        parser: The shared argparse parser to extend.

    Returns:
        parser: The same parser, unmodified.
    """

    return parser
