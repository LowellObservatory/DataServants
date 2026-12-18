# -*- coding: utf-8 -*-
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at http://mozilla.org/MPL/2.0/.
#
#  Created on 21 Mar 2018
#
#  @author: rhamilton

"""Tasks that Mandos nominally does.

These are complex actions that usually involve Yvette, in addition
to some extra processing logic to make sure things are all ok.
"""

from __future__ import division, print_function, absolute_import

import os
import datetime as dt

from ligmos import utils
from .. import yvette


def cleanRemote(eSSH, baseYcmd, args, iobj):
    """Verify old remote data is safely stored locally, then mark it clean.

    Walks the "old" data directories on the instrument host and, for
    each one, runs a multi-stage check before declaring it deletable:

    1. Make sure the local destination directory exists (abort if not).
    2. Get the list of old directories on the instrument host via
       Yvette's ``findold`` command.
    3. Have Yvette verify each old directory on her side (this makes
       manifests in directories that don't have them). If any file
       fails its hash check there, warn about possible data shenanigans
       or corruption and stop.
    4. If the remote checks pass and the directory exists locally,
       fetch Yvette's hash file over SFTP and compare it against the
       local hash file (building a local manifest first if none exists
       yet). A directory is only deletable if every remote file exists
       locally with a matching hash; otherwise a retransfer is needed.

    Args:
        eSSH: SSH connection object for the instrument host (with
            ``openSFTP``/``getFile``/``closeSFTP`` methods).
        baseYcmd: Base Yvette command line to run remotely.
        args: Parsed command line arguments (e.g. ``debug``,
            ``hashtype``).
        iobj: InstrumentHost instance for the target (host, srcdir,
            destdir, filemask). ``srcdir`` is temporarily repointed at
            each old directory and restored at the end.
    """
    # For debugging alarms
    startt = dt.datetime.utcnow()

    # Rename to control line length
    yR = yvette.remote
    yH = yvette.filehashing
    uH = utils.hashes

    # Need to make sure our destination directory actually exists first
    ldircheck = utils.files.checkDir(iobj.destdir)
    if ldircheck[0] is False:
        print("--> Local destination directory unreachable! Aborting!")
        return None

    print("--> Defining custom action set for cleaning old files...")

    # Get the list of "old" files on the instrument host
    getOld = utils.common.processDescription(func=yR.commandYvetteSimple,
                                             name='GetOldDirs',
                                             timedelay=3.,
                                             maxtime=60.,
                                             needSSH=True,
                                             args=[eSSH, baseYcmd, args,
                                                   iobj, 'findold'],
                                             kwargs={'debug': args.debug})

    # Define the verification function and arguments, with a quick hack first
    oiobjsrc = iobj.srcdir
    verify = utils.common.processDescription(func=yR.commandYvetteSimple,
                                             name='Verify',
                                             timedelay=3.,
                                             maxtime=625.,
                                             needSSH=True,
                                             args=[eSSH, baseYcmd, args,
                                                   iobj, 'verify'],
                                             kwargs={'debug': args.debug})

    # Actually get the old dir list on Yvette's machine
    ans, _ = utils.common.instAction(getOld)

    # Type of hash file to ultimately look for
    bhfname = "AListofHashes.%s" % (args.hashtype)
    yhfname = "RemoteListofHashes.%s" % (args.hashtype)

    # Make Yvette verify these directories on her side
    #   This will make manifests in directories that don't have them
    for each in ans['DirsOld'][1]:
        # The final answer flag
        deletable = False

        # Now to start the checking process, multi-stage
        iobj.srcdir = each
        print("--> Getting Yvette to verify %s on %s" % (each, iobj.host))
        # print(baseYcmd, getOld.args, getOld.kwargs)
        vans, estop = utils.common.instAction(verify, outertime=startt)
        print(vans)
        if estop is True:
            print("--> Timeout/stop reached")
            break
        # Check the status of each verification output type
        #   vans['HashChecks'] is base dict, which contains these keys:
        #     MissingFiles == Files that were hashed but now can't be found
        #     UnhashedFiles == Files found that weren't previously hashed
        #     DifferentFiles == Files that fail their hash checks
        #
        # If the last one has stuff in it, warn everyone about
        #   data shenanigans or corruption and do nothing else.
        #   Just check that it wasn't an empty result first
        if vans != {}:
            if vans['HashChecks']['DifferentFiles'] == []:
                good = True
            else:
                # TODO:
                # Possibly have Yvette re-make the file hash on her side
                #   after some sensible checks of filesize/date/time???
                good = False

            # If Yvette checks out internally, get her hash file and compare
            #   it to the local files
            if good is True and vans['HashChecks']['NFilesFound'] != 0:
                print("--> Remote checks for remote %s pass" % (each))
                # Try to YOLO it and see if the name of the remote dir exists
                #  here locally already.  Yvette's list of old dirs has NO
                #  slash on the end, so we can just basename it
                rbdir = os.path.basename(each)
                specificLocalDir = "%s/%s/" % (iobj.destdir, rbdir)
                sldircheck, sldirrp = utils.files.checkDir(specificLocalDir)
                # print(specificLocalDir, sldircheck)
                if sldircheck is True:
                    # Open up our SSH file transfer pathway; if it works,
                    #   eSSH.sftp will not be None
                    eSSH.openSFTP()
                    # print("Opened SFTP connection")
                    if eSSH.sftp is not None:
                        # This where we'll store Yvette's file locally
                        lfile = "%s/%s" % (sldirrp, yhfname)
                        # This is where Yvette's file is on her system
                        rfile = "%s/%s" % (each, bhfname)
                        # This is the file we made locally
                        lpfile = "%s/%s" % (sldirrp, bhfname)

                        # Now actually get the remote file
                        status = eSSH.getFile(lfile, rfile)
                        eSSH.closeSFTP()

                        if status is True:
                            # Verify the file we just got against our local one
                            #   by comparing the hashes directly
                            # print("File transfer complete")
                            # print(lfile, rfile)
                            # These are the hashes from our file from Yvette
                            rhash = uH.readHashFile(lfile,
                                                    basenamed=True,
                                                    debug=args.debug)
                            # These are the hashes that we made locally
                            lhash = uH.readHashFile(lpfile,
                                                    basenamed=True,
                                                    debug=args.debug)
                            # print(lhash)
                            # If lhashes == {}} then we haven't made them yet
                            #   ... so do that and write the file
                            if lhash == {}:
                                lhash = yH.makeManifest(sldirrp,
                                                        htype=args.hashtype,
                                                        filetype=iobj.filemask,
                                                        debug=args.debug)
                                # print("Writing hashes to %s" % (rfile))
                                s = uH.writeHashFile(lhash,
                                                     lpfile)
                                if s is False:
                                    print("--> Failed to write hash file %s" %
                                          (lpfile))
                                else:
                                    # Read the hashes back in, but without the
                                    #   path information so it's easier later
                                    lhash = uH.readHashFile(lpfile,
                                                            basenamed=True,
                                                            debug=args.debug)

                            # Compare the remote ones against our local ones
                            deletable = True
                            for key in rhash.keys():
                                try:
                                    comp = rhash[key] == lhash[key]
                                    if comp is False:
                                        # A file failed its hash check!
                                        deletable = False
                                    # print("File %s is %s" % (key, comp))
                                except KeyError:
                                    # A file doesn't exist locally!
                                    deletable = False
                                    print("--> %s not in local set!" % (key))

                            if deletable is True:
                                print("--> CAN DELETE %s:%s" % (iobj.host,
                                                                each))
                            else:
                                print("--> Retransfer needed!")

                        if status is False:
                            # This means the file transfer failed for some
                            #   reason (timeout?) so move on somehow
                            print("--> File transfer failed!!")
                            print(lfile, rfile)
                else:
                    # This means the directory doesn't exist locally yet,
                    #   so we'll need to transfer it over and then get it next
                    #   time for comparison.
                    pass
            else:
                if vans['HashChecks']['DifferentFiles'] == 0:
                    print("--> No files matching %s" % (iobj.filemask))

    # Now that we're all done with this directory:
    #   Reset the src directory to it's original value!
    #   Otherwise the next loop will fail miserably and you'll have a bad time
    iobj.srcdir = oiobjsrc
