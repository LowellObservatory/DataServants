"""Characterization tests for the packet-make/singleCommit tail.

Every iago parser, alfred's actionPing, and the yvette remote actions
ends the same way (pylint R0801 "family A"): build an
InfluxDB-style packet with ``makeInfluxPacket`` and, when a database
handle was passed, commit it with ``db.singleCommit(packet,
table=..., close=True)``.

Before that tail is deduplicated into a shared helper, these tests pin
down its *current* behavior at all nine call sites so a refactor can be
verified against a behavioral baseline:

- which packets get built (measurement, tags, fields) for each message
  shape,
- that ``singleCommit`` is called exactly once per site with
  ``close=True`` and the site's own ``tablename``,
- that nothing is committed (and no crash) when ``db`` is None,
- what each function returns, including the current quirks (e.g.
  ``actionProcess`` drops the status packet from its return list, and
  its per-PID packets all share one in-place-updated field dict).

These tests are intentionally written against the existing
implementation, not against an idealized one: if a "fix" changes
behavior, it should show up here first.
"""
import json
from types import SimpleNamespace

import pytest

from dataservants.alfred import tasks as alfred_tasks
from dataservants.iago import parser_LDT
from dataservants.iago import parser_LOIS
from dataservants.iago import parser_OMSPDU
from dataservants.iago import parser_purpleair
from dataservants.yvette import remote as yv_remote


class FakeDB:
    """Stand-in for an InfluxDB connection: records every commit."""

    def __init__(self, tablename="faketable"):
        self.tablename = tablename
        self.commits = []

    def singleCommit(self, packet, **kwargs):
        self.commits.append({"packet": packet, "kwargs": kwargs})


class FakeSSH:
    """Stand-in for an SSHHandler: canned (return code, JSON answer)."""

    def __init__(self, rc=0, payload=None):
        self.rc = rc
        self.payload = payload
        self.commands = []

    def sendCommand(self, cmd, debug=False):
        self.commands.append(cmd)
        if self.payload is not None:
            return (self.rc, json.dumps(self.payload))
        return (self.rc, "")


def makeInstrument(**kw):
    """Minimal InstrumentHost with the attributes the actions read."""
    base = dict(host="h1", tablename="faketable", port=22,
                srcdir="/data", dirmask="*", filemask="*")
    base.update(kw)
    return SimpleNamespace(**base)


def assert_committed(db, count=1):
    """The commit(s) went to the site's table and closed the packet."""
    assert len(db.commits) == count
    for entry in db.commits:
        assert entry["kwargs"].get("table") == db.tablename
        assert entry["kwargs"].get("close") is True


def the(packet):
    """Unwrap makeInfluxPacket's single-packet list to its dict."""
    assert len(packet) == 1
    return packet[0]


# ---------------------------------------------------------------------
# alfred.tasks.actionPing
# ---------------------------------------------------------------------

def test_action_ping_commits_ping_result(monkeypatch):
    monkeypatch.setattr(
        "dataservants.alfred.tasks.utils.pingaling.ping",
        lambda host, port, timeout: (2.79, 0, True))
    iobj = makeInstrument(host="rc2", port=2222, tablename="pings_table")
    db = FakeDB(tablename="pings_table")

    packet = alfred_tasks.actionPing(iobj, db=db)

    assert_committed(db)
    assert db.commits[0]["packet"] is packet
    p = the(packet)
    assert p["measurement"] == "PingResults"
    assert p["tags"] == {"host": "rc2"}
    assert p["fields"] == {"ping": 2.79, "dropped": 0, "dns": True}


def test_action_ping_nan_passes_through_unmodified(monkeypatch):
    # NOTE: the code's NaN guard is `np.isnan(pings) is True`, which has
    # never matched since numpy 1.14 (np.isnan returns a numpy.bool,
    # and `is` is an identity check). On modern numpy a NaN ping is
    # committed to the packet unmodified and the -9999. sentinel branch
    # is dead code. This test pins the actual behavior; the latent bug
    # should be fixed separately if at all, since a fix changes what
    # reaches the database.
    import math
    monkeypatch.setattr(
        "dataservants.alfred.tasks.utils.pingaling.ping",
        lambda host, port, timeout: (math.nan, 3, False))
    db = FakeDB()

    packet = alfred_tasks.actionPing(makeInstrument(), db=db)

    assert_committed(db)
    assert math.isnan(the(packet)["fields"]["ping"])
    assert the(packet)["fields"]["dropped"] == 3
    assert the(packet)["fields"]["dns"] is False


def test_action_ping_no_db_builds_packet_only(monkeypatch):
    monkeypatch.setattr(
        "dataservants.alfred.tasks.utils.pingaling.ping",
        lambda host, port, timeout: (5.0, 1, True))

    packet = alfred_tasks.actionPing(makeInstrument(), db=None)

    assert len(packet) == 1
    assert the(packet)["fields"]["ping"] == 5.0


# ---------------------------------------------------------------------
# iago.parser_LDT.parserLPI
# ---------------------------------------------------------------------

def test_parser_lpi_mirror_cover_open():
    db = FakeDB(tablename="ldt")
    parser_LDT.parserLPI({}, "mirrorCoverMode=Open", db=db)

    assert_committed(db)
    p = the(db.commits[0]["packet"])
    assert p["measurement"] == "LightPath"
    assert p["tags"] == {"Covers": "MirrorCover"}
    assert p["fields"] == {"State": 1}


def test_parser_lpi_instrument_cover_closed():
    db = FakeDB()
    parser_LDT.parserLPI({}, "instrumentCoverState=Closed", db=db)

    assert_committed(db)
    p = the(db.commits[0]["packet"])
    assert p["tags"] == {"Covers": "InstrumentCover"}
    assert p["fields"] == {"State": 0}


def test_parser_lpi_fold_mirror1_in_beam_selects_port1():
    db = FakeDB()
    parser_LDT.parserLPI(
        {}, "foldMirrorsStageCoordindates=+150.0,+0.0,+0.0,+0.0", db=db)

    assert_committed(db)
    p = the(db.commits[0]["packet"])
    assert p["tags"] == {"Coordinates": "CubeMirrors"}
    assert p["fields"]["Mirror1"] == 150.0
    assert p["fields"]["Port1State"] == 1
    assert (p["fields"]["Port0State"], p["fields"]["Port2State"],
            p["fields"]["Port3State"], p["fields"]["Port4State"]) == \
        (0, 0, 0, 0)


def test_parser_lpi_fold_mirror4_sets_port0_and_port4():
    # Current quirk: mirror 4 in the beam sets BOTH port 0 and port 4.
    db = FakeDB()
    parser_LDT.parserLPI(
        {}, "foldMirrorsStageCoordindates=+0.0,+0.0,+0.0,+150.0", db=db)

    p = the(db.commits[0]["packet"])
    assert p["fields"]["Port0State"] == 1
    assert p["fields"]["Port4State"] == 1
    assert p["fields"]["Port1State"] == 0


def test_parser_lpi_fold_mirrors_all_out_selects_port0():
    db = FakeDB()
    parser_LDT.parserLPI(
        {}, "foldMirrorsStageCoordindates=+0.00,+0.00,+0.00,+0.00", db=db)

    p = the(db.commits[0]["packet"])
    assert p["fields"]["Port0State"] == 1
    assert p["fields"]["Port1State"] == 0


def test_parser_lpi_instrument_cover_stage_coord():
    db = FakeDB()
    parser_LDT.parserLPI({}, "instrumentCoverStageCoordindate=-19.85", db=db)

    p = the(db.commits[0]["packet"])
    assert p["tags"] == {"Coordinates": "InstCover"}
    assert p["fields"] == {"CoverCoord": -19.85}


def test_parser_lpi_unknown_key_skipped():
    # "foldMirrorsState=..." and friends are deliberately ignored.
    db = FakeDB()
    parser_LDT.parserLPI({}, "foldMirrorsState=Open", db=db)

    assert db.commits == []


def test_parser_lpi_no_db_builds_packet_only():
    parser_LDT.parserLPI({}, "mirrorCoverMode=Open", db=None)
    # No db to commit to; the function simply must not raise.


# ---------------------------------------------------------------------
# iago.parser_LOIS.parserLOlogs
# ---------------------------------------------------------------------

LOIS_HED = {"destination": "lois.1234.lois"}


def test_parser_lois_photometry_line_stored():
    db = FakeDB(tablename="lois")
    msg = ("22:26:55 Level_2:SendAnalysis frame 12 PHOT(12,3) "
           "100.5 200.5 2.5 18.5 0.1 20.0")
    parser_LOIS.parserLOlogs(LOIS_HED, msg, db=db)

    assert_committed(db)
    p = the(db.commits[0]["packet"])
    assert p["measurement"] == "InstrumentTelemetry"
    assert p["tags"] == {"name": "1234", "frame": "12", "subframenum": "3"}
    assert p["fields"] == {"centx": 100.5, "centy": 200.5, "fwhm": 2.5,
                           "instmag": 18.5, "instmagerr": 0.1,
                           "skymean": 20.0}


def test_parser_lois_bad_fwhm_discarded():
    # FWHM == badFWHM means the centroid/profile fit failed upstream.
    db = FakeDB()
    msg = ("22:26:55 Level_2:SendAnalysis frame 12 PHOT(12,3) "
           "100.5 200.5 100.0 18.5 0.1 20.0")
    parser_LOIS.parserLOlogs(LOIS_HED, msg, db=db)

    assert db.commits == []


def test_parser_lois_non_level2_ignored():
    db = FakeDB()
    parser_LOIS.parserLOlogs(
        LOIS_HED, "22:26:55 Level_4:CCD Temp:-110.06 18.54", db=db)

    assert db.commits == []


def test_parser_lois_bad_time_prefix_returns_early():
    db = FakeDB()
    parser_LOIS.parserLOlogs(LOIS_HED, "LOIS startup banner", db=db)

    assert db.commits == []


def test_parser_lois_no_db_builds_packet_only():
    msg = ("22:26:55 Level_2:SendAnalysis frame 12 PHOT(12,3) "
           "100.5 200.5 2.5 18.5 0.1 20.0")
    parser_LOIS.parserLOlogs(LOIS_HED, msg, db=None)
    # Must not raise without a db handle.


# ---------------------------------------------------------------------
# iago.parser_OMSPDU.parserStageResult
# ---------------------------------------------------------------------

def test_parser_oms_motion_flag_complete():
    db = FakeDB(tablename="oms")
    parser_OMSPDU.parserStageResult(
        {}, "10.0.0.1:1000 %000motion 00000001", db=db)

    assert_committed(db)
    p = the(db.commits[0]["packet"])
    assert p["measurement"] == "OMSCards"
    assert p["tags"] == {"cardIP": "10.0.0.1", "port": "1000",
                         "type": "motionupdate", "axis": "AX"}
    assert p["fields"] == {"flagType": "Complete"}


def test_parser_oms_motion_flag_command_error_is_axis_aa():
    db = FakeDB()
    parser_OMSPDU.parserStageResult(
        {}, "10.0.0.1:1000 %000motion 01000000", db=db)

    p = the(db.commits[0]["packet"])
    assert p["tags"]["axis"] == "AA"
    assert p["fields"] == {"flagType": "CommandError"}


def test_parser_oms_unknown_motion_flag_not_stored():
    db = FakeDB()
    parser_OMSPDU.parserStageResult(
        {}, "10.0.0.1:1000 %000motion 01111111", db=db)

    assert db.commits == []


def test_parser_oms_detent_reply_stored_raw():
    db = FakeDB()
    parser_OMSPDU.parserStageResult({}, "10.0.0.1:1000 AB", db=db)

    p = the(db.commits[0]["packet"])
    assert p["tags"] == {"cardIP": "10.0.0.1", "port": "1000",
                         "type": "detent", "axis": "AA"}
    assert p["fields"] == {"rawValue": "AB"}


def test_parser_oms_rp_position_report():
    db = FakeDB()
    parser_OMSPDU.parserStageResult(
        {}, "10.0.0.1:1000 100,200,300,400,0", db=db)

    # One commit carries all five per-axis packets.
    assert_committed(db)
    packets = db.commits[0]["packet"]
    assert len(packets) == 5
    for i, want in enumerate((100, 200, 300, 400, 0)):
        p = packets[i]
        assert p["tags"]["type"] == "position"
        assert p["tags"]["axis"] == "AXAYAZATAU"[2 * i:2 * i + 2]
        assert p["fields"] == {"value": want}


def test_parser_oms_rp_empty_value_skipped():
    db = FakeDB()
    parser_OMSPDU.parserStageResult(
        {}, "10.0.0.1:1000 100,,300,400,0", db=db)

    packets = db.commits[0]["packet"]
    assert len(packets) == 4
    assert [p["tags"]["axis"] for p in packets] == ["AX", "AZ", "AT", "AU"]


def test_parser_oms_re_encoder_report():
    # The RE answer ends in ",,"; the trailing empty axes are skipped.
    db = FakeDB()
    parser_OMSPDU.parserStageResult(
        {}, "10.0.0.1:1000 100,200,300,,", db=db)

    packets = db.commits[0]["packet"]
    assert len(packets) == 3
    assert all(p["tags"]["type"] == "encoder" for p in packets)


def test_parser_oms_rqc_command_queue():
    db = FakeDB()
    parser_OMSPDU.parserStageResult(
        {}, "10.0.0.1:1000 1,2,3,4,5", db=db)

    packets = db.commits[0]["packet"]
    assert len(packets) == 5
    assert all(p["tags"]["type"] == "commandqueue" for p in packets)


def test_parser_oms_ri_axis_states_decoded():
    db = FakeDB()
    parser_OMSPDU.parserStageResult(
        {}, "10.0.0.1:1000 PDLH,MDLN,NLNN,NNNN,NNNN", db=db)

    packets = db.commits[0]["packet"]
    assert len(packets) == 5
    first = packets[0]["fields"]
    assert first == {"TravelDirection": "Positive", "CommandDone": "Done",
                     "AxisOvertravel": "AxisOvertravel",
                     "HomeSwitchState": "Home"}
    assert packets[1]["fields"]["TravelDirection"] == "Negative"
    assert packets[2]["fields"]["CommandDone"] == "NotDoneOrNotUsed"
    assert packets[3]["fields"]["AxisOvertravel"] == "NotOvertravelOrNotUsed"
    assert all(p["tags"]["type"] == "states" for p in packets)


def test_parser_oms_no_db_builds_packets_only():
    parser_OMSPDU.parserStageResult(
        {}, "10.0.0.1:1000 %000motion 00000001", db=None)
    # Must not raise without a db handle.


# ---------------------------------------------------------------------
# iago.parser_OMSPDU.parserPDU
# ---------------------------------------------------------------------

def test_parser_pdu_outlet_on():
    db = FakeDB(tablename="pdu")
    parser_OMSPDU.parserPDU(
        {}, "gwavespdu2.lowell.edu:23 OUTLET 2 ON ( UNIT#0 J2 )NIH-TEMP",
        db=db)

    assert_committed(db)
    p = the(db.commits[0]["packet"])
    assert p["measurement"] == "PDUStates"
    assert p["tags"] == {"Name": "gwavespdu2", "OutletNumber": 2,
                         "Label": "NIH-TEMP"}
    assert p["fields"]["State"] == 1
    assert p["fields"]["Label"] == "NIH-TEMP"


def test_parser_pdu_outlet_off_is_zero():
    db = FakeDB()
    parser_OMSPDU.parserPDU(
        {}, "gwavespdu2.lowell.edu:23 OUTLET 2 OFF ( UNIT#0 J2 )NIH-TEMP",
        db=db)

    assert the(db.commits[0]["packet"])["fields"]["State"] == 0


def test_parser_pdu_ipc_message_ignored():
    db = FakeDB()
    parser_OMSPDU.parserPDU({}, "gwavespdu2.lowell.edu:23 IPC up", db=db)

    assert db.commits == []


def test_parser_pdu_no_db_builds_packet_only():
    parser_OMSPDU.parserPDU(
        {}, "gwavespdu2.lowell.edu:23 OUTLET 2 ON ( UNIT#0 J2 )NIH-TEMP",
        db=None)
    # Must not raise without a db handle.


# ---------------------------------------------------------------------
# iago.parser_purpleair.parserPurpleAir
# ---------------------------------------------------------------------

def pa2json():
    """A full PA-II payload; fresh dict per call (the parser pops)."""
    return {
        "deviceType": "PurpleAir_PA-II",
        "SensorId": "AABBCCDDEEFF",
        "Geo": "Lowell AZ",
        "hardwarediscovered": "PA-II",
        "p25aqic": 12, "pm2.5_aqi": 12.0,
        "p25aqic_b": 13, "pm2.5_aqi_b": 13.0,
        "p_0_3_um": 1, "p_0_5_um": 2, "p_1_0_um": 3,
        "p_2_5_um": 4, "p_5_0_um": 5, "p_10_0_um": 6,
        "p_0_3_um_b": 11, "p_0_5_um_b": 12, "p_1_0_um_b": 13,
        "p_2_5_um_b": 14, "p_5_0_um_b": 15, "p_10_0_um_b": 16,
        "pm1_0_atm": 10, "pm2_5_atm": 20, "pm10_0_atm": 30,
        "pm1_0_atm_b": 40, "pm2_5_atm_b": 50, "pm10_0_atm_b": 60,
        "pm1_0_cf_1": 100, "pm2_5_cf_1": 200, "pm10_0_cf_1": 300,
        "pm1_0_cf_1_b": 400, "pm2_5_cf_1_b": 500, "pm10_0_cf_1_b": 600,
        "FirmWareRev": "1.2.3",
    }


def test_parser_purpleair_full_payload():
    db = FakeDB(tablename="purpleair")
    allsets = parser_purpleair.parserPurpleAir(
        ["PurpleAir", "2018-12-18T12:00:00", "s", pa2json()], db=db)

    # Eight mapped buckets + the metadata bucket.
    assert set(allsets) == {"aqi", "aqi_b", "volumetric", "volumetric_b",
                            "pm_atm", "pm_atm_b", "pm_cf1", "pm_cf1_b",
                            "metadata"}
    # _b postfix stripped from stored field keys; tags say sensor B.
    assert allsets["aqi_b"] == [
        {"sensormac": "AABBCCDDEEFF", "sensorname": "Lowell AZ",
         "sensortype": "PA-II", "sensor": "B"},
        {"p25aqic": 13, "pm2.5_aqi": 13.0}]
    # deviceType is never popped, so it lands in the metadata bucket.
    assert allsets["metadata"] == [
        {"sensormac": "AABBCCDDEEFF", "sensorname": "Lowell AZ",
         "sensortype": "PA-II"},
        {"deviceType": "PurpleAir_PA-II", "FirmWareRev": "1.2.3"}]

    # One commit per bucket; measurement names lose the _b postfix.
    assert len(db.commits) == 9
    measurements = [the(c["packet"])["measurement"] for c in db.commits]
    assert measurements == ["aqi", "aqi", "volumetric", "volumetric",
                            "pm_atm", "pm_atm", "pm_cf1", "pm_cf1",
                            "metadata"]
    for entry in db.commits:
        assert entry["kwargs"] == {"timeprec": "s",
                                   "table": "purpleair", "close": True}
        assert the(entry["packet"])["time"] == "2018-12-18T12:00:00"


def test_parser_purpleair_other_device_type_ignored():
    db = FakeDB()
    rjson = pa2json()
    rjson["deviceType"] = "PurpleAir_Foobar"
    allsets = parser_purpleair.parserPurpleAir(
        ["PurpleAir", "t", "s", rjson], db=db)

    assert allsets == {}
    assert db.commits == []


def test_parser_purpleair_missing_key_partial_commit_no_raise():
    # A missing mapped key aborts the bucket loop mid-way; whatever was
    # already bucketed still gets committed and no exception escapes.
    rjson = pa2json()
    del rjson["pm10_0_cf_1_b"]
    db = FakeDB()
    allsets = parser_purpleair.parserPurpleAir(
        ["PurpleAir", "t", "s", rjson], db=db)

    assert "pm_cf1_b" not in allsets
    assert "metadata" not in allsets
    assert len(allsets) == 7
    assert len(db.commits) == 7


def test_parser_purpleair_no_db_builds_buckets_only():
    allsets = parser_purpleair.parserPurpleAir(
        ["PurpleAir", "t", "s", pa2json()], db=None)
    assert len(allsets) == 9


# ---------------------------------------------------------------------
# yvette.remote.actionProcess / actionSpace / actionStats
# ---------------------------------------------------------------------

def procAnswer():
    """A full Yvette process-check answer with three PIDs."""
    def pid(num, exe):
        return {"age": 12.5, "createtime": "2018-12-18T00:00:00",
                "cmdline": ["prog", "-x"], "num_threads": 8,
                "status": "R", "pid": num, "ppid": 1,
                "terminal": "pts0", "exe": exe}
    return {"ProcessStats": {
        "boottime": 1000, "hostname": "h1",
        "PIDS": {"1234": pid(1234, "/opt/LOIS/bin/lois"),
                 "5678": pid(5678, "/bin/bash"),
                 "9999": pid(9999, "/usr/bin/python3")}}}


def test_action_process_commits_status_plus_per_pid():
    db = FakeDB(tablename="proc")
    eSSH = FakeSSH(payload=procAnswer())

    packets = yv_remote.actionProcess(eSSH, "ycmd",
                                      makeInstrument(tablename="proc"),
                                      db=db)

    assert len(db.commits) == 4  # status + 3 PIDs
    # First commit is the heartbeat status packet.
    status = the(db.commits[0]["packet"])
    assert status["measurement"] == "ProcessStats"
    assert status["tags"] == {"host": "h1", "type": "status"}
    assert status["fields"]["boottime"] == 1000 * 1e3
    assert status["fields"]["hostname"] == "h1"
    assert status["fields"]["SearchEnabled"] is True
    assert status["fields"]["ProcessNotFound"] is False
    assert isinstance(status["fields"]["lastchecked"], int)

    # Then one commit per PID, typed by executable path.
    per_pid = [the(c["packet"]) for c in db.commits[1:]]
    assert [p["tags"]["type"] for p in per_pid] == \
        ["binLOIS", "scriptLOIS", "generic"]
    # Quirk: the per-PID field dict is created once, outside the loop,
    # and updated in place, so every packet references the same dict.
    # Each commit went out with that PID's values in turn (the dict is
    # fully overwritten per PID), but after the loop every handed-back
    # packet reports the last PID's values. Pinned as current behavior.
    assert per_pid[0]["fields"] is per_pid[1]["fields"]
    assert per_pid[1]["fields"] is per_pid[2]["fields"]
    last = per_pid[0]["fields"]
    assert last["pid"] == 9999
    assert last["cmdline"] == "prog -x"  # list flattened to a string
    assert last["age"] == 12.5
    assert "exe" not in last  # exe is not one of the stored fields


def test_action_process_return_drops_status_packet():
    # Current quirk: the status packet is committed but the returned
    # list is reset before the per-PID packets are appended, so only
    # the per-PID packets come back.
    db = FakeDB()
    eSSH = FakeSSH(payload=procAnswer())

    packets = yv_remote.actionProcess(eSSH, "ycmd", makeInstrument(),
                                      db=db)

    assert len(packets) == 3
    assert all(p[0]["tags"]["type"] in
               ("binLOIS", "scriptLOIS", "generic") for p in packets)


def test_action_process_search_disabled():
    db = FakeDB()
    ans = {"ProcessStats": {"boottime": 1000, "hostname": "h1",
                            "PIDS": None}}
    eSSH = FakeSSH(payload=ans)

    packets = yv_remote.actionProcess(eSSH, "ycmd", makeInstrument(),
                                      db=db)

    assert len(db.commits) == 1
    fields = the(db.commits[0]["packet"])["fields"]
    assert fields["SearchEnabled"] is False
    assert "ProcessNotFound" not in fields
    assert packets == []


def test_action_process_not_found_flag():
    db = FakeDB()
    ans = {"ProcessStats": {"boottime": 1000, "hostname": "h1",
                            "PIDS": {"ProcessNotFound": True}}}
    eSSH = FakeSSH(payload=ans)

    packets = yv_remote.actionProcess(eSSH, "ycmd", makeInstrument(),
                                      db=db)

    assert len(db.commits) == 1
    assert the(db.commits[0]["packet"])["fields"]["ProcessNotFound"] \
        is True
    assert packets == []


def test_action_process_failed_ssh_no_commit():
    db = FakeDB()
    eSSH = FakeSSH(rc=1)  # non-zero rc -> decodeAnswer yields {}

    packets = yv_remote.actionProcess(eSSH, "ycmd", makeInstrument(),
                                      db=db)

    assert db.commits == []
    assert packets == []


def test_action_process_no_db_builds_packets_only():
    eSSH = FakeSSH(payload=procAnswer())

    packets = yv_remote.actionProcess(eSSH, "ycmd", makeInstrument(),
                                      db=None)

    assert len(packets) == 3


def test_action_space_single_packet():
    db = FakeDB(tablename="space")
    ans = {"FreeSpace": {"path": "/data", "total": 402.0,
                         "free": 268.0, "percentfree": 0.67}}
    eSSH = FakeSSH(payload=ans)

    packet = yv_remote.actionSpace(eSSH, "ycmd",
                                   makeInstrument(tablename="space"), db=db)

    assert_committed(db)
    assert db.commits[0]["packet"] is packet
    p = the(packet)
    assert p["measurement"] == "FreeSpace"
    assert p["tags"] == {"host": "h1"}
    assert p["fields"] == {"path": "/data", "total": 402.0,
                           "free": 268.0, "percentfree": 0.67}


def test_action_space_failed_ssh_returns_empty():
    db = FakeDB()
    eSSH = FakeSSH(rc=1)

    packet = yv_remote.actionSpace(eSSH, "ycmd", makeInstrument(), db=db)

    assert packet == []
    assert db.commits == []


def test_action_space_no_db_builds_packet_only():
    ans = {"FreeSpace": {"path": "/data", "total": 402.0,
                         "free": 268.0, "percentfree": 0.67}}
    eSSH = FakeSSH(payload=ans)

    packet = yv_remote.actionSpace(eSSH, "ycmd", makeInstrument(), db=None)

    assert the(packet)["fields"]["free"] == 268.0


def test_action_stats_full_answer():
    db = FakeDB(tablename="stats")
    ans = {"MachineCPU": {"user": 0.5, "system": 0.2,
                          "idle": 0.1, "iowait": 0.1},
           "MachineLoads": {"Avg1Min": 0.5, "Avg5Min": 0.6,
                            "Avg15Min": 0.7},
           "MachineMem": {"total": 4.0, "available": 2.0,
                          "active": 1.0, "percent": 0.5}}
    eSSH = FakeSSH(payload=ans)

    packet = yv_remote.actionStats(eSSH, "ycmd",
                                   makeInstrument(tablename="stats"), db=db)

    assert_committed(db)
    p = the(packet)
    assert p["measurement"] == "MachineStats"
    assert p["tags"] == {"host": "h1"}
    assert p["fields"] == {"cpuUser": 0.5, "cpuSys": 0.2, "cpuIdle": 0.1,
                           "cpuIO": 0.1,
                           "sys1MinLoad": 0.5, "sys5MinLoad": 0.6,
                           "sys15MinLoad": 0.7,
                           "memTotal": 4.0, "memAvail": 2.0,
                           "memActive": 1.0, "memPercent": 0.5}


def test_action_stats_missing_iowait_omitted():
    # OS X does not report iowait; the KeyError is swallowed and the
    # field is simply absent.
    db = FakeDB()
    ans = {"MachineCPU": {"user": 0.5, "system": 0.2, "idle": 0.3},
           "MachineLoads": {"Avg1Min": 0.5, "Avg5Min": 0.6,
                            "Avg15Min": 0.7},
           "MachineMem": {"total": 4.0, "available": 2.0,
                          "active": 1.0, "percent": 0.5}}
    eSSH = FakeSSH(payload=ans)

    packet = yv_remote.actionStats(eSSH, "ycmd", makeInstrument(), db=db)

    fields = the(packet)["fields"]
    assert "cpuIO" not in fields
    assert len(fields) == 10
    assert len(db.commits) == 1


def test_action_stats_failed_ssh_returns_empty():
    db = FakeDB()
    eSSH = FakeSSH(rc=1)

    packet = yv_remote.actionStats(eSSH, "ycmd", makeInstrument(), db=db)

    assert packet == []
    assert db.commits == []


def test_action_stats_no_db_builds_packet_only():
    ans = {"MachineCPU": {"user": 0.5, "system": 0.2,
                          "idle": 0.1, "iowait": 0.1},
           "MachineLoads": {"Avg1Min": 0.5, "Avg5Min": 0.6,
                            "Avg15Min": 0.7},
           "MachineMem": {"total": 4.0, "available": 2.0,
                          "active": 1.0, "percent": 0.5}}
    eSSH = FakeSSH(payload=ans)

    packet = yv_remote.actionStats(eSSH, "ycmd", makeInstrument(), db=None)

    assert the(packet)["fields"]["cpuUser"] == 0.5
